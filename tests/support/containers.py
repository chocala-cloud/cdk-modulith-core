import json
from collections.abc import Mapping
from decimal import Decimal
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast

import httpx
from aws_cdk import CfnElement, Environment, Stack
from aws_cdk.assertions import Template
from aws_cdk.aws_dynamodb import TableV2
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

from infra.stacks.organizations_data_stack import OrganizationsDataStack
from infra.stacks.person_data_stack import PersonDataStack
from tests.support.aws import create_dynamodb_client, create_dynamodb_resource
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

if TYPE_CHECKING:
    from mypy_boto3_dynamodb import DynamoDBServiceResource
    from mypy_boto3_dynamodb.service_resource import Table

TableName = Literal["persons", "organizations", "organization-slugs", "members", "subscriber-counters"]

DYNAMODB_LOCAL_IMAGE = "amazon/dynamodb-local:3.3.2"
WIREMOCK_IMAGE = "wiremock/wiremock:3.13.1"
_DYNAMODB_LOCAL_PORT = 8000
_WIREMOCK_PORT = 8080
_TABLE_NAMES: tuple[TableName, ...] = ("persons", "organizations", "organization-slugs", "members", "subscriber-counters")


class DynamoDbLocal:
    def __init__(self) -> None:
        self._container = (
            DockerContainer(DYNAMODB_LOCAL_IMAGE)
            .with_exposed_ports(_DYNAMODB_LOCAL_PORT)
            .waiting_for(LogMessageWaitStrategy("Initializing DynamoDB Local"))
        )

    @property
    def endpoint(self) -> str:
        return f"http://{self._container.get_container_host_ip()}:{self._container.get_exposed_port(_DYNAMODB_LOCAL_PORT)}"

    @property
    def endpoint_from_containers(self) -> str:
        # Another container reaches it on the bridge network: the published port is the host's, not theirs
        container = self._container.get_wrapped_container()
        container.reload()
        (network,) = container.attrs["NetworkSettings"]["Networks"].values()
        return f"http://{network['IPAddress']}:{_DYNAMODB_LOCAL_PORT}"

    @cached_property
    def _resource(self) -> DynamoDBServiceResource:
        return create_dynamodb_resource(self.endpoint)

    def start(self) -> None:
        self._container.start()
        client = create_dynamodb_client(self.endpoint)
        for name, table in _build_tables().items():
            client.create_table(**_to_create_table_arguments(table, name))

    def stop(self) -> None:
        self._container.stop()

    def table(self, name: TableName) -> Table:
        return self._resource.Table(name)

    def reset(self) -> None:
        for name in _TABLE_NAMES:
            _empty(self.table(name))

    def load_items(self, name: TableName, path: Path) -> None:
        try:
            _put_items(self.table(name), json.loads(path.read_text(), parse_float=Decimal))
        except Exception as error:
            error.add_note(f"while loading {path}")
            raise


class WireMock:
    def __init__(self) -> None:
        self._container = DockerContainer(WIREMOCK_IMAGE).with_exposed_ports(_WIREMOCK_PORT).waiting_for(LogMessageWaitStrategy("port:"))

    @property
    def endpoint(self) -> str:
        return f"http://{self._container.get_container_host_ip()}:{self._container.get_exposed_port(_WIREMOCK_PORT)}"

    def start(self) -> None:
        self._container.start()

    def stop(self) -> None:
        self._container.stop()

    def reset(self) -> None:
        httpx.post(f"{self.endpoint}/__admin/reset").raise_for_status()

    def count_requests(self, pattern: Mapping[str, Any]) -> int:
        response = httpx.post(f"{self.endpoint}/__admin/requests/count", json=pattern)
        response.raise_for_status()
        count: int = response.json()["count"]
        return count

    def load_stubs(self, path: Path) -> None:
        try:
            stubs: dict[str, Any] = json.loads(path.read_text())
            for mapping in stubs.get("mappings", [stubs]):
                httpx.post(f"{self.endpoint}/__admin/mappings", json=mapping).raise_for_status()
        except Exception as error:
            error.add_note(f"while loading {path}")
            raise


def _build_tables() -> dict[TableName, TableV2]:
    app = create_app()
    config = create_config()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    person_data_stack = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    organizations_data_stack = OrganizationsDataStack(app, f"ModulithCoreOrganizationsData-{config.env_slug}", environment_config=config, env=env)
    return {
        "persons": person_data_stack.persons_table,
        "organizations": organizations_data_stack.organizations_table,
        "organization-slugs": organizations_data_stack.organization_slugs_table,
        "members": organizations_data_stack.members_table,
        "subscriber-counters": organizations_data_stack.subscriber_counters_table,
    }


def _to_create_table_arguments(table: TableV2, table_name: str) -> dict[str, Any]:
    # The definition comes from the synthesised template: keys, indexes and streams have one source of truth
    stack = Stack.of(table)
    resources: Mapping[str, Any] = Template.from_stack(stack).to_json()["Resources"]
    properties: Mapping[str, Any] = resources[stack.get_logical_id(cast(CfnElement, table.node.default_child))]["Properties"]
    arguments: dict[str, Any] = {
        "TableName": table_name,
        "KeySchema": properties["KeySchema"],
        "AttributeDefinitions": properties["AttributeDefinitions"],
        "BillingMode": properties["BillingMode"],
    }
    indexes = properties.get("GlobalSecondaryIndexes", [])
    if indexes:
        arguments["GlobalSecondaryIndexes"] = [{key: index[key] for key in ("IndexName", "KeySchema", "Projection")} for index in indexes]
    if "StreamSpecification" in properties:
        arguments["StreamSpecification"] = {"StreamEnabled": True, **properties["StreamSpecification"]}
    return arguments


def _put_items(table: Table, items: list[dict[str, Any]]) -> None:
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)


def _empty(table: Table) -> None:
    key_names = [key["AttributeName"] for key in table.key_schema]
    items = _scan_all(table)
    with table.batch_writer() as batch:
        for item in items:
            batch.delete_item(Key={name: item[name] for name in key_names})


def _scan_all(table: Table) -> list[dict[str, Any]]:
    response = table.scan()
    items = list(response["Items"])
    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        items.extend(response["Items"])
    return items
