import importlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.catalog_stack import CatalogStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TAG_LIST = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "catalog"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]
_WEB_API_ID = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapiapiidC96584B6F00A464EAD1953AFF4B05118Parameter"}
_SESSION_AUTHORIZER_ID = {
    "Ref": "SsmParameterValueavilalabsdevelopmentcdkbffsubscriptionswebapisessionauthorizeridC96584B6F00A464EAD1953AFF4B05118Parameter"
}
_CATALOG_FUNCTION_ARN = {"Fn::GetAtt": ["CatalogHttpFunctionFB5CEC4A", "Arn"]}
_XRAY = {"Action": ["xray:PutTelemetryRecords", "xray:PutTraceSegments"], "Effect": "Allow", "Resource": "*"}


def _build(config: EnvironmentConfig, code_path: Path) -> CatalogStack:
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    return CatalogStack(app, f"ModulithCoreCatalog-{config.env_slug}", environment_config=config, env=env, code_path=code_path)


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


def test_owns_the_function_and_its_routes_and_no_table(dev: Template) -> None:
    dev.resource_count_is("AWS::Lambda::Function", 1)
    dev.resource_count_is("AWS::IAM::Role", 1)
    dev.resource_count_is("AWS::IAM::Policy", 1)
    dev.resource_count_is("AWS::Logs::LogGroup", 1)
    dev.resource_count_is("AWS::DynamoDB::GlobalTable", 0)
    dev.resource_count_is("AWS::SQS::Queue", 0)
    dev.resource_count_is("AWS::Pipes::Pipe", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Route", 3)
    dev.resource_count_is("AWS::ApiGatewayV2::Integration", 3)
    dev.resource_count_is("AWS::Lambda::Permission", 3)
    dev.resource_count_is("AWS::SSM::Parameter", 0)


def test_routes_on_the_bff_web_api_without_creating_an_api_or_an_authorizer(dev: Template) -> None:
    dev.resource_count_is("AWS::ApiGatewayV2::Api", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Authorizer", 0)
    dev.resource_count_is("AWS::ApiGatewayV2::Stage", 0)


def test_catalog_function_runs_the_catalog_artifact_on_python_314_arm64(dev: Template) -> None:
    dev.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": "modulith-core-catalog-http-development",
            "Handler": "modulith_core.catalog.lambdas.http_function.handler",
            "Runtime": "python3.14",
            "Architectures": ["arm64"],
            "MemorySize": 1024,
            "Timeout": 10,
            "TracingConfig": {"Mode": "Active"},
            "LoggingConfig": {"LogFormat": "JSON", "LogGroup": {"Ref": "CatalogLambdaLogGroup1127AA07"}},
            "Environment": {"Variables": {"POWERTOOLS_SERVICE_NAME": "modulith-core-catalog"}},
        },
    )


def test_production_function_has_its_own_name(prod: Template) -> None:
    prod.has_resource_properties("AWS::Lambda::Function", {"FunctionName": "modulith-core-catalog-http-production"})


def test_log_group_keeps_a_month_and_goes_with_the_stack(dev: Template) -> None:
    log_group = _resource(dev, "AWS::Logs::LogGroup", "CatalogLambdaLogGroup1127AA07")

    assert log_group["Properties"]["LogGroupName"] == "/avila-labs/development/modulith-core-catalog-lambda-log-group"
    assert log_group["Properties"]["RetentionInDays"] == 30
    assert (log_group["DeletionPolicy"], log_group["UpdateReplacePolicy"]) == ("Delete", "Delete")


def test_catalog_function_can_only_send_traces(dev: Template) -> None:
    policy = _resource(dev, "AWS::IAM::Policy", "CatalogHttpFunctionServiceRoleDefaultPolicyA5BA33F4")["Properties"]

    assert policy["PolicyDocument"]["Statement"] == [_XRAY]
    assert policy["Roles"] == [{"Ref": "CatalogHttpFunctionServiceRole685DC123"}]


def test_no_statement_grants_a_wildcard_but_x_ray(dev: Template) -> None:
    statements: list[dict[str, Any]] = []
    for policy in dev.find_resources("AWS::IAM::Policy").values():
        statements.extend(policy["Properties"]["PolicyDocument"]["Statement"])
    assert statements, "no statement found: the wildcard check would be vacuous"

    wildcards = [statement for statement in statements if "*" in json.dumps(statement["Action"]) or "*" in json.dumps(statement["Resource"])]

    assert wildcards == [_XRAY]


