from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.organizations.lambdas import http_function as organizations_http_function
from modulith_core.person.lambdas import http_function as person_http_function
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from tests.support.containers import DynamoDbLocal

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment")]

_PERSON_CONTEXT = create_lambda_context("modulith-core-person-http-development")
_ORGANIZATIONS_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")


def _complete_profile() -> None:
    person_http_function.handler(load_event("functional", "http_api_v2_create_person"), _PERSON_CONTEXT)


def _handle(event_name: str) -> dict[str, Any]:
    return to_json_response(organizations_http_function.handler(load_event("functional", event_name), _ORGANIZATIONS_CONTEXT))


def test_create_organization_takes_the_free_slug_and_lists_the_organization_for_its_creator() -> None:
    _complete_profile()
    before = _handle("http_api_v2_check_organization_slug")

    created = _handle("http_api_v2_create_organization")
    after = _handle("http_api_v2_check_organization_slug")
    listed = _handle("http_api_v2_list_person_organizations")

    assert before == load_response("functional", "check_organization_slug_200_available")
    assert_matches(created, load_response("functional", "create_organization_201"))
    assert after == load_response("functional", "check_organization_slug_200_taken")
    assert_matches(listed, load_response("functional", "list_person_organizations_200"))
    assert listed["body"] == [created["body"]]


def test_create_organization_twice_returns_the_same_organization(dynamodb: DynamoDbLocal) -> None:
    _complete_profile()
    first = _handle("http_api_v2_create_organization")

    second = _handle("http_api_v2_create_organization")

    assert_matches(second, load_response("functional", "create_organization_201"))
    assert second == first
    assert len(dynamodb.table("organizations").scan()["Items"]) == 1


def test_create_organization_refuses_a_second_free_organization() -> None:
    _complete_profile()
    first = _handle("http_api_v2_create_organization")

    second = _handle("http_api_v2_create_organization_las_encinas")
    listed = _handle("http_api_v2_list_person_organizations")

    assert second == load_response("functional", "create_organization_403_limit_reached")
    assert listed["body"] == [first["body"]]


@pytest.mark.dynamodb_items("persons", "luis.json")
def test_create_organization_offers_free_slugs_when_another_person_holds_it() -> None:
    _complete_profile()
    _handle("http_api_v2_create_organization")

    refused = _handle("http_api_v2_create_organization_luis")

    assert refused == load_response("functional", "create_organization_409")


def test_create_organization_refuses_an_identity_without_a_person(dynamodb: DynamoDbLocal) -> None:
    refused = _handle("http_api_v2_create_organization")

    assert refused == load_response("functional", "create_organization_403_person_not_found")
    assert dynamodb.table("organization-slugs").scan()["Items"] == []
