from collections.abc import Mapping
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.identity_data_stack import IdentityDataStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TAGS = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "identity"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]


def _synth(config: EnvironmentConfig) -> Template:
    stack = IdentityDataStack(
        create_app(),
        f"ModulithCoreIdentityData-{config.env_slug}",
        environment_config=config,
        env=Environment(account=TEST_ACCOUNT, region=config.region),
    )
    return Template.from_stack(stack)


def _table(template: Template) -> Mapping[str, Any]:
    tables = template.find_resources("AWS::DynamoDB::GlobalTable")
    assert len(tables) == 1, "expected exactly one table"
    return next(iter(tables.values()))


def _parameters(template: Template) -> dict[str, Any]:
    return {resource["Properties"]["Name"]: resource["Properties"]["Value"] for resource in template.find_resources("AWS::SSM::Parameter").values()}


@pytest.fixture
def dev() -> Template:
    return _synth(create_config())


@pytest.fixture
def prod() -> Template:
    return _synth(create_config(env="PRODUCTION"))


def test_owns_one_table_and_its_parameter(dev: Template) -> None:
    dev.resource_count_is("AWS::DynamoDB::GlobalTable", 1)
    dev.resource_count_is("AWS::SSM::Parameter", 1)


def test_identities_table_is_keyed_by_provider_subject_with_the_identity_index(dev: Template) -> None:
    properties = _table(dev)["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "providerSubject", "KeyType": "HASH"}]
    assert properties["AttributeDefinitions"] == [
        {"AttributeName": "providerSubject", "AttributeType": "S"},
        {"AttributeName": "identityId", "AttributeType": "S"},
    ]
    assert properties["GlobalSecondaryIndexes"] == [
        {
            "IndexName": "byIdentityId",
            "KeySchema": [{"AttributeName": "identityId", "KeyType": "HASH"}],
            "Projection": {"NonKeyAttributes": ["personId", "status"], "ProjectionType": "INCLUDE"},
        }
    ]
    assert properties["BillingMode"] == "PAY_PER_REQUEST"
    assert "StreamSpecification" not in properties
    assert "TimeToLiveSpecification" not in properties


def test_identities_table_is_retained_protected_and_recoverable(dev: Template) -> None:
    table = _table(dev)
    replica = table["Properties"]["Replicas"][0]

    assert (table["DeletionPolicy"], table["UpdateReplacePolicy"]) == ("Retain", "Retain")
    assert replica["DeletionProtectionEnabled"] is True
    assert replica["PointInTimeRecoverySpecification"] == {"PointInTimeRecoveryEnabled": True}


def test_publishes_the_table_arn_and_nothing_else(dev: Template) -> None:
    assert _parameters(dev) == {
        "/avila-labs/development/cdk-modulith-core/identity/identities-table-arn": {"Fn::GetAtt": ["IdentitiesTableCD62DAD4", "Arn"]},
    }


def test_production_publishes_its_own_parameter(prod: Template) -> None:
    assert set(_parameters(prod)) == {"/avila-labs/production/cdk-modulith-core/identity/identities-table-arn"}


def test_resources_are_tagged(dev: Template) -> None:
    parameters = dev.find_resources("AWS::SSM::Parameter")
    assert parameters, "no parameter in the template: the tag check would be vacuous"

    assert _table(dev)["Properties"]["Replicas"][0]["Tags"] == _TAGS
    assert [parameter["Properties"]["Tags"] for parameter in parameters.values()] == [{tag["Key"]: tag["Value"] for tag in _TAGS}]


def test_logical_ids_never_change(dev: Template) -> None:
    # Renaming a construct ID makes CloudFormation replace the resource
    assert set(dev.to_json()["Resources"]) == {"IdentitiesTableCD62DAD4", "IdentitiesTableArnParameter1C1D08DE"}
