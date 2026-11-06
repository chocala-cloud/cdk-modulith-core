import pytest

from modulith_core.identity.adapter.inbound.event.person_created_event_listener import handle
from modulith_core.identity.domain.model.identity import IdentityId, PersonId
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue
from tests.support.events import load_event
from tests.support.identity.stubs import LinkPersonToIdentityPortStub

pytestmark = pytest.mark.unit

_ANA = LinkPersonToIdentityInputValue(identity_id=IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V"), person_id=PersonId("01JC5Z8Y6QA1B2C3D4E5F6G7H8"))
_LEO = LinkPersonToIdentityInputValue(identity_id=IdentityId("01JC5Z8Y6QB2C3D4E5F6G7H8J9"), person_id=PersonId("01JC5Z8Y6QC3D4E5F6G7H8J9KA"))


def test_handle_links_every_person_created() -> None:
    port = LinkPersonToIdentityPortStub()

    response = handle(load_event("unit", "sqs_person_created"), port)

    assert port.received == [_ANA, _LEO]
    assert response == {"batchItemFailures": []}


def test_handle_reports_only_the_failing_message() -> None:
    port = LinkPersonToIdentityPortStub(failing_identity_ids=frozenset({_LEO.identity_id}))

    response = handle(load_event("unit", "sqs_person_created"), port)

    assert port.received == [_ANA, _LEO]
    assert response == {"batchItemFailures": [{"itemIdentifier": "22222222-2222-4222-8222-222222222222"}]}


def test_handle_reports_a_message_whose_body_is_not_text() -> None:
    event = load_event("unit", "sqs_person_created")
    event["Records"][0]["body"] = {"detail": {"personId": "01JC5Z8Y6QA1B2C3D4E5F6G7H8"}}
    port = LinkPersonToIdentityPortStub()

    response = handle(event, port)

    assert port.received == [_LEO]
    assert response == {"batchItemFailures": [{"itemIdentifier": "11111111-1111-4111-8111-111111111111"}]}


def test_handle_reports_a_message_that_is_not_a_person_created_event() -> None:
    event = load_event("unit", "sqs_person_created")
    event["Records"][0]["body"] = '{"detail": "not an EventBridge event"}'
    port = LinkPersonToIdentityPortStub()

    response = handle(event, port)

    assert port.received == [_LEO]
    assert response == {"batchItemFailures": [{"itemIdentifier": "11111111-1111-4111-8111-111111111111"}]}
