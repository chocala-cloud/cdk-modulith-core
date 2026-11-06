from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from aws_cdk import Stack
from aws_cdk.assertions import Template
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy

from tests.support.aws import create_dynamodb_client, create_dynamodb_resource

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


@pytest.fixture(scope="session")
def dynamodb_endpoint() -> Iterator[str]:
    container = DockerContainer("amazon/dynamodb-local").with_exposed_ports(8000).waiting_for(LogMessageWaitStrategy("Initializing DynamoDB Local"))
    with container:
        yield f"http://{container.get_container_host_ip()}:{container.get_exposed_port(8000)}"


def create_table(endpoint: str, data_stack: Stack) -> Table:
    # The definition comes from the synthesised template: keys, indexes and streams have one source of truth
    tables = Template.from_stack(data_stack).find_resources("AWS::DynamoDB::GlobalTable")
    assert len(tables) == 1, f"expected exactly one table in {data_stack.stack_name}"
    table_name = f"{data_stack.stack_name}-{uuid4().hex}"

    create_dynamodb_client(endpoint).create_table(**_to_create_table_arguments(next(iter(tables.values())), table_name))
    return create_dynamodb_resource(endpoint).Table(table_name)


def _to_create_table_arguments(resource: Mapping[str, Any], table_name: str) -> dict[str, Any]:
    properties = resource["Properties"]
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
