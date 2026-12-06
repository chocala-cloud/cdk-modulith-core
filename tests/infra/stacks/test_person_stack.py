import importlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.person_data_stack import PersonDataStack
from infra.stacks.person_stack import PersonStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TAG_LIST = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "person"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]


def _data_output(output_name: str) -> dict[str, Any]:
    return {"Fn::GetStackOutput": {"StackName": "ModulithCorePersonData-development", "Region": "eu-west-1", "OutputName": output_name}}


_TABLE_ARN = _data_output("PublishOutputFnGetAttPersonsTable4C33BA26Arn619E8815")
_TABLE_NAME = _data_output("PublishOutputRefPersonsTable4C33BA26A9C8A979")
_WEB_API_ID = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapiapiidC96584B6F00A464EAD1953AFF4B05118Parameter"}
_SESSION_AUTHORIZER_ID = {
    "Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapisessionauthorizeridC96584B6F00A464EAD1953AFF4B05118Parameter"
}
_CREATE_PERSON_FUNCTION_ARN = {"Fn::GetAtt": ["CreatePersonFunctionF50B44AE", "Arn"]}
_XRAY = {"Action": ["xray:PutTelemetryRecords", "xray:PutTraceSegments"], "Effect": "Allow", "Resource": "*"}


def _build(config: EnvironmentConfig, code_path: Path) -> PersonStack:
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    data = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    return PersonStack(
        app,
        f"ModulithCorePerson-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=code_path,
        persons_table=data.persons_table,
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


def test_owns_the_function_and_its_routes_and_no_pipe(dev: Template) -> None:
    dev.resource_count_is("AWS::Lambda::Function", 1)
    dev.resource_count_is("AWS::IAM::Role", 1)
    dev.resource_count_is("AWS::IAM::Policy", 1)
    dev.resource_count_is("AWS::Logs::LogGroup", 1)
    dev.resource_count_is("AWS::SQS::Queue", 0)
    dev.resource_count_is("AWS::SQS::QueuePolicy", 0)
    dev.resource_count_is("AWS::Pipes::Pipe", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Route", 2)
    dev.resource_count_is("AWS::ApiGatewayV2::Integration", 2)
    dev.resource_count_is("AWS::Lambda::Permission", 2)
    dev.resource_count_is("AWS::SSM::Parameter", 0)


def test_routes_on_the_bff_web_api_without_creating_an_api_or_an_authorizer(dev: Template) -> None:
    dev.resource_count_is("AWS::ApiGatewayV2::Api", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Authorizer", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Stage", 0)


def test_create_person_runs_the_person_artifact_on_python_314_arm64(dev: Template) -> None:
    dev.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "modulith-core-person-create-person-development",
            "Handler": "modulith_core.person.lambdas.http_function.handler",
            "Runtime": "python3.14",
            "Architectures": ["arm64"],
            "MemorySize": 1024,
            "Timeout": 10,
            "TracingConfig": {"Mode": "Active"},
            "LoggingConfig": {"LogFormat": "JSON", "LogGroup": {"Ref": "PersonLambdaLogGroup97CBA32F"}},
            "Environment": {"Variables": {"PERSONS_TABLE_NAME": _TABLE_NAME, "POWERTOOLS_SERVICE_NAME": "modulith-core-person"}},
        },
    )


def test_log_group_keeps_a_month_and_goes_with_the_stack(dev: Template) -> None:
    log_group = _resource(dev, "AWS::Logs::LogGroup", "PersonLambdaLogGroup97CBA32F")

    assert log_group["Properties"]["LogGroupName"] == "/avila-labs/development/modulith-core-person-lambda-log-group"
    assert log_group["Properties"]["RetentionInDays"] == 30
    assert (log_group["DeletionPolicy"], log_group["UpdateReplacePolicy"]) == ("Delete", "Delete")


def test_create_person_can_only_send_traces_and_read_and_write_persons(dev: Template) -> None:
    policy = _resource(dev, "AWS::IAM::Policy", "CreatePersonFunctionServiceRoleDefaultPolicy469DAA67")["Properties"]

    assert policy["PolicyDocument"]["Statement"] == [
        _XRAY,
        {"Action": ["dynamodb:GetItem", "dynamodb:PutItem"], "Effect": "Allow", "Resource": _TABLE_ARN},
    ]
    assert policy["Roles"] == [{"Ref": "CreatePersonFunctionServiceRole00766BC1"}]


def test_no_statement_grants_a_wildcard_but_x_ray(dev: Template) -> None:
    statements: list[dict[str, Any]] = []
    for policy in dev.find_resources("AWS::IAM::Policy").values():
        statements.extend(policy["Properties"]["PolicyDocument"]["Statement"])
    assert statements, "no statement found: the wildcard check would be vacuous"

    wildcards = [statement for statement in statements if "*" in json.dumps(statement["Action"]) or "*" in json.dumps(statement["Resource"])]

    # X-Ray has no resource-level permissions: its two actions are the only wildcard allowed, once per function
    assert wildcards == [_XRAY]


def test_create_person_route_sits_behind_the_session_authorizer(dev: Template) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", "CreatePersonRouteDE15B8AA")["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": "POST /v1/people",
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": "CreatePersonRouteCreatePersonIntegration738C4D51"}]]},
    }


def test_get_person_route_sits_behind_the_session_authorizer(dev: Template) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", "GetPersonRoute6715CDBD")["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": "GET /v1/people/me",
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": "GetPersonRouteGetPersonIntegrationCCB41B07"}]]},
    }


