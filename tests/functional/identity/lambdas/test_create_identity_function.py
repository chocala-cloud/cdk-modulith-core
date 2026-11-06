from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest
from ulid import ULID

from modulith_core.identity.config.app_config import MissingConfigError
from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError
from modulith_core.identity.lambdas import create_identity_function
from tests.support.events import load_event
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-identity-create-identity-development")


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    # handler caches its port for the life of the process; each test wires from its own environment
    create_identity_function._build_port.cache_clear()
    yield
    create_identity_function._build_port.cache_clear()


@pytest.mark.usefixtures("identity_environment")
def test_create_identity_stores_the_identity(identities_table: Table) -> None:
    response = create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CONTEXT)

    stored = identities_table.get_item(Key={"providerSubject": "cognito#eu-west-1_Test#sub-ana"})["Item"]
    assert str(ULID.from_str(str(response["identityId"]))) == response["identityId"]
    assert (response["userId"], response["username"], response["status"], response["personId"]) == ("sub-ana", "ana", "active", None)
    assert stored["identityId"] == response["identityId"]


@pytest.mark.usefixtures("identity_environment")
def test_create_identity_twice_fails(identities_table: Table) -> None:
    create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CONTEXT)

    with pytest.raises(IdentityAlreadyExistsError, match=r"^user 'sub-ana' already has an identity$"):
        create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CONTEXT)

    assert len(identities_table.scan()["Items"]) == 1


@pytest.mark.usefixtures("identity_environment")
def test_create_identity_without_table_name_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("IDENTITIES_TABLE_NAME")

    with pytest.raises(MissingConfigError, match=r"^environment variable IDENTITIES_TABLE_NAME is not set$"):
        create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CONTEXT)
