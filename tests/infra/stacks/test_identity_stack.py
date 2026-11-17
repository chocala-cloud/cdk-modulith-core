import importlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.identity_data_stack import IdentityDataStack
from infra.stacks.identity_stack import IdentityStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_TAG_LIST = [
    {"Key": "Environment", "Value": "DEVELOPMENT"},
    {"Key": "ManagedBy", "Value": "cdk"},
    {"Key": "Module", "Value": "identity"},
    {"Key": "Project", "Value": "cdk-modulith-core"},
]
_TAG_MAP = {"Environment": "DEVELOPMENT", "ManagedBy": "cdk", "Module": "identity", "Project": "cdk-modulith-core"}
_TABLE_ARN = {
    "Fn::GetStackOutput": {
        "StackName": "ModulithCoreIdentityData-development",
        "Region": "eu-west-1",
        "OutputName": "PublishOutputFnGetAttIdentitiesTableCD62DAD4Arn635DB4EF",
    }
}
_TABLE_NAME = {
    "Fn::GetStackOutput": {
        "StackName": "ModulithCoreIdentityData-development",
        "Region": "eu-west-1",
        "OutputName": "PublishOutputRefIdentitiesTableCD62DAD427D20A64",
    }
}
_INDEX_ARN = {"Fn::Join": ["", [_TABLE_ARN, "/index/byIdentityId"]]}
_USER_POOL_ID = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkplatforminfracognitouserpoolidC96584B6F00A464EAD1953AFF4B05118Parameter"}
_USER_POOL_ARN = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkplatforminfracognitouserpoolarnC96584B6F00A464EAD1953AFF4B05118Parameter"}
_BUS_ARN = {"Ref": "SsmParameterValueavilalabsdevelopmentcdkplatforminfraeventsbusarnC96584B6F00A464EAD1953AFF4B05118Parameter"}
_QUEUE_ARN = {"Fn::GetAtt": ["PersonCreatedQueueC83AAA0A", "Arn"]}
_FUNCTIONS = [
    ("modulith-core-identity-create-identity-development", "modulith_core.identity.lambdas.create_identity_function.handler"),
    ("modulith-core-identity-get-identity-development", "modulith_core.identity.lambdas.get_identity_function.handler"),
    ("modulith-core-identity-link-person-to-identity-development", "modulith_core.identity.lambdas.link_person_to_identity_function.handler"),
]


def _build(config: EnvironmentConfig, code_path: Path) -> IdentityStack:
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    data = IdentityDataStack(app, f"ModulithCoreIdentityData-{config.env_slug}", environment_config=config, env=env)
    return IdentityStack(
        app,
        f"ModulithCoreIdentity-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=code_path,
        identities_table=data.identities_table,
    )


def _synth(config: EnvironmentConfig, code_path: Path) -> Template:
    return Template.from_stack(_build(config, code_path))


def _resource(template: Template, resource_type: str, logical_id: str) -> Mapping[str, Any]:
    resources = template.find_resources(resource_type)
    assert logical_id in resources, f"no {resource_type} {logical_id}"
    return resources[logical_id]


def _statements(template: Template, policy_logical_id: str) -> list[dict[str, Any]]:
    statements: list[dict[str, Any]] = _resource(template, "AWS::IAM::Policy", policy_logical_id)["Properties"]["PolicyDocument"]["Statement"]
    return statements


def _parameters(template: Template) -> dict[str, Any]:
    return {resource["Properties"]["Name"]: resource["Properties"]["Value"] for resource in template.find_resources("AWS::SSM::Parameter").values()}


@pytest.fixture
def dev(tmp_path: Path) -> Template:
    return _synth(create_config(), tmp_path)


@pytest.fixture
def prod(tmp_path: Path) -> Template:
    return _synth(create_config(env="PRODUCTION"), tmp_path)


def test_owns_the_functions_queues_rule_and_parameters(dev: Template) -> None:
    dev.resource_count_is("AWS::Lambda::Function", 3)
    dev.resource_count_is("AWS::IAM::Role", 3)
    dev.resource_count_is("AWS::IAM::Policy", 3)
    dev.resource_count_is("AWS::Logs::LogGroup", 1)
    dev.resource_count_is("AWS::SQS::Queue", 2)
    dev.resource_count_is("AWS::SQS::QueuePolicy", 2)
    dev.resource_count_is("AWS::Events::Rule", 1)
    dev.resource_count_is("AWS::Lambda::EventSourceMapping", 1)
    dev.resource_count_is("AWS::SSM::Parameter", 2)
    dev.resource_count_is("AWS::Lambda::Permission", 0)


@pytest.mark.parametrize(("function_name", "handler"), _FUNCTIONS, ids=["create-identity", "get-identity", "link-person-to-identity"])
def test_functions_run_the_identity_artifact_on_python_314_arm64(dev: Template, function_name: str, handler: str) -> None:
    dev.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "FunctionName": function_name,
            "Handler": handler,
            "Runtime": "python3.14",
            "Architectures": ["arm64"],
            "MemorySize": 1024,
            "Timeout": 10,
            "LoggingConfig": {"LogFormat": "JSON", "LogGroup": {"Ref": "IdentityLambdaLogGroupF85A37BC"}},
            "Environment": {
                "Variables": {
                    "IDENTITIES_TABLE_NAME": _TABLE_NAME,
                    "USER_POOL_ID": _USER_POOL_ID,
                    "POWERTOOLS_SERVICE_NAME": "modulith-core-identity",
                }
            },
        },
    )


