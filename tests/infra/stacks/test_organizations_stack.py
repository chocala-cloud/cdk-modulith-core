import importlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template
from aws_cdk.aws_dynamodb import TableV2

from infra.config.environment import EnvironmentConfig
from infra.stacks.organizations_data_stack import OrganizationsDataStack
from infra.stacks.organizations_stack import OrganizationsStack
from infra.stacks.person_data_stack import PersonDataStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TAG_LIST = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "organizations"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]
_TAG_MAP = {"Environment": "DEVELOPMENT", "ManagedBy": "cdk", "Module": "organizations", "Project": "cdk-modulith-core"}


def _data_output(output_name: str) -> dict[str, Any]:
    return {"Fn::GetStackOutput": {"StackName": "ModulithCoreOrganizationsData-development", "Region": "eu-west-1", "OutputName": output_name}}


def _person_data_output(output_name: str) -> dict[str, Any]:
    return {"Fn::GetStackOutput": {"StackName": "ModulithCorePersonData-development", "Region": "eu-west-1", "OutputName": output_name}}


_ORGANIZATIONS_TABLE_ARN = _data_output("PublishOutputFnGetAttOrganizationsTable01047E98ArnFD2ED740")
_ORGANIZATION_SLUGS_TABLE_ARN = _data_output("PublishOutputFnGetAttOrganizationSlugsTable695FB4A7Arn86443027")
_MEMBERS_TABLE_ARN = _data_output("PublishOutputFnGetAttMembersTableF1AE6D26Arn1F88C881")
_SUBSCRIBER_COUNTERS_TABLE_ARN = _data_output("PublishOutputFnGetAttSubscriberCountersTable3302B899Arn34F9C18B")
_ORGANIZATIONS_STREAM_ARN = _data_output("PublishOutputFnGetAttOrganizationsTable01047E98StreamArn4E2F014B")
_PERSONS_TABLE_ARN = _person_data_output("PublishOutputFnGetAttPersonsTable4C33BA26Arn619E8815")
_WEB_API_ID = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapiapiidC96584B6F00A464EAD1953AFF4B05118Parameter"}
_SESSION_AUTHORIZER_ID = {
    "Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapisessionauthorizeridC96584B6F00A464EAD1953AFF4B05118Parameter"
}
_EVENT_BUS_ARN = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkplatforminfraeventsbusarnC96584B6F00A464EAD1953AFF4B05118Parameter"}
_FUNCTION_ARN = {"Fn::GetAtt": ["OrganizationsHttpFunction9541C5E9", "Arn"]}
_DEAD_LETTER_QUEUE_ARN = {"Fn::GetAtt": ["OrganizationEventsDeadLetterQueue16568E44", "Arn"]}
_XRAY = {"Action": ["xray:PutTelemetryRecords", "xray:PutTraceSegments"], "Effect": "Allow", "Resource": "*"}
_LIST_STREAMS = {"Action": "dynamodb:ListStreams", "Effect": "Allow", "Resource": "*"}


def _build(config: EnvironmentConfig, code_path: Path) -> OrganizationsStack:
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    person_data = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    data = OrganizationsDataStack(app, f"ModulithCoreOrganizationsData-{config.env_slug}", environment_config=config, env=env)
    return OrganizationsStack(
        app,
        f"ModulithCoreOrganizations-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=code_path,
        organizations_table=data.organizations_table,
        organization_slugs_table=data.organization_slugs_table,
        members_table=data.members_table,
        subscriber_counters_table=data.subscriber_counters_table,
        persons_table=person_data.persons_table,
    )


def _synth(config: EnvironmentConfig, code_path: Path) -> Template:
    return Template.from_stack(_build(config, code_path))


def _resource(template: Template, resource_type: str, logical_id: str) -> Mapping[str, Any]:
    resources = template.find_resources(resource_type)
    assert logical_id in resources, f"no {resource_type} {logical_id}"
    return resources[logical_id]


def _parameter_defaults(template: Template) -> set[str]:
    parameters = template.to_json()["Parameters"]
    return {parameter["Default"] for name, parameter in parameters.items() if name != "BootstrapVersion"}


@pytest.fixture
def dev(tmp_path: Path) -> Template:
    return _synth(create_config(), tmp_path)


@pytest.fixture
def prod(tmp_path: Path) -> Template:
    return _synth(create_config(env="PRODUCTION"), tmp_path)


