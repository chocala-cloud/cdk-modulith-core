from collections.abc import Iterator

import pytest

from modulith_core.identity.lambdas import create_identity_function, get_identity_function
from modulith_core.person.lambdas import http_function
from tests.support.aws import TEST_REGION
from tests.support.containers import DynamoDbLocal, WireMock
from tests.support.factory.identity import TEST_USER_POOL_ID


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


def _clear_wiring() -> None:
    create_identity_function._build_port.cache_clear()
    get_identity_function._build_port.cache_clear()
    http_function._build_port.cache_clear()
