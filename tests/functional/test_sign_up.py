from typing import TYPE_CHECKING

import pytest

from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError
from modulith_core.identity.lambdas import create_identity_function, get_identity_function
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment")]

_CREATE_CONTEXT = create_lambda_context("modulith-core-identity-create-identity-development")
_GET_CONTEXT = create_lambda_context("modulith-core-identity-get-identity-development")


@pytest.mark.wiremock_stubs("cognito/admin_get_user_ana.json")
def test_sign_up_gives_the_user_an_identity_without_person() -> None:
    created = create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CREATE_CONTEXT)
    assert_matches(created, load_response("functional", "create_identity"))

    get_event = load_event("functional", "http_api_v2_get_identity")
    get_event["requestContext"]["authorizer"]["lambda"]["identityId"] = created["identityId"]
    response = to_json_response(get_identity_function.handler(get_event, _GET_CONTEXT))

    assert_matches(response, load_response("functional", "get_identity_without_person"))
    assert response["body"]["identityId"] == created["identityId"]


def test_sign_up_twice_keeps_one_identity(identities_table: Table) -> None:
    create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CREATE_CONTEXT)

    with pytest.raises(IdentityAlreadyExistsError, match=r"^user 'sub-ana' already has an identity$"):
        create_identity_function.handler(load_event("functional", "invoke_create_identity"), _CREATE_CONTEXT)

    assert len(identities_table.scan()["Items"]) == 1


def test_identity_of_a_user_not_signed_up_is_not_found() -> None:
    response = get_identity_function.handler(load_event("functional", "http_api_v2_get_identity"), _GET_CONTEXT)

    assert_matches(to_json_response(response), load_response("functional", "get_identity_404"))