def test_owns_the_function_its_routes_and_the_organization_created_pipe(dev: Template) -> None:
    dev.resource_count_is("AWS::Lambda::Function", 1)
    dev.resource_count_is("AWS::IAM::Role", 2)
    dev.resource_count_is("AWS::IAM::Policy", 1)
    dev.resource_count_is("AWS::Logs::LogGroup", 1)
    dev.resource_count_is("AWS::ApiGatewayV2::Route", 3)
    dev.resource_count_is("AWS::ApiGatewayV2::Integration", 3)
    dev.resource_count_is("AWS::Lambda::Permission", 3)
    dev.resource_count_is("AWS::Pipes::Pipe", 1)
    dev.resource_count_is("AWS::SQS::Queue", 1)
    dev.resource_count_is("AWS::SQS::QueuePolicy", 0)
    dev.resource_count_is("AWS::CloudWatch::Alarm", 1)
    dev.resource_count_is("AWS::SSM::Parameter", 0)


def test_routes_on_the_bff_web_api_without_creating_an_api_or_an_authorizer(dev: Template) -> None:
    dev.resource_count_is("AWS::ApiGatewayV2::Api", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Authorizer", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Stage", 0)


def test_organizations_function_runs_the_organizations_artifact_on_python_314_arm64(dev: Template) -> None:
    dev.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "modulith-core-organizations-http-development",
            "Handler": "modulith_core.organizations.lambdas.http_function.handler",
            "Runtime": "python3.14",
            "Architectures": ["arm64"],
            "MemorySize": 1024,
            "Timeout": 10,
            "TracingConfig": {"Mode": "Active"},
            "LoggingConfig": {"LogFormat": "JSON", "LogGroup": {"Ref": "OrganizationsLambdaLogGroupC518F36C"}},
        },
    )


def test_organizations_function_gets_its_four_tables_and_the_persons_table(dev: Template) -> None:
    function = _resource(dev, "AWS::Lambda::Function", "OrganizationsHttpFunction9541C5E9")["Properties"]

    assert function["Environment"] == {
        "Variables": {
            "ORGANIZATIONS_TABLE_NAME": _data_output("PublishOutputRefOrganizationsTable01047E98AD275790"),
            "ORGANIZATION_SLUGS_TABLE_NAME": _data_output("PublishOutputRefOrganizationSlugsTable695FB4A7058E8316"),
            "MEMBERS_TABLE_NAME": _data_output("PublishOutputRefMembersTableF1AE6D26015DA125"),
            "SUBSCRIBER_COUNTERS_TABLE_NAME": _data_output("PublishOutputRefSubscriberCountersTable3302B899A5E88F85"),
            "PERSONS_TABLE_NAME": _person_data_output("PublishOutputRefPersonsTable4C33BA26A9C8A979"),
            "POWERTOOLS_SERVICE_NAME": "modulith-core-organizations",
        }
    }


def test_log_group_keeps_a_month_and_goes_with_the_stack(dev: Template) -> None:
    log_group = _resource(dev, "AWS::Logs::LogGroup", "OrganizationsLambdaLogGroupC518F36C")

    assert log_group["Properties"]["LogGroupName"] == "/avila-labs/development/modulith-core-organizations-lambda-log-group"
    assert log_group["Properties"]["RetentionInDays"] == 30
    assert (log_group["DeletionPolicy"], log_group["UpdateReplacePolicy"]) == ("Delete", "Delete")


def test_organizations_function_can_only_send_traces_and_use_its_tables_and_read_persons(dev: Template) -> None:
    policy = _resource(dev, "AWS::IAM::Policy", "OrganizationsHttpFunctionServiceRoleDefaultPolicy7D0A174D")["Properties"]

    assert policy["PolicyDocument"]["Statement"] == [
        _XRAY,
        {
            "Action": ["dynamodb:BatchGetItem", "dynamodb:GetItem", "dynamodb:PutItem"],
            "Effect": "Allow",
            "Resource": [_ORGANIZATION_SLUGS_TABLE_ARN, _ORGANIZATIONS_TABLE_ARN],
        },
        {"Action": "dynamodb:PutItem", "Effect": "Allow", "Resource": _MEMBERS_TABLE_ARN},
        {"Action": "dynamodb:Query", "Effect": "Allow", "Resource": {"Fn::Join": ["", [_MEMBERS_TABLE_ARN, "/index/byPerson"]]}},
        {"Action": "dynamodb:UpdateItem", "Effect": "Allow", "Resource": _SUBSCRIBER_COUNTERS_TABLE_ARN},
        {"Action": "dynamodb:GetItem", "Effect": "Allow", "Resource": _PERSONS_TABLE_ARN},
    ]
    assert policy["Roles"] == [{"Ref": "OrganizationsHttpFunctionServiceRole4892A0C2"}]