def test_list_categories_route_sits_behind_the_session_authorizer(dev: Template) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", "ListCategoriesRoute370189F0")["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": "GET /v1/organizations/categories",
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": "ListCategoriesRouteListCategoriesIntegration7AF883D6"}]]},
    }


def test_list_values_route_sits_behind_the_session_authorizer(dev: Template) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", "ListValuesRoute50E7FADE")["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": "GET /v1/values",
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": "ListValuesRouteListValuesIntegrationC80EB3BC"}]]},
    }


def test_list_plans_route_sits_behind_the_session_authorizer(dev: Template) -> None:
    route = _resource(dev, "AWS::ApiGatewayV2::Route", "ListPlansRoute8DFA9912")["Properties"]

    assert route == {
        "ApiId": _WEB_API_ID,
        "AuthorizationType": "CUSTOM",
        "AuthorizerId": _SESSION_AUTHORIZER_ID,
        "RouteKey": "GET /v1/plans",
        "Target": {"Fn::Join": ["", ["integrations/", {"Ref": "ListPlansRouteListPlansIntegration039CD8B3"}]]},
    }


def test_every_route_needs_an_authorizer(dev: Template) -> None:
    routes = dev.find_resources("AWS::ApiGatewayV2::Route")
    assert routes, "no route in the template: the authorizer check would be vacuous"

    assert {logical_id: route["Properties"]["AuthorizationType"] for logical_id, route in routes.items()} == dict.fromkeys(routes, "CUSTOM")


@pytest.mark.parametrize(
    "logical_id",
    [
        "ListCategoriesRouteListCategoriesIntegration7AF883D6",
        "ListValuesRouteListValuesIntegrationC80EB3BC",
        "ListPlansRouteListPlansIntegration039CD8B3",
    ],
    ids=["categories", "values", "plans"],
)
def test_every_integration_proxies_the_v2_payload_to_the_catalog_function(dev: Template, logical_id: str) -> None:
    integration = _resource(dev, "AWS::ApiGatewayV2::Integration", logical_id)["Properties"]

    assert integration == {
        "ApiId": _WEB_API_ID,
        "IntegrationType": "AWS_PROXY",
        "IntegrationUri": _CATALOG_FUNCTION_ARN,
        "PayloadFormatVersion": "2.0",
    }


@pytest.mark.parametrize(
    ("logical_id", "path"),
    [
        ("ListCategoriesRouteListCategoriesIntegrationPermission407ABB24", "/*/*/v1/organizations/categories"),
        ("ListValuesRouteListValuesIntegrationPermission76E68625", "/*/*/v1/values"),
        ("ListPlansRouteListPlansIntegrationPermissionF5C7FD75", "/*/*/v1/plans"),
    ],
    ids=["categories", "values", "plans"],
)
def test_only_the_web_api_path_of_each_route_can_invoke_the_catalog_function(dev: Template, logical_id: str, path: str) -> None:
    permission = _resource(dev, "AWS::Lambda::Permission", logical_id)["Properties"]

    assert permission == {
        "Action": "lambda:InvokeFunction",
        "FunctionName": _CATALOG_FUNCTION_ARN,
        "Principal": "apigateway.amazonaws.com",
        "SourceArn": {"Fn::Join": ["", ["arn:aws:execute-api:eu-west-1:111111111111:", _WEB_API_ID, path]]},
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
        "CatalogHttpFunctionFB5CEC4A",
        "CatalogHttpFunctionServiceRole685DC123",
        "CatalogHttpFunctionServiceRoleDefaultPolicyA5BA33F4",
        "CatalogLambdaLogGroup1127AA07",
        "ListCategoriesRoute370189F0",
        "ListCategoriesRouteListCategoriesIntegration7AF883D6",
        "ListCategoriesRouteListCategoriesIntegrationPermission407ABB24",
        "ListPlansRoute8DFA9912",
        "ListPlansRouteListPlansIntegration039CD8B3",
        "ListPlansRouteListPlansIntegrationPermissionF5C7FD75",
        "ListValuesRoute50E7FADE",
        "ListValuesRouteListValuesIntegrationC80EB3BC",
        "ListValuesRouteListValuesIntegrationPermission76E68625",
    }
