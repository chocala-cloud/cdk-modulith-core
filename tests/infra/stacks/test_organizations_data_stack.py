from collections.abc import Mapping
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.organizations_data_stack import OrganizationsDataStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TABLES = {
    "OrganizationsTable01047E98": "organizations",
    "OrganizationSlugsTable695FB4A7": "organization-slugs",
    "MembersTableF1AE6D26": "members",
    "SubscriberCountersTable3302B899": "subscriber-counters",
}
_TAG_LIST = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "organizations"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]


def _synth(config: EnvironmentConfig) -> Template:
    stack = OrganizationsDataStack(
        create_app(),
        f"ModulithCoreOrganizationsData-{config.env_slug}",
        environment_config=config,
        env=Environment(account=TEST_ACCOUNT, region=config.region),
    )
    return Template.from_stack(stack)


def _table(template: Template, logical_id: str) -> Mapping[str, Any]:
    tables = template.find_resources("AWS::DynamoDB::GlobalTable")
    assert logical_id in tables, f"no table {logical_id}"
    return tables[logical_id]


def _published(template: Template) -> dict[str, object]:
    parameters = template.find_resources("AWS::SSM::Parameter")
    return {parameter["Properties"]["Name"]: parameter["Properties"]["Value"] for parameter in parameters.values()}


@pytest.fixture
def dev() -> Template:
    return _synth(create_config())


@pytest.fixture
def prod() -> Template:
    return _synth(create_config(env="PRODUCTION"))


def test_owns_four_tables_and_three_parameters(dev: Template) -> None:
    dev.resource_count_is("AWS::DynamoDB::GlobalTable", 4)
    dev.resource_count_is("AWS::SSM::Parameter", 3)


def test_organizations_table_is_keyed_by_org_id_and_streams_its_new_items(dev: Template) -> None:
    properties = _table(dev, "OrganizationsTable01047E98")["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "orgId", "KeyType": "HASH"}]
    assert properties["AttributeDefinitions"] == [{"AttributeName": "orgId", "AttributeType": "S"}]
    assert properties["StreamSpecification"] == {"StreamViewType": "NEW_IMAGE"}
    assert "GlobalSecondaryIndexes" not in properties
    assert "TimeToLiveSpecification" not in properties


def test_organization_slugs_table_is_keyed_by_slug_and_expires_on_ttl(dev: Template) -> None:
    properties = _table(dev, "OrganizationSlugsTable695FB4A7")["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "slug", "KeyType": "HASH"}]
    assert properties["AttributeDefinitions"] == [{"AttributeName": "slug", "AttributeType": "S"}]
    assert properties["TimeToLiveSpecification"] == {"AttributeName": "ttl", "Enabled": True}
    assert "StreamSpecification" not in properties
    assert "GlobalSecondaryIndexes" not in properties


def test_members_table_is_keyed_by_organization_and_person_and_indexed_by_person(dev: Template) -> None:
    properties = _table(dev, "MembersTableF1AE6D26")["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "orgId", "KeyType": "HASH"}, {"AttributeName": "personId", "KeyType": "RANGE"}]
    assert properties["AttributeDefinitions"] == [
        {"AttributeName": "orgId", "AttributeType": "S"},
        {"AttributeName": "personId", "AttributeType": "S"},
    ]
    assert properties["GlobalSecondaryIndexes"] == [
        {
            "IndexName": "byPerson",
            "KeySchema": [{"AttributeName": "personId", "KeyType": "HASH"}, {"AttributeName": "orgId", "KeyType": "RANGE"}],
            "Projection": {"NonKeyAttributes": ["status"], "ProjectionType": "INCLUDE"},
        }
    ]
    assert "StreamSpecification" not in properties
    assert "TimeToLiveSpecification" not in properties


def test_subscriber_counters_table_is_keyed_by_subscriber_id(dev: Template) -> None:
    properties = _table(dev, "SubscriberCountersTable3302B899")["Properties"]

    assert properties["KeySchema"] == [{"AttributeName": "subscriberId", "KeyType": "HASH"}]
    assert properties["AttributeDefinitions"] == [{"AttributeName": "subscriberId", "AttributeType": "S"}]
    assert "StreamSpecification" not in properties
    assert "GlobalSecondaryIndexes" not in properties
    assert "TimeToLiveSpecification" not in properties


@pytest.mark.parametrize("logical_id", list(_TABLES), ids=list(_TABLES.values()))
def test_table_is_on_demand_retained_protected_recoverable_and_tagged(dev: Template, logical_id: str) -> None:
    table = _table(dev, logical_id)
    replica = table["Properties"]["Replicas"][0]

    assert table["Properties"]["BillingMode"] == "PAY_PER_REQUEST"
    assert (table["DeletionPolicy"], table["UpdateReplacePolicy"]) == ("Retain", "Retain")
    assert replica["DeletionProtectionEnabled"] is True
    assert replica["PointInTimeRecoverySpecification"] == {"PointInTimeRecoveryEnabled": True}
    assert replica["Tags"] == _TAG_LIST


def test_publishes_the_arns_of_the_tables_the_bff_reads(dev: Template) -> None:
    assert _published(dev) == {
        "/avila-labs/development/cdk-modulith-core/organizations/organization-slugs-table-arn": {
            "Fn::GetAtt": ["OrganizationSlugsTable695FB4A7", "Arn"]
        },
        "/avila-labs/development/cdk-modulith-core/organizations/members-table-arn": {"Fn::GetAtt": ["MembersTableF1AE6D26", "Arn"]},
        "/avila-labs/development/cdk-modulith-core/organizations/organizations-table-arn": {"Fn::GetAtt": ["OrganizationsTable01047E98", "Arn"]},
    }


def test_production_publishes_under_its_own_paths(prod: Template) -> None:
    assert set(_published(prod)) == {
        "/avila-labs/production/cdk-modulith-core/organizations/organization-slugs-table-arn",
        "/avila-labs/production/cdk-modulith-core/organizations/members-table-arn",
        "/avila-labs/production/cdk-modulith-core/organizations/organizations-table-arn",
    }


def test_logical_ids_never_change(dev: Template) -> None:
    # Renaming a construct ID makes CloudFormation replace the resource
    assert set(dev.to_json()["Resources"]) == {
        "MembersTableArnParameterD0A7FC4A",
        "MembersTableF1AE6D26",
        "OrganizationSlugsTable695FB4A7",
        "OrganizationSlugsTableArnParameter2C3DAEB0",
        "OrganizationsTable01047E98",
        "OrganizationsTableArnParameter8500C05D",
        "SubscriberCountersTable3302B899",
    }
