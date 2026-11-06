from collections.abc import Mapping
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.person_data_stack import PersonDataStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra


def _synth(config: EnvironmentConfig) -> Template:
    stack = PersonDataStack(
        create_app(),
        f"ModulithCorePersonData-{config.env_slug}",
        environment_config=config,
        env=Environment(account=TEST_ACCOUNT, region=config.region),
    )
    return Template.from_stack(stack)


def _table(template: Template) -> Mapping[str, Any]:
    tables = template.find_resources("AWS::DynamoDB::GlobalTable")
    assert len(tables) == 1, "expected exactly one table"
    return next(iter(tables.values()))


@pytest.fixture
def dev() -> Template:
    return _synth(create_config())


def test_owns_one_table_and_no_parameter(dev: Template) -> None:
    dev.resource_count_is("AWS::DynamoDB::GlobalTable", 1)
    dev.resource_count_is("AWS::SSM::Parameter", 0)


def test_persons_table_is_keyed_by_person_id_and_streams_new_images(dev: Template) -> None:
    properties = _table(dev)["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "personId", "KeyType": "HASH"}]
    assert properties["AttributeDefinitions"] == [{"AttributeName": "personId", "AttributeType": "S"}]
    assert properties["StreamSpecification"] == {"StreamViewType": "NEW_IMAGE"}
    assert properties["BillingMode"] == "PAY_PER_REQUEST"
    assert "GlobalSecondaryIndexes" not in properties
    assert "TimeToLiveSpecification" not in properties


def test_persons_table_is_retained_protected_and_recoverable(dev: Template) -> None:
    table = _table(dev)
    replica = table["Properties"]["Replicas"][0]

    assert (table["DeletionPolicy"], table["UpdateReplacePolicy"]) == ("Retain", "Retain")
    assert replica["DeletionProtectionEnabled"] is True
    assert replica["PointInTimeRecoverySpecification"] == {"PointInTimeRecoveryEnabled": True}


def test_persons_table_is_tagged(dev: Template) -> None:
    assert _table(dev)["Properties"]["Replicas"][0]["Tags"] == [
        {"Key": "Environment", "Value": "DEVELOPMENT"},
        {"Key": "ManagedBy", "Value": "cdk"},
        {"Key": "Module", "Value": "person"},
        {"Key": "Project", "Value": "cdk-modulith-core"},
    ]


def test_logical_ids_never_change(dev: Template) -> None:
    # Renaming a construct ID makes CloudFormation replace the resource
    assert set(dev.to_json()["Resources"]) == {"PersonsTable4C33BA26"}
