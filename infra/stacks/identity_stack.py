from pathlib import Path
from typing import Any

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk.aws_dynamodb import TableV2
from aws_cdk.aws_events import EventBus, EventPattern, Rule
from aws_cdk.aws_events_targets import SqsQueue
from aws_cdk.aws_iam import PolicyStatement
from aws_cdk.aws_lambda import Architecture, Code, Function, LoggingFormat, Runtime
from aws_cdk.aws_lambda_event_sources import SqsEventSource
from aws_cdk.aws_logs import LogGroup, RetentionDays
from aws_cdk.aws_sqs import DeadLetterQueue, Queue, QueueEncryption
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class IdentityStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        code_path: Path,
        identities_table: TableV2,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        user_pool_id = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/cognito/user-pool-id")
        user_pool_arn = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/cognito/user-pool-arn")
        bus_arn = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/events/bus-arn")
        identities_index_arn = f"{identities_table.table_arn}/index/byIdentityId"
        code = Code.from_asset(str(code_path))
        environment = {
            "IDENTITIES_TABLE_NAME": identities_table.table_name,
            "USER_POOL_ID": user_pool_id,
            "POWERTOOLS_SERVICE_NAME": "modulith-core-identity",
        }

        log_group = LogGroup(
            self,
            "IdentityLambdaLogGroup",
            log_group_name=f"/avila-labs/{slug}/modulith-core-identity-lambda-log-group",
            retention=RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        create_identity_function = Function(
            self,
            "CreateIdentityFunction",
            function_name=f"modulith-core-identity-create-identity-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.identity.lambdas.create_identity_function.handler",
            code=code,
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment=environment,
        )
        create_identity_function.add_to_role_policy(
            PolicyStatement(actions=["dynamodb:PutItem", "dynamodb:GetItem"], resources=[identities_table.table_arn])
        )

        get_identity_function = Function(
            self,
            "GetIdentityFunction",
            function_name=f"modulith-core-identity-get-identity-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.identity.lambdas.get_identity_function.handler",
            code=code,
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment=environment,
        )
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:Query"], resources=[identities_index_arn]))
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:GetItem"], resources=[identities_table.table_arn]))
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["cognito-idp:AdminGetUser"], resources=[user_pool_arn]))

        person_created_dead_letter_queue = Queue(
            self,
            "PersonCreatedDeadLetterQueue",
            queue_name=f"modulith-core-identity-person-created-dlq-{slug}",
            retention_period=Duration.days(14),
            encryption=QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
        )
        person_created_queue = Queue(
            self,
            "PersonCreatedQueue",
            queue_name=f"modulith-core-identity-person-created-{slug}",
            visibility_timeout=Duration.seconds(60),
            dead_letter_queue=DeadLetterQueue(max_receive_count=5, queue=person_created_dead_letter_queue),
            encryption=QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
        )
        Rule(
            self,
            "PersonCreatedRule",
            event_bus=EventBus.from_event_bus_arn(self, "PlatformEventBus", bus_arn),
            event_pattern=EventPattern(source=["modulith-core.person"], detail_type=["person.created"]),
            targets=[SqsQueue(person_created_queue)],
        )

        link_person_to_identity_function = Function(
            self,
            "LinkPersonToIdentityFunction",
            function_name=f"modulith-core-identity-link-person-to-identity-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.identity.lambdas.link_person_to_identity_function.handler",
            code=code,
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment=environment,
        )
        link_person_to_identity_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:Query"], resources=[identities_index_arn]))
        link_person_to_identity_function.add_to_role_policy(
            PolicyStatement(actions=["dynamodb:GetItem", "dynamodb:PutItem"], resources=[identities_table.table_arn])
        )
        link_person_to_identity_function.add_event_source(SqsEventSource(person_created_queue, batch_size=10, report_batch_item_failures=True))

        StringParameter(
            self,
            "CreateIdentityFunctionArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/identity/create-identity-function-arn",
            string_value=create_identity_function.function_arn,
        )
        StringParameter(
            self,
            "GetIdentityFunctionArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/identity/get-identity-function-arn",
            string_value=get_identity_function.function_arn,
        )

        self.functions: tuple[Function, ...] = (create_identity_function, get_identity_function, link_person_to_identity_function)

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "identity")
