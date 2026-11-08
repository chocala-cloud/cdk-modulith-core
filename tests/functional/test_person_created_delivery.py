from typing import TYPE_CHECKING

import pytest

from modulith_core.identity.lambdas import get_identity_function, link_person_to_identity_function
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment"), pytest.mark.dynamodb_items("identities", "ana.json")]

_LINK_CONTEXT = create_lambda_context("modulith-core-identity-link-person-to-identity-development")
_GET_CONTEXT = create_lambda_context("modulith-core-identity-get-identity-development")


@pytest.mark.wiremock_stubs("cognito/admin_get_user_ana.json")
def test_person_created_delivered_twice_keeps_the_identity_linked() -> None:
    first = link_person_to_identity_function.handler(load_event("functional", "sqs_person_created_ana"), _LINK_CONTEXT)
    second = link_person_to_identity_function.handler(load_event("functional", "sqs_person_created_ana"), _LINK_CONTEXT)
    assert first == second == load_response("functional", "link_person_to_identity_all_linked")

    identity = get_identity_function.handler(load_event("functional", "http_api_v2_get_identity"), _GET_CONTEXT)

    assert_matches(to_json_response(identity), load_response("functional", "get_identity_with_person"))


def test_person_created_of_an_unknown_identity_goes_back_to_the_queue(identities_table: Table) -> None:
    response = link_person_to_identity_function.handler(load_event("functional", "sqs_person_created_ana_and_unknown"), _LINK_CONTEXT)

    assert response == load_response("functional", "link_person_to_identity_second_failed")
    assert len(identities_table.scan()["Items"]) == 1
