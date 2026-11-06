from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest

from modulith_core.identity.adapter.outbound.dynamodb.dynamodb_identity_repository import DynamoDbIdentityRepository
from modulith_core.identity.domain.model.identity import IdentityStatus
from modulith_core.identity.lambdas import link_person_to_identity_function
from tests.support.events import load_event
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_USER_ID
from tests.support.identity.tables import TEST_USER_POOL_ID
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-identity-link-person-to-identity-development")
_LEO_MESSAGE_ID = "22222222-2222-4222-8222-222222222222"


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    link_person_to_identity_function._build_port.cache_clear()
    yield
    link_person_to_identity_function._build_port.cache_clear()


@pytest.fixture
def ana(identities_table: Table) -> None:
    # Only ana is registered: the event's second message, for leo, has no identity
    DynamoDbIdentityRepository(table=identities_table, user_pool_id=TEST_USER_POOL_ID, new_identity_id=lambda: TEST_IDENTITY_ID).create(
        user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE
    )


def _person_of_ana(table: Table) -> object:
    return table.get_item(Key={"providerSubject": "cognito#eu-west-1_Test#sub-ana"})["Item"].get("personId")


@pytest.mark.usefixtures("identity_environment", "ana")
def test_link_person_to_identity_links_ana_and_reports_leo(identities_table: Table) -> None:
    response = link_person_to_identity_function.handler(load_event("functional", "sqs_person_created"), _CONTEXT)

    assert response == {"batchItemFailures": [{"itemIdentifier": _LEO_MESSAGE_ID}]}
    assert _person_of_ana(identities_table) == "01JC5Z8Y6QA1B2C3D4E5F6G7H8"


@pytest.mark.usefixtures("identity_environment", "ana")
def test_link_person_to_identity_accepts_a_duplicated_event(identities_table: Table) -> None:
    link_person_to_identity_function.handler(load_event("functional", "sqs_person_created"), _CONTEXT)

    response = link_person_to_identity_function.handler(load_event("functional", "sqs_person_created"), _CONTEXT)

    assert response == {"batchItemFailures": [{"itemIdentifier": _LEO_MESSAGE_ID}]}
    assert _person_of_ana(identities_table) == "01JC5Z8Y6QA1B2C3D4E5F6G7H8"
