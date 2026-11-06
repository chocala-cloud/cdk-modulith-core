import json
from typing import Any

import pytest

from modulith_core.person.adapter.inbound.http.create_person_controller import handle
from modulith_core.person.domain.model.person import IdentityId
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue
from tests.support.events import load_event
from tests.support.person.stubs import CreatePersonPortStub

pytestmark = pytest.mark.unit


def _event(**changes: Any) -> dict[str, Any]:
    event = load_event("unit", "http_api_v2_create_person")
    event.update(changes)
    return event


def test_handle_passes_the_identity_from_the_context_and_the_body_to_the_port() -> None:
    port = CreatePersonPortStub()

    handle(_event(), port)

    assert port.received == [
        CreatePersonInputValue(identity_id=IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V"), name="Ana Ávila", email="ana@avila-labs.dev")
    ]


def test_handle_answers_201_with_the_whole_person() -> None:
    response = handle(_event(), CreatePersonPortStub())

    assert response["statusCode"] == 201
    assert response["headers"] == {"Content-Type": "application/json"}
    assert json.loads(response["body"]) == {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "name": "Ana Ávila",
        "email": "ana@avila-labs.dev",
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_handle_answers_409_when_the_identity_already_has_a_person() -> None:
    response = handle(_event(), CreatePersonPortStub(person=None))

    assert response["statusCode"] == 409
    assert json.loads(response["body"]) == {"message": "person already exists"}


@pytest.mark.parametrize("person_id", [None, "", "01JC5Z8Y6QXD2PHWEXH1FBKA6G"], ids=["null", "empty", "present"])
def test_handle_creates_whatever_person_id_the_context_carries(person_id: str | None) -> None:
    event = _event()
    event["requestContext"]["authorizer"]["lambda"]["personId"] = person_id
    port = CreatePersonPortStub()

    response = handle(event, port)

    assert response["statusCode"] == 201
    assert [received.identity_id for received in port.received] == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


def test_handle_strips_the_name() -> None:
    port = CreatePersonPortStub()

    handle(_event(body=json.dumps({"name": "  Ana Ávila  ", "email": "ana@avila-labs.dev"})), port)

    assert [received.name for received in port.received] == ["Ana Ávila"]


@pytest.mark.parametrize(
    "body",
    [
        '{"name": "Ana"',
        json.dumps({"email": "ana@avila-labs.dev"}),
        json.dumps({"name": "   ", "email": "ana@avila-labs.dev"}),
        json.dumps({"name": "A" * 101, "email": "ana@avila-labs.dev"}),
        json.dumps({"name": "Ana", "email": "not-an-email"}),
        None,
    ],
    ids=["broken-json", "no-name", "blank-name", "long-name", "invalid-email", "no-body"],
)
def test_handle_rejects_an_invalid_body(body: str | None) -> None:
    event = _event(body=body)
    port = CreatePersonPortStub()

    response = handle(event, port)

    assert response["statusCode"] == 400
    assert json.loads(response["body"]) == {"message": "invalid request body"}
    assert port.received == []
