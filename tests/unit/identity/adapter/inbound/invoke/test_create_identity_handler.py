import pytest
from pydantic import ValidationError

from modulith_core.identity.adapter.inbound.invoke.create_identity_handler import handle
from modulith_core.identity.domain.model.identity import UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue
from tests.support.events import load_event
from tests.support.identity.stubs import CreateIdentityPortStub

pytestmark = pytest.mark.unit


def test_handle_passes_the_user_id_and_username_to_the_port() -> None:
    port = CreateIdentityPortStub()

    handle(load_event("unit", "invoke_create_identity"), port)

    assert port.received == [CreateIdentityInputValue(user_id=UserId("sub-ana"), username="ana")]


def test_handle_answers_with_the_whole_identity() -> None:
    response = handle(load_event("unit", "invoke_create_identity"), CreateIdentityPortStub())

    assert response == {
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "userId": "sub-ana",
        "username": "ana",
        "status": "active",
        "personId": None,
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_handle_rejects_a_payload_without_username() -> None:
    port = CreateIdentityPortStub()

    with pytest.raises(ValidationError, match="username"):
        handle({"userId": "sub-ana"}, port)

    assert port.received == []
