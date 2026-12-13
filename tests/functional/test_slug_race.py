import threading
from concurrent.futures import ThreadPoolExecutor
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


def _create_organization(event_name: str, barrier: threading.Barrier) -> dict[str, Any]:
    event = load_event("functional", event_name)
    barrier.wait()
    return to_json_response(organizations_http_function.handler(event, _ORGANIZATIONS_CONTEXT))


@pytest.mark.dynamodb_items("persons", "luis.json")
def test_slug_race_two_people_asking_for_the_same_slug_at_once_leaves_it_to_one(dynamodb: DynamoDbLocal) -> None:
    person_http_function.handler(load_event("functional", "http_api_v2_create_person"), _PERSON_CONTEXT)
    # Wired before the threads start: boto3's default session is not thread-safe while it builds a client
    organizations_http_function._build_create_organization_port()
    barrier = threading.Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        ana = executor.submit(_create_organization, "http_api_v2_create_organization", barrier)
        luis = executor.submit(_create_organization, "http_api_v2_create_organization_luis", barrier)

    responses = sorted((ana.result(), luis.result()), key=lambda response: response["statusCode"])
    assert responses[0]["statusCode"] == 201
    assert responses[1] == load_response("functional", "create_organization_409")
    assert len(dynamodb.table("organizations").scan()["Items"]) == 1
    assert len(dynamodb.table("organization-slugs").scan()["Items"]) == 1
