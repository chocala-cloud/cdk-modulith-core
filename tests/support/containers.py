import json
from collections.abc import Mapping
from decimal import Decimal
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

import httpx
from aws_cdk import Environment, Stack
from aws_cdk.assertions import Template
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

from infra.stacks.identity_data_stack import IdentityDataStack
from infra.stacks.person_data_stack import PersonDataStack
from tests.support.aws import create_dynamodb_client, create_dynamodb_resource, create_dynamodb_streams_client
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

if TYPE_CHECKING:
    from mypy_boto3_dynamodb import DynamoDBServiceResource
    from mypy_boto3_dynamodb.service_resource import Table
    from mypy_boto3_dynamodbstreams import DynamoDBStreamsClient

TableName = Literal["identities", "persons"]

DYNAMODB_LOCAL_IMAGE = "amazon/dynamodb-local:3.3.2"
WIREMOCK_IMAGE = "wiremock/wiremock:3.13.1"
_DYNAMODB_LOCAL_PORT = 8000
_WIREMOCK_PORT = 8080
_TABLE_NAMES: tuple[TableName, ...] = ("identities", "persons")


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

    @cached_property
    def _resource(self) -> DynamoDBServiceResource:
        return create_dynamodb_resource(self.endpoint)

    def start(self) -> None:
        self._container.start()
        client = create_dynamodb_client(self.endpoint)
        for name, data_stack in _build_data_stacks().items():
            client.create_table(**_to_create_table_arguments(data_stack, name))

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

    def open_stream(self, name: TableName) -> TableStream:
        stream = TableStream(create_dynamodb_streams_client(self.endpoint), self.table(name).latest_stream_arn)
        stream.read_records()
        return stream


class TableStream:
    # Never a LATEST iterator: on a shard without records, DynamoDB Local answers TrimmedDataAccessException once another table writes
    def __init__(self, client: DynamoDBStreamsClient, stream_arn: str) -> None:
        self._client = client
        self._stream_arn = stream_arn
        self._last_sequence_number: str | None = None

    def read_records(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        shard_iterator = self._get_shard_iterator()
        while True:
            response = self._client.get_records(ShardIterator=shard_iterator)
            if not response["Records"]:
                break
            records.extend(dict(record) for record in response["Records"])
            shard_iterator = response["NextShardIterator"]
        if records:
            self._last_sequence_number = records[-1]["dynamodb"]["SequenceNumber"]
        return records

    def _get_shard_iterator(self) -> str:
        shard_id = self._client.describe_stream(StreamArn=self._stream_arn)["StreamDescription"]["Shards"][-1]["ShardId"]
        if self._last_sequence_number is None:
            return self._client.get_shard_iterator(StreamArn=self._stream_arn, ShardId=shard_id, ShardIteratorType="TRIM_HORIZON")["ShardIterator"]
        return self._client.get_shard_iterator(
            StreamArn=self._stream_arn, ShardId=shard_id, ShardIteratorType="AFTER_SEQUENCE_NUMBER", SequenceNumber=self._last_sequence_number
        )["ShardIterator"]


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

    def load_stubs(self, path: Path) -> None:
        try:
            stubs: dict[str, Any] = json.loads(path.read_text())
            for mapping in stubs.get("mappings", [stubs]):
                httpx.post(f"{self.endpoint}/__admin/mappings", json=mapping).raise_for_status()
        except Exception as error:
            error.add_note(f"while loading {path}")
            raise


def _build_data_stacks() -> dict[TableName, Stack]:
    app = create_app()
    config = create_config()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    return {
        "identities": IdentityDataStack(app, f"ModulithCoreIdentityData-{config.env_slug}", environment_config=config, env=env),
        "persons": PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env),
    }


def _to_create_table_arguments(data_stack: Stack, table_name: str) -> dict[str, Any]:
    # The definition comes from the synthesised template: keys, indexes and streams have one source of truth
    tables = Template.from_stack(data_stack).find_resources("AWS::DynamoDB::GlobalTable")
    assert len(tables) == 1, f"expected exactly one table in {data_stack.stack_name}"
    properties: Mapping[str, Any] = next(iter(tables.values()))["Properties"]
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
