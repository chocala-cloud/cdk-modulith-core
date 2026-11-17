from pathlib import Path

import pytest
from aws_cdk import Stack

from app import build_app

pytestmark = pytest.mark.infra


def test_app_creates_every_stack_for_every_environment(tmp_path: Path) -> None:
    for module in ("identity", "person"):
        (tmp_path / module / "package").mkdir(parents=True)

    app = build_app(dist=tmp_path)
    stacks = [child for child in app.node.children if isinstance(child, Stack)]

    assert sorted((stack.stack_name, stack.account, stack.region, stack.termination_protection) for stack in stacks) == [
        ("GithubAccessModulithCore-development", "068889454979", "eu-west-1", False),
        ("GithubAccessModulithCore-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreCloudWatch-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreCloudWatch-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreIdentity-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreIdentity-production", "792289066708", "eu-west-1", True),
        ("ModulithCoreIdentityData-development", "068889454979", "eu-west-1", False),
        ("ModulithCoreIdentityData-production", "792289066708", "eu-west-1", True),
        ("ModulithCorePerson-development", "068889454979", "eu-west-1", False),
        ("ModulithCorePerson-production", "792289066708", "eu-west-1", True),
        ("ModulithCorePersonData-development", "068889454979", "eu-west-1", False),
        ("ModulithCorePersonData-production", "792289066708", "eu-west-1", True),
    ]

    app.synth()