def test_pipe_role_can_only_read_the_stream_publish_on_the_bus_and_dead_letter(dev: Template) -> None:
    role = _resource(dev, "AWS::IAM::Role", "OrganizationEventsPipeRoleB746D597")["Properties"]

    assert role["Policies"] == [
        {
            "PolicyName": "OrganizationEventsPipePolicy",
            "PolicyDocument": {
                "Statement": [
                    {
                        "Action": ["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator"],
                        "Effect": "Allow",
                        "Resource": _ORGANIZATIONS_STREAM_ARN,
                    },
                    _LIST_STREAMS,
                    {"Action": "events:PutEvents", "Effect": "Allow", "Resource": _EVENT_BUS_ARN},
                    {"Action": "sqs:SendMessage", "Effect": "Allow", "Resource": _DEAD_LETTER_QUEUE_ARN},
                ],
                "Version": "2012-10-17",
            },
        }
    ]


def test_no_separate_policy_grants_the_pipe_role_so_the_pipe_never_starts_without_its_permissions(dev: Template) -> None:
    policies = dev.find_resources("AWS::IAM::Policy")
    assert policies, "no policy in the template: the check would be vacuous"

    attached_roles: list[object] = []
    for policy in policies.values():
        attached_roles.extend(policy["Properties"]["Roles"])

    # The pipe waits only for its role: a separate policy may attach after the pipe has checked its access
    assert {"Ref": "OrganizationEventsPipeRoleB746D597"} not in attached_roles


def test_pipe_role_is_assumed_only_by_pipes(dev: Template) -> None:
    role = _resource(dev, "AWS::IAM::Role", "OrganizationEventsPipeRoleB746D597")["Properties"]

    assert role["AssumeRolePolicyDocument"] == {
        "Statement": [{"Action": "sts:AssumeRole", "Effect": "Allow", "Principal": {"Service": "pipes.amazonaws.com"}}],
        "Version": "2012-10-17",
    }


def test_no_statement_grants_a_wildcard_but_x_ray_and_list_streams(dev: Template) -> None:
    documents = [policy["Properties"]["PolicyDocument"] for policy in dev.find_resources("AWS::IAM::Policy").values()]
    for role in dev.find_resources("AWS::IAM::Role").values():
        documents.extend(inline["PolicyDocument"] for inline in role["Properties"].get("Policies", []))
    statements: list[dict[str, Any]] = []
    for document in documents:
        statements.extend(document["Statement"])
    assert statements, "no statement found: the wildcard check would be vacuous"

    wildcards = [statement for statement in statements if "*" in json.dumps(statement["Action"]) or "*" in json.dumps(statement["Resource"])]

    # X-Ray and ListStreams take no resource: they are the only wildcards allowed
    assert wildcards == [_XRAY, _LIST_STREAMS]


def test_pipe_sends_each_new_organization_from_the_stream_to_the_platform_bus(dev: Template) -> None:
    pipe = _resource(dev, "AWS::Pipes::Pipe", "OrganizationCreatedPipe")["Properties"]

    assert pipe["RoleArn"] == {"Fn::GetAtt": ["OrganizationEventsPipeRoleB746D597", "Arn"]}
    assert pipe["Source"] == _ORGANIZATIONS_STREAM_ARN
    assert pipe["SourceParameters"] == {
        "DynamoDBStreamParameters": {
            "DeadLetterConfig": {"Arn": _DEAD_LETTER_QUEUE_ARN},
            "MaximumRetryAttempts": 3,
            "StartingPosition": "TRIM_HORIZON",
        },
        "FilterCriteria": {"Filters": [{"Pattern": '{"eventName": ["INSERT"]}'}]},
    }
    assert pipe["Target"] == _EVENT_BUS_ARN
    assert pipe["Tags"] == _TAG_MAP


