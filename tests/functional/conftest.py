from typing import TYPE_CHECKING

import pytest

from tests.support.aws import TEST_REGION
from tests.support.dynamodb import dynamodb_endpoint
from tests.support.identity.tables import TEST_USER_POOL_ID, create_identities_table
from tests.support.person.tables import create_persons_table

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

__all__ = ["dynamodb_endpoint"]


@pytest.fixture
def identities_table(dynamodb_endpoint: str) -> Table:
    return create_identities_table(dynamodb_endpoint)


@pytest.fixture
def persons_table(dynamodb_endpoint: str) -> Table:
    return create_persons_table(dynamodb_endpoint)


@pytest.fixture
def aws_environment(monkeypatch: pytest.MonkeyPatch, dynamodb_endpoint: str) -> None:
    # An SSO profile would win over the fake keys: the emulators only accept these
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setenv("AWS_DEFAULT_REGION", TEST_REGION)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    monkeypatch.setenv("DYNAMODB_ENDPOINT_URL", dynamodb_endpoint)


@pytest.fixture
def identity_environment(monkeypatch: pytest.MonkeyPatch, aws_environment: None, identities_table: Table) -> None:
    monkeypatch.setenv("IDENTITIES_TABLE_NAME", identities_table.name)
    monkeypatch.setenv("USER_POOL_ID", TEST_USER_POOL_ID)


@pytest.fixture
def person_environment(monkeypatch: pytest.MonkeyPatch, aws_environment: None, persons_table: Table) -> None:
    monkeypatch.setenv("PERSONS_TABLE_NAME", persons_table.name)
