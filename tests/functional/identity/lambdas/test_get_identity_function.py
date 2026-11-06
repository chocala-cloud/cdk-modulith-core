import json
from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest
from pytest_httpserver import HTTPServer

from modulith_core.identity.adapter.outbound.dynamodb.dynamodb_identity_repository import DynamoDbIdentityRepository
from modulith_core.identity.domain.model.identity import IdentityStatus
from modulith_core.identity.lambdas import get_identity_function
from tests.support.events import load_event
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_USER_ID
from tests.support.identity.tables import TEST_USER_POOL_ID
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-identity-get-identity-development")


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    get_identity_function._build_port.cache_clear()
    yield
    get_identity_function._build_port.cache_clear()


@pytest.fixture
def cognito(monkeypatch: pytest.MonkeyPatch, httpserver: HTTPServer) -> HTTPServer:
    monkeypatch.setenv("COGNITO_ENDPOINT_URL", httpserver.url_for("/"))
    return httpserver


@pytest.mark.usefixtures("identity_environment")
def test_get_identity_answers_with_the_cognito_email(identities_table: Table, cognito: HTTPServer) -> None:
    DynamoDbIdentityRepository(table=identities_table, user_pool_id=TEST_USER_POOL_ID, new_identity_id=lambda: TEST_IDENTITY_ID).create(
        user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE
    )
    cognito.expect_request(
        "/",
        method="POST",
        headers={"X-Amz-Target": "AWSCognitoIdentityProviderService.AdminGetUser"},
        json={"UserPoolId": TEST_USER_POOL_ID, "Username": "ana"},
    ).respond_with_json({"Username": "ana", "UserAttributes": [{"Name": "email", "Value": "ana@avila-labs.dev"}]})

    response = get_identity_function.handler(load_event("functional", "http_api_v2_get_identity"), _CONTEXT)

    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V", "personId": None, "email": "ana@avila-labs.dev"}


@pytest.mark.usefixtures("identity_environment", "cognito")
def test_get_identity_of_an_unknown_identity_answers_404() -> None:
    response = get_identity_function.handler(load_event("functional", "http_api_v2_get_identity"), _CONTEXT)

    assert response["statusCode"] == 404
