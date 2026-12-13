from typing import Any

from aws_cdk import RemovalPolicy, Stack, Tags
from aws_cdk.aws_dynamodb import (
    Attribute,
    AttributeType,
    Billing,
    GlobalSecondaryIndexPropsV2,
    PointInTimeRecoverySpecification,
    ProjectionType,
    StreamViewType,
    TableV2,
)
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class OrganizationsDataStack(Stack):
    organizations_table: TableV2
    organization_slugs_table: TableV2
    members_table: TableV2
    subscriber_counters_table: TableV2

    def __init__(self, scope: Construct, construct_id: str, *, environment_config: EnvironmentConfig, **kwargs: Any) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        self.organizations_table = TableV2(
            self,
            "OrganizationsTable",
            partition_key=Attribute(name="orgId", type=AttributeType.STRING),
            dynamo_stream=StreamViewType.NEW_IMAGE,
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.organization_slugs_table = TableV2(
            self,
            "OrganizationSlugsTable",
            partition_key=Attribute(name="slug", type=AttributeType.STRING),
            time_to_live_attribute="ttl",
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.members_table = TableV2(
            self,
            "MembersTable",
            partition_key=Attribute(name="orgId", type=AttributeType.STRING),
            sort_key=Attribute(name="personId", type=AttributeType.STRING),
            global_secondary_indexes=[
                GlobalSecondaryIndexPropsV2(
                    index_name="byPerson",
                    partition_key=Attribute(name="personId", type=AttributeType.STRING),
                    sort_key=Attribute(name="orgId", type=AttributeType.STRING),
                    projection_type=ProjectionType.INCLUDE,
                    non_key_attributes=["status"],
                )
            ],
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.subscriber_counters_table = TableV2(
            self,
            "SubscriberCountersTable",
            partition_key=Attribute(name="subscriberId", type=AttributeType.STRING),
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        StringParameter(
            self,
            "OrganizationSlugsTableArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/organizations/organization-slugs-table-arn",
            string_value=self.organization_slugs_table.table_arn,
        )

        StringParameter(
            self,
            "MembersTableArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/organizations/members-table-arn",
            string_value=self.members_table.table_arn,
        )

        StringParameter(
            self,
            "OrganizationsTableArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/organizations/organizations-table-arn",
            string_value=self.organizations_table.table_arn,
        )

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "organizations")
