import json
from pathlib import Path
from typing import Any

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk.aws_apigatewayv2 import HttpApi, HttpAuthorizer, HttpMethod, HttpRouteKey
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from aws_cdk.aws_dynamodb import ITableV2
from aws_cdk.aws_iam import PolicyStatement, Role, ServicePrincipal
from aws_cdk.aws_lambda import Architecture, Code, Function, LoggingFormat, Runtime
from aws_cdk.aws_logs import LogGroup, RetentionDays
from aws_cdk.aws_pipes import CfnPipe
from aws_cdk.aws_sqs import Queue, QueueEncryption
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig
from infra.web_api_route import WebApiRoute


class PersonStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        code_path: Path,
        persons_table: ITableV2,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        log_group = LogGroup(
            self,
            "PersonLambdaLogGroup",
            log_group_name=f"/avila-labs/{slug}/modulith-core-person-lambda-log-group",
            retention=RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        create_person_function = Function(
            self,
            "CreatePersonFunction",
            function_name=f"modulith-core-person-create-person-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.person.lambdas.http_function.handler",
            code=Code.from_asset(str(code_path)),
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment={"PERSONS_TABLE_NAME": persons_table.table_name, "POWERTOOLS_SERVICE_NAME": "modulith-core-person"},
        )
        create_person_function.add_to_role_policy(
            PolicyStatement(actions=["dynamodb:GetItem", "dynamodb:PutItem"], resources=[persons_table.table_arn])
        )

        self._add_web_api_routes(environment_config, create_person_function)

        self._add_person_events_pipe(environment_config, persons_table)

        self.functions: tuple[Function, ...] = (create_person_function,)

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "person")

    def _add_web_api_routes(self, environment_config: EnvironmentConfig, create_person_function: Function) -> None:
        slug = environment_config.env_slug
        api_id = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-bff-subscriptions/web-api/api-id")
        session_authorizer_id = StringParameter.value_for_string_parameter(
            self, f"/avila-labs/{slug}/cdk-bff-subscriptions/web-api/session-authorizer-id"
        )
        web_api = HttpApi.from_http_api_attributes(self, "WebApi", http_api_id=api_id)
        session_authorizer = HttpAuthorizer.from_http_authorizer_attributes(
            self, "SessionAuthorizer", authorizer_id=session_authorizer_id, authorizer_type="CUSTOM"
        )

        WebApiRoute(
            self,
            "CreatePersonRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/people", HttpMethod.POST),
            integration=HttpLambdaIntegration("CreatePersonIntegration", create_person_function),
            authorizer=session_authorizer,
        )

    def _add_person_events_pipe(self, environment_config: EnvironmentConfig, persons_table: ITableV2) -> None:
        slug = environment_config.env_slug
        bus_arn = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/events/bus-arn")
        stream_arn = persons_table.table_stream_arn
        if stream_arn is None:
            raise ValueError("the persons table must stream its changes: person.created is read from its stream")

        dead_letter_queue = Queue(
            self,
            "PersonEventsDeadLetterQueue",
            queue_name=f"modulith-core-person-events-dlq-{slug}",
            retention_period=Duration.days(14),
            encryption=QueueEncryption.SQS_MANAGED,
            enforce_ssl=True,
        )
        pipe_name = f"modulith-core-person-events-{slug}"
        role = Role(
            self,
            "PersonEventsPipeRole",
            assumed_by=ServicePrincipal(
                "pipes.amazonaws.com",
                conditions={
                    "StringEquals": {"aws:SourceAccount": self.account},
                    "ArnLike": {"aws:SourceArn": f"arn:{self.partition}:pipes:{self.region}:{self.account}:pipe/{pipe_name}"},
                },
            ),
        )
        role.add_to_policy(
            PolicyStatement(actions=["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator"], resources=[stream_arn])
        )
        # ListStreams has no resource-level permission: "*" is the only accepted value
        role.add_to_policy(PolicyStatement(actions=["dynamodb:ListStreams"], resources=["*"]))
        role.add_to_policy(PolicyStatement(actions=["sqs:SendMessage"], resources=[dead_letter_queue.queue_arn]))
        role.add_to_policy(PolicyStatement(actions=["events:PutEvents"], resources=[bus_arn]))

        pipe = CfnPipe(
            self,
            "PersonEventsPipe",
            name=pipe_name,
            role_arn=role.role_arn,
            source=stream_arn,
            source_parameters=CfnPipe.PipeSourceParametersProperty(
                dynamo_db_stream_parameters=CfnPipe.PipeSourceDynamoDBStreamParametersProperty(
                    starting_position="LATEST",
                    batch_size=10,
                    maximum_retry_attempts=10,
                    dead_letter_config=CfnPipe.DeadLetterConfigProperty(arn=dead_letter_queue.queue_arn),
                ),
                filter_criteria=CfnPipe.FilterCriteriaProperty(filters=[CfnPipe.FilterProperty(pattern=json.dumps({"eventName": ["INSERT"]}))]),
            ),
            target=bus_arn,
            target_parameters=CfnPipe.PipeTargetParametersProperty(
                event_bridge_event_bus_parameters=CfnPipe.PipeTargetEventBridgeEventBusParametersProperty(
                    detail_type="person.created",
                    source="modulith-core.person",
                ),
                input_template='{"personId": "<$.dynamodb.NewImage.personId.S>", "identityId": "<$.dynamodb.NewImage.identityId.S>"}',
            ),
        )
        # Pipes checks its source access on creation: the L1 pipe must wait for the role's policy too
        pipe.node.add_dependency(role)