def test_pipe_publishes_organization_created_with_the_organization_as_its_data(dev: Template) -> None:
    target_parameters = _resource(dev, "AWS::Pipes::Pipe", "OrganizationCreatedPipe")["Properties"]["TargetParameters"]

    assert target_parameters["EventBridgeEventBusParameters"] == {"DetailType": "organization.created", "Source": "modulith-core.organizations"}
    assert json.loads(target_parameters["InputTemplate"]) == {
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


def test_dead_letter_queue_keeps_two_weeks_encrypted(dev: Template) -> None:
    queue = _resource(dev, "AWS::SQS::Queue", "OrganizationEventsDeadLetterQueue16568E44")

    assert queue["Properties"]["MessageRetentionPeriod"] == 1209600
    assert queue["Properties"]["SqsManagedSseEnabled"] is True
    assert "RedrivePolicy" not in queue["Properties"]
    assert (queue["DeletionPolicy"], queue["UpdateReplacePolicy"]) == ("Delete", "Delete")


def test_dead_letter_queue_alarm_fires_on_the_first_message_without_an_action(dev: Template) -> None:
    alarm = _resource(dev, "AWS::CloudWatch::Alarm", "OrganizationEventsDeadLetterQueueAlarm0DD62380")["Properties"]

    assert {name: value for name, value in alarm.items() if name != "Tags"} == {
        "ComparisonOperator": "GreaterThanThreshold",
        "Dimensions": [{"Name": "QueueName", "Value": {"Fn::GetAtt": ["OrganizationEventsDeadLetterQueue16568E44", "QueueName"]}}],
        "EvaluationPeriods": 1,
        "MetricName": "ApproximateNumberOfMessagesVisible",
        "Namespace": "AWS/SQS",
        "Period": 300,
        "Statistic": "Maximum",
        "Threshold": 0,
        "TreatMissingData": "notBreaching",
    }


@pytest.mark.parametrize(
    ("logical_id", "route_key", "integration"),
    [
        ("CreateOrganizationRouteC05A9FF1", "POST /v1/organizations", "CreateOrganizationRouteCreateOrganizationIntegration5FD86ACB"),
        (
            "CheckOrganizationSlugRoute866F1285",
            "GET /v1/organizations/slugs/{slug}",
            "CheckOrganizationSlugRouteCheckOrganizationSlugIntegration96E94A5C",
        ),
        (
            "ListPersonOrganizationsRoute19D8C3A8",
            "GET /v1/people/me/organizations",
            "ListPersonOrganizationsRouteListPersonOrganizationsIntegrationBF308909",
        ),
    ],
    ids=["create-organization", "check-organization-slug", "list-person-organizations"],
)
def test_route_sits_behind_the_session_authorizer(dev: Template, logical_id: str, route_key: str, integration: str) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", logical_id)["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": route_key,
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": integration}]]},
    }


def test_every_route_needs_an_authorizer(dev: Template) -> None:
    routes = dev.find_resources("AWS::ApiGatewayV2::Route")
    assert routes, "no route in the template: the authorizer check would be vacuous"

    assert {logical_id: route["Properties"]["AuthorizationType"] for logical_id, route in routes.items()} == dict.fromkeys(routes, "CUSTOM")


def test_every_integration_proxies_the_v2_payload_to_the_organizations_function(dev: Template) -> None:
    integrations = dev.find_resources("AWS::ApiGatewayV2::Integration")
    assert integrations, "no integration in the template: the check would be vacuous"

    assert [integration["Properties"] for integration in integrations.values()] == [
        {"ApiId": _WEB_API_ID, "IntegrationType": "AWS_PROXY", "IntegrationUri": _FUNCTION_ARN, "PayloadFormatVersion": "2.0"}
    ] * len(integrations)


@pytest.mark.parametrize(
    ("logical_id", "path"),
    [
        ("CreateOrganizationRouteCreateOrganizationIntegrationPermissionCE559EA5", "/*/*/v1/organizations"),
        ("CheckOrganizationSlugRouteCheckOrganizationSlugIntegrationPermission2F4A676F", "/*/*/v1/organizations/slugs/{slug}"),
        ("ListPersonOrganizationsRouteListPersonOrganizationsIntegrationPermission9DE54C5F", "/*/*/v1/people/me/organizations"),
    ],
    ids=["create-organization", "check-organization-slug", "list-person-organizations"],
)
def test_only_the_web_api_path_of_the_route_can_invoke_the_function(dev: Template, logical_id: str, path: str) -> None:
    permission = _resource(dev, "AWS::Lambda::Permission", logical_id)["Properties"]

    assert permission == {
        "Action": "lambda:InvokeFunction",
        "FunctionName": _FUNCTION_ARN,
        "Principal": "apigateway.amazonaws.com",
        "SourceArn": {"Fn::Join": ["", ["arn:aws:execute-api:eu-west-1:111111111111:", _WEB_API_ID, path]]},
    }


