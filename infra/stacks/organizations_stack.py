import json
from pathlib import Path
from typing import Any, TypedDict

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk.aws_apigatewayv2 import HttpApi, HttpAuthorizer, HttpMethod, HttpRouteKey
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from aws_cdk.aws_cloudwatch import Alarm, ComparisonOperator, TreatMissingData
from aws_cdk.aws_dynamodb import ITableV2
from aws_cdk.aws_iam import PolicyDocument, PolicyStatement, Role, ServicePrincipal
from aws_cdk.aws_lambda import Architecture, Code, Function, LoggingFormat, Runtime, Tracing
from aws_cdk.aws_logs import LogGroup, RetentionDays
from aws_cdk.aws_pipes import CfnPipe
from aws_cdk.aws_sqs import Queue, QueueEncryption
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig
from infra.web_api_route import WebApiRoute


class OrganizationCreatedData(TypedDict):
    slug: str
    name: str
    category: str
    kind: str
    timeZone: str
    createdByPersonId: str
    subscriberId: str
    createdAt: str


class OrganizationCreatedEvent(TypedDict):
    id: str
    type: str
    version: str
    occurredAt: str
    orgId: str
    correlationId: str
    data: OrganizationCreatedData


_ORGANIZATION_CREATED_EVENT: OrganizationCreatedEvent = {
    "id": "<$.eventID>",
    "type": "organization.created",
    "version": "1",
    "occurredAt": "<$.dynamodb.NewImage.createdAt.S>",
    "orgId": "<$.dynamodb.NewImage.orgId.S>",
    "correlationId": "<$.dynamodb.NewImage.correlationId.S>",
    "data": {
        "slug": "<$.dynamodb.NewImage.slug.S>",
        "name": "<$.dynamodb.NewImage.name.S>",
        "category": "<$.dynamodb.NewImage.category.S>",
        "kind": "<$.dynamodb.NewImage.kind.S>",
        "timeZone": "<$.dynamodb.NewImage.timeZone.S>",
        "createdByPersonId": "<$.dynamodb.NewImage.createdByPersonId.S>",
        "subscriberId": "<$.dynamodb.NewImage.subscriberId.S>",
        "createdAt": "<$.dynamodb.NewImage.createdAt.S>",
    },
}


class OrganizationsStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        code_path: Path,
        organizations_table: ITableV2,
        organization_slugs_table: ITableV2,
        members_table: ITableV2,
        subscriber_counters_table: ITableV2,
        persons_table: ITableV2,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        log_group = LogGroup(
            self,
            "OrganizationsLambdaLogGroup",
            log_group_name=f"/avila-labs/{slug}/modulith-core-organizations-lambda-log-group",
            retention=RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        organizations_function = Function(
            self,
            "OrganizationsHttpFunction",
            function_name=f"modulith-core-organizations-http-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.organizations.lambdas.http_function.handler",
            code=Code.from_asset(str(code_path)),
            memory_size=1024,
            timeout=Duration.seconds(10),
            tracing=Tracing.ACTIVE,
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment={
                "ORGANIZATIONS_TABLE_NAME": organizations_table.table_name,
                "ORGANIZATION_SLUGS_TABLE_NAME": organization_slugs_table.table_name,
                "MEMBERS_TABLE_NAME": members_table.table_name,
                "SUBSCRIBER_COUNTERS_TABLE_NAME": subscriber_counters_table.table_name,
                "PERSONS_TABLE_NAME": persons_table.table_name,
                "POWERTOOLS_SERVICE_NAME": "modulith-core-organizations",
            },
        )
        organizations_function.add_to_role_policy(
            PolicyStatement(
                actions=["dynamodb:BatchGetItem", "dynamodb:GetItem", "dynamodb:PutItem"],
                resources=[organization_slugs_table.table_arn],
            )
        )
        organizations_function.add_to_role_policy(
            PolicyStatement(
                actions=["dynamodb:BatchGetItem", "dynamodb:GetItem", "dynamodb:PutItem"],
                resources=[organizations_table.table_arn],
            )
        )
        organizations_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:PutItem"], resources=[members_table.table_arn]))
        organizations_function.add_to_role_policy(
            PolicyStatement(actions=["dynamodb:Query"], resources=[f"{members_table.table_arn}/index/byPerson"])
        )
        organizations_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:UpdateItem"], resources=[subscriber_counters_table.table_arn]))
        organizations_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:GetItem"], resources=[persons_table.table_arn]))

        self._add_web_api_routes(environment_config, organizations_function)

        self._add_organization_created_pipe(environment_config, organizations_table)

        self.functions: tuple[Function, ...] = (organizations_function,)

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "organizations")

    def _add_web_api_routes(self, environment_config: EnvironmentConfig, organizations_function: Function) -> None:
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
            "CreateOrganizationRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/organizations", HttpMethod.POST),
            integration=HttpLambdaIntegration("CreateOrganizationIntegration", organizations_function),
            authorizer=session_authorizer,
        )

        WebApiRoute(
            self,
            "CheckOrganizationSlugRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/organizations/slugs/{slug}", HttpMethod.GET),
            integration=HttpLambdaIntegration("CheckOrganizationSlugIntegration", organizations_function),
            authorizer=session_authorizer,
        )

        WebApiRoute(
            self,
            "ListPersonOrganizationsRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/people/me/organizations", HttpMethod.GET),
            integration=HttpLambdaIntegration("ListPersonOrganizationsIntegration", organizations_function),
            authorizer=session_authorizer,
        )

    def _add_organization_created_pipe(self, environment_config: EnvironmentConfig, organizations_table: ITableV2) -> None:
        organizations_table_stream_arn = organizations_table.table_stream_arn
        if organizations_table_stream_arn is None:
            raise ValueError("the organizations table needs its stream to publish organization.created")
        slug = environment_config.env_slug
        event_bus_arn = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/events/bus-arn")

        events_dead_letter_queue = Queue(
            self,
            "OrganizationEventsDeadLetterQueue",
            retention_period=Duration.days(14),
            encryption=QueueEncryption.SQS_MANAGED,
        )

        Alarm(
            self,
            "OrganizationEventsDeadLetterQueueAlarm",
            metric=events_dead_letter_queue.metric_approximate_number_of_messages_visible(period=Duration.minutes(5)),
            threshold=0,
            comparison_operator=ComparisonOperator.GREATER_THAN_THRESHOLD,
            evaluation_periods=1,
            treat_missing_data=TreatMissingData.NOT_BREACHING,
        )

        # Inline, never add_to_policy: the pipe checks its access on create, and a separate policy can attach after it
        pipe_role = Role(
            self,
            "OrganizationEventsPipeRole",
            assumed_by=ServicePrincipal("pipes.amazonaws.com"),
            inline_policies={
                "OrganizationEventsPipePolicy": PolicyDocument(
                    statements=[
                        PolicyStatement(
                            actions=["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator"],
                            resources=[organizations_table_stream_arn],
                        ),
                        PolicyStatement(actions=["dynamodb:ListStreams"], resources=["*"]),
                        PolicyStatement(actions=["events:PutEvents"], resources=[event_bus_arn]),
                        PolicyStatement(actions=["sqs:SendMessage"], resources=[events_dead_letter_queue.queue_arn]),
                    ]
                )
            },
        )

        CfnPipe(
            self,
            "OrganizationCreatedPipe",
            role_arn=pipe_role.role_arn,
            source=organizations_table_stream_arn,
            source_parameters=CfnPipe.PipeSourceParametersProperty(
                dynamo_db_stream_parameters=CfnPipe.PipeSourceDynamoDBStreamParametersProperty(
                    starting_position="TRIM_HORIZON",
                    maximum_retry_attempts=3,
                    dead_letter_config=CfnPipe.DeadLetterConfigProperty(arn=events_dead_letter_queue.queue_arn),
                ),
                filter_criteria=CfnPipe.FilterCriteriaProperty(filters=[CfnPipe.FilterProperty(pattern=json.dumps({"eventName": ["INSERT"]}))]),
            ),
            target=event_bus_arn,
            target_parameters=CfnPipe.PipeTargetParametersProperty(
                event_bridge_event_bus_parameters=CfnPipe.PipeTargetEventBridgeEventBusParametersProperty(
                    source="modulith-core.organizations",
                    detail_type="organization.created",
                ),
                input_template=json.dumps(_ORGANIZATION_CREATED_EVENT),
            ),
        )
