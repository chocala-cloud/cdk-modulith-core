from pathlib import Path
from typing import cast

import pytest
from aws_cdk import Stack
from aws_cdk.assertions import Template

from app import build_app

pytestmark = pytest.mark.infra


def test_app_creates_every_stack_for_every_environment(tmp_path: Path) -> None:
    (tmp_path / "person" / "package").mkdir(parents=True)
    (tmp_path / "organizations" / "package").mkdir(parents=True)
    (tmp_path / "catalog" / "package").mkdir(parents=True)

    app = build_app(dist=tmp_path)
    stacks = [child for child in app.node.children if isinstance(child, Stack)]

    assert sorted((stack.stack_name, stack.account, stack.region, stack.termination_protection) for stack in stacks) == [
        ("GithubAccessModulithCore-development", "068889454979", "eu-west-1", False),
        ("GithubAccessModulithCore-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreCatalog-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreCatalog-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreCloudWatch-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreCloudWatch-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreOrganizations-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreOrganizations-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreOrganizationsData-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreOrganizationsData-production", "792289066708", "eu-west-1", True),
        ("ModulithCorePerson-development", "068889454979", "eu-west-1", False),
        ("ModulithCorePerson-production", "792289066708", "eu-west-1", True),
        ("ModulithCorePersonData-development", "068889454979", "eu-west-1", False),
        ("ModulithCorePersonData-production", "792289066708", "eu-west-1", True),
    ]

    app.synth()


def test_every_function_of_every_stack_is_traced(tmp_path: Path) -> None:
    (tmp_path / "person" / "package").mkdir(parents=True)
    (tmp_path / "organizations" / "package").mkdir(parents=True)
    (tmp_path / "catalog" / "package").mkdir(parents=True)
    app = build_app(dist=tmp_path)

    tracing_by_function: dict[str, object] = {}
    for stack in [child for child in app.node.children if isinstance(child, Stack)]:
        functions = Template.from_stack(stack).find_resources("AWS::Lambda::Function")
        tracing_by_function |= {
            f"{stack.stack_name}/{logical_id}": function["Properties"].get("TracingConfig") for logical_id, function in functions.items()
        }
    assert tracing_by_function, "no function in the app: the tracing check would be vacuous"

    assert [name for name, tracing in tracing_by_function.items() if tracing != {"Mode": "Active"}] == []


@pytest.mark.parametrize("slug", ["development", "production"])
def test_dashboard_draws_the_functions_of_every_module(tmp_path: Path, slug: str) -> None:
    (tmp_path / "person" / "package").mkdir(parents=True)
    (tmp_path / "organizations" / "package").mkdir(parents=True)
    (tmp_path / "catalog" / "package").mkdir(parents=True)
    app = build_app(dist=tmp_path)
    dashboard = app.node.find_child(f"ModulithCoreCloudWatch-{slug}")

    # The function names reach the dashboard as cross-stack references, resolved into dependencies on synth
    app.synth()

    assert sorted(stack.stack_name for stack in cast(Stack, dashboard).dependencies) == [
        f"ModulithCoreCatalog-{slug}",
        f"ModulithCoreOrganizations-{slug}",
        f"ModulithCorePerson-{slug}",
    ]
