import pytest

from modulith_core.identity.adapter.outbound.cognito.cognito_user_client import CognitoUserClient
from modulith_core.identity.domain.model.errors import UserNotFoundError
from tests.support.aws import create_cognito_client
from tests.support.containers import WireMock
from tests.support.factory.identity import TEST_USER_POOL_ID

pytestmark = pytest.mark.integration


def _client(wiremock: WireMock) -> CognitoUserClient:
    return CognitoUserClient(client=create_cognito_client(wiremock.endpoint), user_pool_id=TEST_USER_POOL_ID)


@pytest.mark.wiremock_stubs("cognito/admin_get_user_ana.json")
def test_get_email_asks_cognito_for_the_user_and_reads_its_email(wiremock: WireMock) -> None:
    email = _client(wiremock).get_email("ana")

    assert email == "ana@avila-labs.dev"


@pytest.mark.wiremock_stubs("cognito/admin_get_user_not_found.json")
def test_get_email_of_an_unknown_user_fails(wiremock: WireMock) -> None:
    with pytest.raises(UserNotFoundError, match=r"^user 'ana' not found in eu-west-1_Test$"):
        _client(wiremock).get_email("ana")


@pytest.mark.wiremock_stubs("cognito/admin_get_user_without_email.json")
def test_get_email_of_a_user_without_email_fails(wiremock: WireMock) -> None:
    with pytest.raises(UserNotFoundError, match=r"^user 'ana' has no email$"):
        _client(wiremock).get_email("ana")
