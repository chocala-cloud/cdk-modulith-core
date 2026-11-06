import pytest
from pytest_httpserver import HTTPServer

from modulith_core.identity.adapter.outbound.cognito.cognito_user_directory import CognitoUserDirectory
from modulith_core.identity.domain.model.errors import UserNotFoundError
from tests.support.aws import create_cognito_client

pytestmark = pytest.mark.integration

_ADMIN_GET_USER = {"X-Amz-Target": "AWSCognitoIdentityProviderService.AdminGetUser"}


def _directory(httpserver: HTTPServer) -> CognitoUserDirectory:
    return CognitoUserDirectory(client=create_cognito_client(httpserver.url_for("/")), user_pool_id="eu-west-1_Test")


def test_get_email_asks_cognito_for_the_user_and_reads_its_email(httpserver: HTTPServer) -> None:
    httpserver.expect_request(
        "/", method="POST", headers=_ADMIN_GET_USER, json={"UserPoolId": "eu-west-1_Test", "Username": "ana"}
    ).respond_with_json(
        {
            "Username": "ana",
            "UserAttributes": [{"Name": "sub", "Value": "sub-ana"}, {"Name": "email", "Value": "ana@avila-labs.dev"}],
            "Enabled": True,
            "UserStatus": "CONFIRMED",
        }
    )

    email = _directory(httpserver).get_email("ana")

    assert email == "ana@avila-labs.dev"
    httpserver.check_assertions()


def test_get_email_of_an_unknown_user_fails(httpserver: HTTPServer) -> None:
    httpserver.expect_request("/", method="POST", headers=_ADMIN_GET_USER).respond_with_json(
        {"__type": "UserNotFoundException", "message": "User does not exist."}, status=400
    )

    with pytest.raises(UserNotFoundError, match=r"^user 'ana' not found in eu-west-1_Test$"):
        _directory(httpserver).get_email("ana")


def test_get_email_of_a_user_without_email_fails(httpserver: HTTPServer) -> None:
    httpserver.expect_request("/", method="POST", headers=_ADMIN_GET_USER).respond_with_json(
        {"Username": "ana", "UserAttributes": [{"Name": "sub", "Value": "sub-ana"}], "Enabled": True, "UserStatus": "CONFIRMED"}
    )

    with pytest.raises(UserNotFoundError, match=r"^user 'ana' has no email$"):
        _directory(httpserver).get_email("ana")