def test_every_route_needs_an_authorizer(dev: Template) -> None:
    routes = dev.find_resources("AWS::ApiGatewayV2::Route")
    assert routes, "no route in the template: the authorizer check would be vacuous"

    assert {logical_id: route["Properties"]["AuthorizationType"] for logical_id, route in routes.items()} == dict.fromkeys(routes, "CUSTOM")


def test_create_person_integration_proxies_the_v2_payload_to_the_function(dev: Template) -> None:
    integration = _resource(dev, "AWS::ApiGatewayV2::Integration", "CreatePersonRouteCreatePersonIntegration738C4D51")["Properties"]

    assert integration == {
        "ApiId": _WEB_API_ID,
        "IntegrationType": "AWS_PROXY",
        "IntegrationUri": _CREATE_PERSON_FUNCTION_ARN,
        "PayloadFormatVersion": "2.0",
    }


def test_get_person_integration_proxies_the_v2_payload_to_the_same_function(dev: Template) -> None:
    integration = _resource(dev, "AWS::ApiGatewayV2::Integration", "GetPersonRouteGetPersonIntegrationCCB41B07")["Properties"]

    assert integration == {
        "ApiId": _WEB_API_ID,
        "IntegrationType": "AWS_PROXY",
        "IntegrationUri": _CREATE_PERSON_FUNCTION_ARN,
        "PayloadFormatVersion": "2.0",
    }


def test_only_the_web_api_people_path_can_invoke_create_person(dev: Template) -> None:
    permission = _resource(dev, "AWS::Lambda::Permission", "CreatePersonRouteCreatePersonIntegrationPermission4281CBD0")["Properties"]

    assert permission == {
        "Action": "lambda:InvokeFunction",
        "FunctionName": _CREATE_PERSON_FUNCTION_ARN,
        "Principal": "apigateway.amazonaws.com",
        "SourceArn": {"Fn::Join": ["", ["arn:aws:execute-api:eu-west-1:111111111111:", _WEB_API_ID, "/*/*/v1/people"]]},
    }


def test_only_the_web_api_people_me_path_can_invoke_the_function_for_get_person(dev: Template) -> None:
    permission = _resource(dev, "AWS::Lambda::Permission", "GetPersonRouteGetPersonIntegrationPermissionB376246B")["Properties"]

    assert permission == {
        "Action": "lambda:InvokeFunction",
        "FunctionName": _CREATE_PERSON_FUNCTION_ARN,
        "Principal": "apigateway.amazonaws.com",
        "SourceArn": {"Fn::Join": ["", ["arn:aws:execute-api:eu-west-1:111111111111:", _WEB_API_ID, "/*/*/v1/people/me"]]},
    }


def test_reads_the_web_api_from_ssm(dev: Template) -> None:
    assert _parameter_defaults(dev) == {
        "/avila-labs/development/cdk-bff-subscriptions/web-api/api-id",
        "/avila-labs/development/cdk-bff-subscriptions/web-api/session-authorizer-id",
    }


def test_production_reads_its_own_parameters(prod: Template) -> None:
    assert _parameter_defaults(prod) == {
        "/avila-labs/production/cdk-bff-subscriptions/web-api/api-id",
        "/avila-labs/production/cdk-bff-subscriptions/web-api/session-authorizer-id",
    }


def test_every_handler_resolves_to_a_function(dev: Template) -> None:
    handlers = [function["Properties"]["Handler"] for function in dev.find_resources("AWS::Lambda::Function").values()]
    assert handlers, "no function in the template: the handler check would be vacuous"

    for handler in handlers:
        module_name, _, function_name = handler.rpartition(".")
        assert callable(getattr(importlib.import_module(module_name), function_name)), handler


@pytest.mark.parametrize(
    ("resource_type", "tags"),
    [
        ("AWS::Lambda::Function", _TAG_LIST),
        ("AWS::IAM::Role", _TAG_LIST),
        ("AWS::Logs::LogGroup", _TAG_LIST),
    ],
    ids=["function", "role", "log-group"],
)
def test_resources_are_tagged(dev: Template, resource_type: str, tags: object) -> None:
    resources = dev.find_resources(resource_type)
    assert resources, f"no {resource_type} in the template: the tag check would be vacuous"

    assert [resource["Properties"]["Tags"] for resource in resources.values()] == [tags] * len(resources)


def test_exposes_every_function_to_the_dashboard(tmp_path: Path) -> None:
    stack = _build(create_config(), tmp_path)
    functions = Template.from_stack(stack).find_resources("AWS::Lambda::Function")
    assert functions, "no function in the template: the check would be vacuous"

    assert {stack.resolve(function.function_name)["Ref"] for function in stack.functions} == set(functions)


def test_logical_ids_never_change(dev: Template) -> None:
    # Renaming a construct ID makes CloudFormation replace the resource: a replaced route fails, its key already exists on the API
    assert set(dev.to_json()["Resources"]) == {
        "CreatePersonFunctionF50B44AE",
        "CreatePersonFunctionServiceRole00766BC1",
        "CreatePersonFunctionServiceRoleDefaultPolicy469DAA67",
        "CreatePersonRouteCreatePersonIntegration738C4D51",
        "CreatePersonRouteCreatePersonIntegrationPermission4281CBD0",
        "CreatePersonRouteDE15B8AA",
        "GetPersonRoute6715CDBD",
        "GetPersonRouteGetPersonIntegrationCCB41B07",
        "GetPersonRouteGetPersonIntegrationPermissionB376246B",
        "PersonLambdaLogGroup97CBA32F",
    }
