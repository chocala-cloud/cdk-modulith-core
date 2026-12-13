import threading
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.person.domain.model.errors import PersonIdCollisionError
from modulith_core.person.lambdas import http_function
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_json, load_response
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment")]

_CREATE_PERSON_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")


def _get_person() -> dict[str, Any]:
    return to_json_response(http_function.handler(load_event("functional", "http_api_v2_get_person"), _CREATE_PERSON_CONTEXT))


def _create_person(barrier: threading.Barrier) -> dict[str, Any]:
    barrier.wait()
    return http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)


def test_complete_profile_creates_the_person_at_once(persons_table: Table) -> None:
    response = to_json_response(http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT))

    assert_matches(response, load_response("functional", "create_person_201"))
    stored = persons_table.get_item(Key={"personId": response["body"]["personId"]})["Item"]
    assert stored["identityId"] == response["body"]["identityId"]


def test_complete_profile_turns_the_missing_person_into_the_created_one_at_once() -> None:
    before = _get_person()

    created = to_json_response(http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT))
    after = _get_person()

    assert before == load_response("functional", "get_person_404")
    assert_matches(after, load_response("functional", "get_person_200"))
    assert after["body"] == created["body"]


def test_complete_profile_twice_returns_the_same_person(persons_table: Table) -> None:
    first = http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)

    second = http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)

    assert_matches(to_json_response(second), load_response("functional", "create_person_201"))
    assert to_json_response(second) == to_json_response(first)
    assert len(persons_table.scan()["Items"]) == 1


@pytest.mark.dynamodb_items("persons", "ana_with_lowercase_status.json")
def test_complete_profile_stored_with_the_lowercase_status_reads_as_active() -> None:
    response = _get_person()

    assert_matches(response, load_response("functional", "get_person_200"))


# The fixture simulates an 80-bit hash collision: the derived key already holds another identity's person
@pytest.mark.dynamodb_items("persons", "ana_of_another_identity.json")
def test_complete_profile_never_returns_the_person_of_another_identity(persons_table: Table) -> None:
    with pytest.raises(PersonIdCollisionError, match=r"belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$"):
        http_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)

    assert persons_table.scan()["Items"] == load_json("functional", "dynamodb", "persons", "ana_of_another_identity.json")


def test_complete_profile_twice_at_the_same_time_creates_one_person(persons_table: Table) -> None:
    # Wired before the threads start: boto3's default session is not thread-safe while it builds a client
    http_function._build_create_person_port()
    barrier = threading.Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(_create_person, barrier)
        second = executor.submit(_create_person, barrier)

    responses = (to_json_response(first.result()), to_json_response(second.result()))
    assert_matches(responses[0], load_response("functional", "create_person_201"))
    assert responses[1] == responses[0]
    assert len(persons_table.scan()["Items"]) == 1