def test_log_group_keeps_a_month_and_goes_with_the_stack(dev: Template) -> None:
    log_group = _resource(dev, "AWS::Logs::LogGroup", "IdentityLambdaLogGroupF85A37BC")

    assert log_group["Properties"]["LogGroupName"] == "/avila-labs/development/modulith-core-identity-lambda-log-group"
    assert log_group["Properties"]["RetentionInDays"] == 30
    assert (log_group["DeletionPolicy"], log_group["UpdateReplacePolicy"]) == ("Delete", "Delete")


def test_create_identity_can_only_read_and_write_identities(dev: Template) -> None:
    assert _statements(dev, "CreateIdentityFunctionServiceRoleDefaultPolicyDE275AE4") == [
        {"Action": ["dynamodb:GetItem", "dynamodb:PutItem"], "Effect": "Allow", "Resource": _TABLE_ARN},
    ]


def test_get_identity_can_query_the_index_read_identities_and_read_cognito_users(dev: Template) -> None:
    assert _statements(dev, "GetIdentityFunctionServiceRoleDefaultPolicy1CB792D8") == [
        {"Action": "dynamodb:Query", "Effect": "Allow", "Resource": _INDEX_ARN},
        {"Action": "dynamodb:GetItem", "Effect": "Allow", "Resource": _TABLE_ARN},
        {"Action": "cognito-idp:AdminGetUser", "Effect": "Allow", "Resource": _USER_POOL_ARN},
    ]


def test_link_person_to_identity_can_query_the_index_read_and_write_identities_and_consume_its_queue(dev: Template) -> None:
    assert _statements(dev, "LinkPersonToIdentityFunctionServiceRoleDefaultPolicyE1F4FA1D") == [
        {"Action": "dynamodb:Query", "Effect": "Allow", "Resource": _INDEX_ARN},
        {"Action": ["dynamodb:GetItem", "dynamodb:PutItem"], "Effect": "Allow", "Resource": _TABLE_ARN},
        {
            "Action": ["sqs:ChangeMessageVisibility", "sqs:DeleteMessage", "sqs:GetQueueAttributes", "sqs:GetQueueUrl", "sqs:ReceiveMessage"],
            "Effect": "Allow",
            "Resource": _QUEUE_ARN,
        },
    ]


def test_every_policy_belongs_to_its_own_function_role(dev: Template) -> None:
    policies = dev.find_resources("AWS::IAM::Policy")
    assert policies, "no IAM policy in the template: the role check would be vacuous"

    assert {logical_id: policy["Properties"]["Roles"] for logical_id, policy in policies.items()} == {
        "CreateIdentityFunctionServiceRoleDefaultPolicyDE275AE4": [{"Ref": "CreateIdentityFunctionServiceRole656DFC96"}],
        "GetIdentityFunctionServiceRoleDefaultPolicy1CB792D8": [{"Ref": "GetIdentityFunctionServiceRole02DA1AA3"}],
        "LinkPersonToIdentityFunctionServiceRoleDefaultPolicyE1F4FA1D": [{"Ref": "LinkPersonToIdentityFunctionServiceRoleE8021EEF"}],
    }


def test_person_created_rule_listens_on_the_platform_bus(dev: Template) -> None:
    properties = _resource(dev, "AWS::Events::Rule", "PersonCreatedRule395550E5")["Properties"]

    assert properties["EventPattern"] == {"detail-type": ["person.created"], "source": ["modulith-core.person"]}
    assert properties["EventBusName"] == {"Fn::Select": [1, {"Fn::Split": ["/", {"Fn::Select": [5, {"Fn::Split": [":", _BUS_ARN]}]}]}]}
    assert properties["Targets"] == [{"Arn": _QUEUE_ARN, "Id": "Target0"}]


def test_only_the_rule_can_send_to_the_person_created_queue(dev: Template) -> None:
    statements = _resource(dev, "AWS::SQS::QueuePolicy", "PersonCreatedQueuePolicy33353620")["Properties"]["PolicyDocument"]["Statement"]

    assert {
        "Action": ["sqs:GetQueueAttributes", "sqs:GetQueueUrl", "sqs:SendMessage"],
        "Condition": {"ArnEquals": {"aws:SourceArn": {"Fn::GetAtt": ["PersonCreatedRule395550E5", "Arn"]}}},
        "Effect": "Allow",
        "Principal": {"Service": "events.amazonaws.com"},
        "Resource": _QUEUE_ARN,
    } in statements


