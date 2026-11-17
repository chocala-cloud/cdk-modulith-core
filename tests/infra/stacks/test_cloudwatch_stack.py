import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.config.environment import EnvironmentConfig
from infra.stacks.cloudwatch_stack import CloudWatchStack
from infra.stacks.identity_data_stack import IdentityDataStack
from infra.stacks.identity_stack import IdentityStack
from infra.stacks.person_data_stack import PersonDataStack
from infra.stacks.person_stack import PersonStack
from tests.support.cdk_app import create_app
from tests.support.factory.config import TEST_ACCOUNT, create_config

pytestmark = pytest.mark.infra

_DASHBOARD = "LambdaDashboard37109804"
_CREATE_IDENTITY = "<ModulithCoreIdentity-development:eu-west-1:PublishOutputRefCreateIdentityFunction577A0C34556757F3>"
_GET_IDENTITY = "<ModulithCoreIdentity-development:eu-west-1:PublishOutputRefGetIdentityFunction072F42AE1E7C29EA>"
_LINK_PERSON_TO_IDENTITY = "<ModulithCoreIdentity-development:eu-west-1:PublishOutputRefLinkPersonToIdentityFunctionE56AC5F07B6CA347>"
_CREATE_PERSON = "<ModulithCorePerson-development:eu-west-1:PublishOutputRefCreatePersonFunctionF50B44AEE36399A1>"


def _synth(config: EnvironmentConfig, code_path: Path) -> Template:
    app = create_app()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    identity_data = IdentityDataStack(app, f"ModulithCoreIdentityData-{config.env_slug}", environment_config=config, env=env)
    identity = IdentityStack(
        app,
        f"ModulithCoreIdentity-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=code_path,
        identities_table=identity_data.identities_table,
    )
    person_data = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    person = PersonStack(
        app,
        f"ModulithCorePerson-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=code_path,
        persons_table=person_data.persons_table,
    )
    stack = CloudWatchStack(
        app,
        f"ModulithCoreCloudWatch-{config.env_slug}",
        environment_config=config,
        env=env,
        functions=(*identity.functions, *person.functions),
    )
    return Template.from_stack(stack)


def _to_text(part: str | Mapping[str, Any]) -> str:
    if isinstance(part, str):
        return part
    if part == {"Ref": "AWS::Region"}:
        return "<region>"
    output = part["Fn::GetStackOutput"]
    return f"<{output['StackName']}:{output['Region']}:{output['OutputName']}>"


def _read_dashboard_body(template: Template) -> dict[str, Any]:
    dashboards = template.find_resources("AWS::CloudWatch::Dashboard")
    assert _DASHBOARD in dashboards, f"no dashboard {_DASHBOARD}"
    parts = dashboards[_DASHBOARD]["Properties"]["DashboardBody"]["Fn::Join"][1]
    body: dict[str, Any] = json.loads("".join(_to_text(part) for part in parts))
    return body


def _build_graph(title: str, x: int, y: int, metrics: list[list[Any]]) -> dict[str, Any]:
    return {
        "type": "metric",
        "width": 6,
        "height": 6,
        "x": x,
        "y": y,
        "properties": {"view": "timeSeries", "title": title, "region": "<region>", "metrics": metrics, "yAxis": {}},
    }


def _build_row(function_name: str, y: int) -> list[dict[str, Any]]:
    return [
        {"type": "text", "width": 24, "height": 1, "x": 0, "y": y, "properties": {"markdown": f"### {function_name}"}},
        _build_graph("Errors", 0, y + 1, [["AWS/Lambda", "Errors", "FunctionName", function_name, {"period": 60, "stat": "Sum"}]]),
        _build_graph(
            "Duration",
            6,
            y + 1,
            [
                ["AWS/Lambda", "Duration", "FunctionName", function_name, {"label": "Average", "period": 60}],
                ["AWS/Lambda", "Duration", "FunctionName", function_name, {"label": "p99", "period": 60, "stat": "p99"}],
            ],
        ),
        _build_graph("Invocations", 12, y + 1, [["AWS/Lambda", "Invocations", "FunctionName", function_name, {"period": 60, "stat": "Sum"}]]),
        _build_graph(
            "Concurrent executions",
            18,
            y + 1,
            [["AWS/Lambda", "ConcurrentExecutions", "FunctionName", function_name, {"period": 60, "stat": "Maximum"}]],
        ),
    ]


@pytest.fixture
def dev(tmp_path: Path) -> Template:
    return _synth(create_config(), tmp_path)


@pytest.fixture
def prod(tmp_path: Path) -> Template:
    return _synth(create_config(env="PRODUCTION"), tmp_path)


def test_owns_only_the_dashboard(dev: Template) -> None:
    dev.resource_count_is("AWS::CloudWatch::Dashboard", 1)


def test_dashboard_is_named_after_its_environment(dev: Template) -> None:
    dev.has_resource_properties("AWS::CloudWatch::Dashboard", {"DashboardName": "modulith-core-development"})


def test_production_dashboard_has_its_own_name(prod: Template) -> None:
    prod.has_resource_properties("AWS::CloudWatch::Dashboard", {"DashboardName": "modulith-core-production"})


def test_dashboard_adapts_the_period_to_the_time_range(dev: Template) -> None:
    assert _read_dashboard_body(dev)["periodOverride"] == "auto"


def test_dashboard_draws_errors_duration_invocations_and_concurrency_of_every_function(dev: Template) -> None:
    widgets = _read_dashboard_body(dev)["widgets"]

    assert widgets == [
        *_build_row(_CREATE_IDENTITY, 0),
        *_build_row(_GET_IDENTITY, 7),
        *_build_row(_LINK_PERSON_TO_IDENTITY, 14),
        *_build_row(_CREATE_PERSON, 21),
    ]


def test_dashboard_is_tagged(dev: Template) -> None:
    dev.has_resource_properties(
        "AWS::CloudWatch::Dashboard",
        {
            "Tags": [
                {"Key": "Environment", "Value": "DEVELOPMENT"},
                {"Key": "ManagedBy", "Value": "cdk"},
                {"Key": "Module", "Value": "observability"},
                {"Key": "Project", "Value": "cdk-modulith-core"},
            ]
        },
    )


def test_logical_ids_never_change(dev: Template) -> None:
    assert set(dev.to_json()["Resources"]) == {_DASHBOARD}
