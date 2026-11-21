from collections.abc import Iterator

import pytest

from modulith_core.person.lambdas import http_function
from tests.support.aws import TEST_REGION
from tests.support.containers import DynamoDbLocal


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch, dynamodb: DynamoDbLocal) -> None:
    # An SSO profile would win over the fake keys: the emulators only accept these
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setenv("AWS_DEFAULT_REGION", TEST_REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", dynamodb.endpoint)
    monkeypatch.setenv("PERSONS_TABLE_NAME", "persons")


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    # Each handler caches its port for the life of the process; each test wires from its own environment
    _clear_wiring()
    yield
    _clear_wiring()


def _clear_wiring() -> None:
    http_function._get_persons_table.cache_clear()
    http_function._build_create_person_port.cache_clear()
    http_function._build_get_person_port.cache_clear()
