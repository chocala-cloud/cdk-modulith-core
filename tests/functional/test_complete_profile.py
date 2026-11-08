import json
from typing import TYPE_CHECKING

import pytest

from modulith_core.identity.lambdas import get_identity_function, link_person_to_identity_function
from modulith_core.person.lambdas import create_person_function
from tests.support.containers import TableStream
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.pipes import SynthesizedPipe, render_pipe_detail

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.functional, pytest.mark.usefixtures("environment"), pytest.mark.dynamodb_items("identities", "ana.json")]

_CREATE_PERSON_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")
_LINK_CONTEXT = create_lambda_context("modulith-core-identity-link-person-to-identity-development")
_GET_CONTEXT = create_lambda_context("modulith-core-identity-get-identity-development")


@pytest.mark.wiremock_stubs("cognito/admin_get_user_ana.json")
def test_complete_profile_links_the_person_to_the_identity(persons_stream: TableStream, person_events_pipe: SynthesizedPipe) -> None:
    created = create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)
    assert_matches(to_json_response(created), load_response("functional", "create_person_201"))

    records = persons_stream.read_records()
    assert [record["eventName"] for record in records] == ["INSERT"]
    person_created = load_event("functional", "sqs_person_created_ana")
    delivered = json.loads(person_created["Records"][0]["body"])
    published = (person_events_pipe.source, person_events_pipe.detail_type, render_pipe_detail(person_events_pipe, records[0]))
    assert published == (delivered["source"], delivered["detail-type"], delivered["detail"])

    linked = link_person_to_identity_function.handler(person_created, _LINK_CONTEXT)
    assert linked == load_response("functional", "link_person_to_identity_all_linked")

    identity = get_identity_function.handler(load_event("functional", "http_api_v2_get_identity"), _GET_CONTEXT)

    assert_matches(to_json_response(identity), load_response("functional", "get_identity_with_person"))


def test_complete_profile_twice_keeps_one_person(persons_table: Table, persons_stream: TableStream) -> None:
    create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)

    response = create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CREATE_PERSON_CONTEXT)

    assert_matches(to_json_response(response), load_response("functional", "create_person_409"))
    assert len(persons_table.scan()["Items"]) == 1
    assert [record["eventName"] for record in persons_stream.read_records()] == ["INSERT"]
