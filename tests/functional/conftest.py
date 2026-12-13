from collections.abc import Iterator

import pytest

from modulith_core.catalog.lambdas import http_function as catalog_http_function
from modulith_core.organizations.lambdas import http_function as organizations_http_function
from modulith_core.person.lambdas import http_function as person_http_function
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
    monkeypatch.setenv("ORGANIZATIONS_TABLE_NAME", "organizations")
    monkeypatch.setenv("ORGANIZATION_SLUGS_TABLE_NAME", "organization-slugs")
    monkeypatch.setenv("MEMBERS_TABLE_NAME", "members")
    monkeypatch.setenv("SUBSCRIBER_COUNTERS_TABLE_NAME", "subscriber-counters")


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    # Each handler caches its port for the life of the process; each test wires from its own environment
    _clear_wiring()
    yield
    _clear_wiring()


def _clear_wiring() -> None:
    person_http_function._get_persons_table.cache_clear()
    person_http_function._build_create_person_port.cache_clear()
    person_http_function._build_get_person_port.cache_clear()
    organizations_http_function._get_organization_repository.cache_clear()
    organizations_http_function._build_create_organization_port.cache_clear()
    organizations_http_function._build_check_organization_slug_port.cache_clear()
    organizations_http_function._build_list_person_organizations_port.cache_clear()
    catalog_http_function._build_list_categories_port.cache_clear()
    catalog_http_function._build_list_values_port.cache_clear()
    catalog_http_function._build_list_plans_port.cache_clear()
