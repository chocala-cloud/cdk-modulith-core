from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.organizations.lambdas import http_function as organizations_http_function
from modulith_core.person.lambdas import http_function as person_http_function
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from tests.support.containers import DynamoDbLocal

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment")]

_PERSON_CONTEXT = create_lambda_context("modulith-core-person-http-development")
_ORGANIZATIONS_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")


def _handle(event_name: str) -> dict[str, Any]:
    return to_json_response(organizations_http_function.handler(load_event("functional", event_name), _ORGANIZATIONS_CONTEXT))


@pytest.mark.parametrize("slug", ["categories", "slugs"])
def test_reserved_slug_answers_reserved_and_refuses_the_organization(dynamodb: DynamoDbLocal, slug: str) -> None:
    person_http_function.handler(load_event("functional", "http_api_v2_create_person"), _PERSON_CONTEXT)

    checked = _handle(f"http_api_v2_check_organization_slug_{slug}")
    refused = _handle(f"http_api_v2_create_organization_{slug}")

    assert checked == load_response("functional", f"check_organization_slug_200_reserved_{slug}")
    assert refused == load_response("functional", f"create_organization_400_slug_reserved_{slug}")
    assert dynamodb.table("organization-slugs").scan()["Items"] == []
