from typing import Any

from aws_cdk import RemovalPolicy, Stack, Tags
from aws_cdk.aws_dynamodb import Attribute, AttributeType, Billing, PointInTimeRecoverySpecification, StreamViewType, TableV2
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class PersonDataStack(Stack):
    persons_table: TableV2

    def __init__(self, scope: Construct, construct_id: str, *, environment_config: EnvironmentConfig, **kwargs: Any) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.persons_table = TableV2(
            self,
            "PersonsTable",
            partition_key=Attribute(name="personId", type=AttributeType.STRING),
            dynamo_stream=StreamViewType.NEW_IMAGE,
            billing=Billing.on_demand(),
            deletion_protection=True,
            point_in_time_recovery_specification=PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
            removal_policy=RemovalPolicy.RETAIN,
        )

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "person")
