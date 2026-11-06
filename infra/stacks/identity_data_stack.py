from typing import Any

from aws_cdk import RemovalPolicy, Stack, Tags
from aws_cdk.aws_dynamodb import (
    Attribute,
    AttributeType,
    Billing,
    GlobalSecondaryIndexPropsV2,
    PointInTimeRecoverySpecification,
    ProjectionType,
    TableV2,
)
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class IdentityDataStack(Stack):
    identities_table: TableV2

    def __init__(self, scope: Construct, construct_id: str, *, environment_config: EnvironmentConfig, **kwargs: Any) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.identities_table = TableV2(
            self,
            "IdentitiesTable",
            partition_key=Attribute(name="providerSubject", type=AttributeType.STRING),
            global_secondary_indexes=[
                GlobalSecondaryIndexPropsV2(
                    index_name="byIdentityId",
                    partition_key=Attribute(name="identityId", type=AttributeType.STRING),
                    projection_type=ProjectionType.INCLUDE,
                    non_key_attributes=["personId", "status"],
                )
            ],
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        StringParameter(
            self,
            "IdentitiesTableArnParameter",
            parameter_name=f"/avila-labs/{environment_config.env_slug}/cdk-modulith-core/identity/identities-table-arn",
            string_value=self.identities_table.table_arn,
        )

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "identity")