@pytest.mark.parametrize(
    "policy_logical_id",
    ["PersonCreatedQueuePolicy33353620", "PersonCreatedDeadLetterQueuePolicy8ED2ACC9"],
    ids=["queue", "dead-letter-queue"],
)
def test_queues_refuse_insecure_transport(dev: Template, policy_logical_id: str) -> None:
    statements = _resource(dev, "AWS::SQS::QueuePolicy", policy_logical_id)["Properties"]["PolicyDocument"]["Statement"]

    assert statements[0]["Effect"] == "Deny"
    assert statements[0]["Condition"] == {"Bool": {"aws:SecureTransport": "false"}}


def test_person_created_queue_redrives_to_its_dead_letter_queue(dev: Template) -> None:
    queue = _resource(dev, "AWS::SQS::Queue", "PersonCreatedQueueC83AAA0A")["Properties"]
    dead_letter_queue = _resource(dev, "AWS::SQS::Queue", "PersonCreatedDeadLetterQueue43BD82F5")["Properties"]

    assert queue["QueueName"] == "modulith-core-identity-person-created-development"
    assert queue["VisibilityTimeout"] == 60
    assert queue["RedrivePolicy"] == {"deadLetterTargetArn": {"Fn::GetAtt": ["PersonCreatedDeadLetterQueue43BD82F5", "Arn"]}, "maxReceiveCount": 5}
    assert dead_letter_queue["QueueName"] == "modulith-core-identity-person-created-dlq-development"
    assert dead_letter_queue["MessageRetentionPeriod"] == 1209600
    assert queue["SqsManagedSseEnabled"] is dead_letter_queue["SqsManagedSseEnabled"] is True


def test_link_person_to_identity_reads_the_queue_reporting_batch_item_failures(dev: Template) -> None:
    dev.has_resource_properties(
        "AWS::Lambda::EventSourceMapping",
        {
            "BatchSize": 10,
            "EventSourceArn": _QUEUE_ARN,
            "FunctionName": {"Ref": "LinkPersonToIdentityFunctionE56AC5F0"},
            "FunctionResponseTypes": ["ReportBatchItemFailures"],
        },
    )


def test_publishes_the_function_arns_and_nothing_else(dev: Template) -> None:
    assert _parameters(dev) == {
        "/avila-labs/development/cdk-modulith-core/identity/create-identity-function-arn": {"Fn::GetAtt": ["CreateIdentityFunction577A0C34", "Arn"]},
        "/avila-labs/development/cdk-modulith-core/identity/get-identity-function-arn": {"Fn::GetAtt": ["GetIdentityFunction072F42AE", "Arn"]},
    }


def test_production_publishes_its_own_parameters(prod: Template) -> None:
    assert set(_parameters(prod)) == {
        "/avila-labs/production/cdk-modulith-core/identity/create-identity-function-arn",
        "/avila-labs/production/cdk-modulith-core/identity/get-identity-function-arn",
    }


def test_reads_cognito_and_the_bus_from_the_platform(dev: Template) -> None:
    parameters = dev.to_json()["Parameters"]

    assert {parameter["Default"] for name, parameter in parameters.items() if name != "BootstrapVersion"} == {
        "/avila-labs/development/cdk-platform-infra/cognito/user-pool-id",
        "/avila-labs/development/cdk-platform-infra/cognito/user-pool-arn",
        "/avila-labs/development/cdk-platform-infra/events/bus-arn",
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
        ("AWS::SQS::Queue", _TAG_LIST),
        ("AWS::Events::Rule", _TAG_LIST),
        ("AWS::Lambda::EventSourceMapping", _TAG_LIST),
        ("AWS::SSM::Parameter", _TAG_MAP),
    ],
    ids=["function", "role", "log-group", "queue", "rule", "event-source-mapping", "parameter"],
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
    # Renaming a construct ID makes CloudFormation replace the resource, and a new function ARN breaks the BFF's routes
    assert set(dev.to_json()["Resources"]) == {
        "CreateIdentityFunction577A0C34",
        "CreateIdentityFunctionArnParameter9E9A80BA",
        "CreateIdentityFunctionServiceRole656DFC96",
        "CreateIdentityFunctionServiceRoleDefaultPolicyDE275AE4",
        "GetIdentityFunction072F42AE",
        "GetIdentityFunctionArnParameter630B8D5D",
        "GetIdentityFunctionServiceRole02DA1AA3",
        "GetIdentityFunctionServiceRoleDefaultPolicy1CB792D8",
        "IdentityLambdaLogGroupF85A37BC",
        "LinkPersonToIdentityFunctionE56AC5F0",
        "LinkPersonToIdentityFunctionServiceRoleDefaultPolicyE1F4FA1D",
        "LinkPersonToIdentityFunctionServiceRoleE8021EEF",
        "LinkPersonToIdentityFunctionSqsEventSourceModulithCoreIdentitydevelopmentPersonCreatedQueueA7BB15329FB9DE69",
        "PersonCreatedDeadLetterQueue43BD82F5",
        "PersonCreatedDeadLetterQueuePolicy8ED2ACC9",
        "PersonCreatedQueueC83AAA0A",
        "PersonCreatedQueuePolicy33353620",
        "PersonCreatedRule395550E5",
    }
