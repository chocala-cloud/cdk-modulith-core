import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from aws_cdk import Environment
from aws_cdk.assertions import Template

from infra.stacks.person_data_stack import PersonDataStack
from infra.stacks.person_stack import PersonStack
from modulith_core.identity.lambdas import create_identity_function, get_identity_function, link_person_to_identity_function
from modulith_core.person.lambdas import create_person_function
from tests.support.aws import TEST_REGION
from tests.support.cdk_app import create_app
from tests.support.containers import DynamoDbLocal, TableStream, WireMock
from tests.support.factory.config import TEST_ACCOUNT, create_config
from tests.support.factory.identity import TEST_USER_POOL_ID
from tests.support.pipes import SynthesizedPipe


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch, dynamodb: DynamoDbLocal, wiremock: WireMock) -> None:
    # An SSO profile would win over the fake keys: the emulators only accept these
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setenv("AWS_DEFAULT_REGION", TEST_REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", dynamodb.endpoint)
    monkeypatch.setenv("COGNITO_ENDPOINT_URL", wiremock.endpoint)
    monkeypatch.setenv("IDENTITIES_TABLE_NAME", "identities")
    monkeypatch.setenv("PERSONS_TABLE_NAME", "persons")
    monkeypatch.setenv("USER_POOL_ID", TEST_USER_POOL_ID)


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    # Each handler caches its port for the life of the process; each test wires from its own environment
    _clear_wiring()
    yield
    _clear_wiring()


@pytest.fixture
def persons_stream(dynamodb: DynamoDbLocal) -> TableStream:
    return dynamodb.open_stream("persons")


@pytest.fixture
def person_events_pipe(tmp_path: Path) -> SynthesizedPipe:
    app = create_app()
    config = create_config()
    env = Environment(account=TEST_ACCOUNT, region=config.region)
    data = PersonDataStack(app, f"ModulithCorePersonData-{config.env_slug}", environment_config=config, env=env)
    stack = PersonStack(
        app,
        f"ModulithCorePerson-{config.env_slug}",
        environment_config=config,
        env=env,
        code_path=tmp_path,
        persons_table=data.persons_table,
    )
    pipes = Template.from_stack(stack).find_resources("AWS::Pipes::Pipe")
    assert len(pipes) == 1, "expected exactly one pipe in the person stack"
    properties = next(iter(pipes.values()))["Properties"]
    target = properties["TargetParameters"]
    return SynthesizedPipe(
        filter_patterns=tuple(json.loads(entry["Pattern"]) for entry in properties["SourceParameters"]["FilterCriteria"]["Filters"]),
        input_template=target["InputTemplate"],
        source=target["EventBridgeEventBusParameters"]["Source"],
        detail_type=target["EventBridgeEventBusParameters"]["DetailType"],
    )


def _clear_wiring() -> None:
    create_identity_function._build_port.cache_clear()
    get_identity_function._build_port.cache_clear()
    link_person_to_identity_function._build_port.cache_clear()
    create_person_function._build_port.cache_clear()