def test_reads_the_web_api_and_the_event_bus_from_ssm(dev: Template) -> None:
    assert _parameter_defaults(dev) == {
        "/avila-labs/development/cdk-bff-subscriptions/web-api/api-id",
        "/avila-labs/development/cdk-bff-subscriptions/web-api/session-authorizer-id",
        "/avila-labs/development/cdk-platform-infra/events/bus-arn",
    }


def test_production_reads_its_own_parameters(prod: Template) -> None:
    assert _parameter_defaults(prod) == {
        "/avila-labs/production/cdk-bff-subscriptions/web-api/api-id",
        "/avila-labs/production/cdk-bff-subscriptions/web-api/session-authorizer-id",
        "/avila-labs/production/cdk-platform-infra/events/bus-arn",
    }


def test_every_handler_resolves_to_a_function(dev: Template) -> None:
    handlers = [function["Properties"]["Handler"] for function in dev.find_resources("AWS::Lambda::Function").values()]
    assert handlers, "no function in the template: the handler check would be vacuous"

    for handler in handlers:
        module_name, _, function_name = handler.rpartition(".")
        assert callable(getattr(importlib.import_module(module_name), function_name)), handler


@pytest.mark.parametrize(
    "resource_type",
    ["AWS::Lambda::Function", "AWS::IAM::Role", "AWS::Logs::LogGroup", "AWS::SQS::Queue", "AWS::CloudWatch::Alarm"],
    ids=["function", "role", "log-group", "queue", "alarm"],
)
def test_resources_are_tagged(dev: Template, resource_type: str) -> None:
    resources = dev.find_resources(resource_type)
    assert resources, f"no {resource_type} in the template: the tag check would be vacuous"

    assert [resource["Properties"]["Tags"] for resource in resources.values()] == [_TAG_LIST] * len(resources)


def test_exposes_every_function_to_the_dashboard(tmp_path: Path) -> None:
    stack = _build(create_config(), tmp_path)
    functions = Template.from_stack(stack).find_resources("AWS::Lambda::Function")
    assert functions, "no function in the template: the check would be vacuous"

    assert {stack.resolve(function.function_name)["Ref"] for function in stack.functions} == set(functions)


def test_refuses_an_organizations_table_without_a_stream_arn(tmp_path: Path) -> None:
    config = create_config()
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    person_data = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    data = OrganizationsDataStack(app, f"ModulithCoreOrganizationsData-{config.env_slug}", environment_config=config, env=env)
    # An imported table knows no stream: a TableV2 always answers a token, even without a stream
    without_stream = TableV2.from_table_arn(data, "ImportedOrganizationsTable", "arn:aws:dynamodb:eu-west-1:111111111111:table/organizations")

    with pytest.raises(ValueError, match=r"^the organizations table needs its stream to publish organization\.created$"):
        OrganizationsStack(
            app,
            f"ModulithCoreOrganizations-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=tmp_path,
            organizations_table=without_stream,
            organization_slugs_table=data.organization_slugs_table,
            members_table=data.members_table,
            subscriber_counters_table=data.subscriber_counters_table,
            persons_table=person_data.persons_table,
        )


def test_logical_ids_never_change(dev: Template) -> None:
    # Renaming a construct ID makes CloudFormation replace the resource: a replaced route fails, its key already exists on the API
    assert set(dev.to_json()["Resources"]) == {
        "CheckOrganizationSlugRoute866F1285",
        "CheckOrganizationSlugRouteCheckOrganizationSlugIntegration96E94A5C",
        "CheckOrganizationSlugRouteCheckOrganizationSlugIntegrationPermission2F4A676F",
        "CreateOrganizationRouteC05A9FF1",
        "CreateOrganizationRouteCreateOrganizationIntegration5FD86ACB",
        "CreateOrganizationRouteCreateOrganizationIntegrationPermissionCE559EA5",
        "ListPersonOrganizationsRoute19D8C3A8",
        "ListPersonOrganizationsRouteListPersonOrganizationsIntegrationBF308909",
        "ListPersonOrganizationsRouteListPersonOrganizationsIntegrationPermission9DE54C5F",
        "OrganizationCreatedPipe",
        "OrganizationEventsDeadLetterQueue16568E44",
        "OrganizationEventsDeadLetterQueueAlarm0DD62380",
        "OrganizationEventsPipeRoleB746D597",
        "OrganizationsHttpFunction9541C5E9",
        "OrganizationsHttpFunctionServiceRole4892A0C2",
        "OrganizationsHttpFunctionServiceRoleDefaultPolicy7D0A174D",
        "OrganizationsLambdaLogGroupC518F36C",
    }
