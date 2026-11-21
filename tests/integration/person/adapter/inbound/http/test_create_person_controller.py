import json
from dataclasses import replace
from typing import Any

import pytest

from modulith_core.person.domain.model.errors import PersonIdCollisionError
from modulith_core.person.domain.model.person import Address, AddressType, Gender, IdentityId, Salutation
from modulith_core.person.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.factory.person import TEST_MINIMAL_PERSON, TEST_PERSON, create_person_input_value
from tests.support.fixtures import load_event, load_json, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.person.stubs import CreatePersonPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")
_VALID_BODIES: dict[str, Any] = load_json("integration", "events", "create_person_valid_bodies.json")
_INVALID_BODIES: dict[str, Any] = load_json("integration", "events", "create_person_invalid_bodies.json")
_BARE_ADDRESS = Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES")


def _wire(monkeypatch: pytest.MonkeyPatch, port: CreatePersonPortStub) -> CreatePersonPortStub:
    monkeypatch.setattr(http_function, "_build_create_person_port", lambda: port)
    return port


def _handle(event_name: str) -> dict[str, Any]:
    return http_function.handler(load_event("integration", event_name), _CONTEXT)


def _handle_body(body: object) -> dict[str, Any]:
    event = load_event("integration", "http_api_v2_create_person")
    event["body"] = json.dumps(body)
    return http_function.handler(event, _CONTEXT)


def test_create_person_passes_the_identity_from_the_context_and_the_whole_body_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle("http_api_v2_create_person")

    assert port.received == [create_person_input_value(TEST_PERSON)]
    assert [received.identity_id for received in port.received] == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


def test_create_person_needs_only_the_first_name_the_nationality_and_the_email(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    response = _handle("http_api_v2_create_person_minimal")

    assert response["statusCode"] == 201
    assert port.received == [create_person_input_value(TEST_MINIMAL_PERSON)]


def test_create_person_takes_null_as_not_told(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle("http_api_v2_create_person_with_nulls")

    assert port.received == [create_person_input_value(TEST_MINIMAL_PERSON)]


@pytest.mark.parametrize(
    ("case", "salutation"),
    [("salutation-mr", Salutation.MR), ("salutation-mrs", Salutation.MRS), ("salutation-ms", Salutation.MS), ("salutation-mx", Salutation.MX)],
)
def test_create_person_takes_each_salutation(monkeypatch: pytest.MonkeyPatch, case: str, salutation: Salutation) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle_body(_VALID_BODIES[case])

    assert [received.salutation for received in port.received] == [salutation]


@pytest.mark.parametrize(
    ("case", "gender"), [("gender-female", Gender.FEMALE), ("gender-male", Gender.MALE), ("gender-non-binary", Gender.NON_BINARY)]
)
def test_create_person_takes_each_gender(monkeypatch: pytest.MonkeyPatch, case: str, gender: Gender) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle_body(_VALID_BODIES[case])

    assert [received.gender for received in port.received] == [gender]


def test_create_person_takes_an_address_without_apartment_state_or_postal_code(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle("http_api_v2_create_person_with_bare_address")

    assert [received.addresses for received in port.received] == [(_BARE_ADDRESS,)]


def test_create_person_strips_the_text_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    _handle("http_api_v2_create_person_with_padded_names")

    assert port.received == [create_person_input_value(TEST_PERSON)]


def test_create_person_ignores_a_currency_since_a_person_has_none(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    response = _handle("http_api_v2_create_person_with_currency")

    assert response["statusCode"] == 201
    assert port.received == [create_person_input_value(TEST_PERSON)]


def test_create_person_answers_201_with_the_whole_person(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreatePersonPortStub())

    response = _handle("http_api_v2_create_person")

    assert to_json_response(response) == load_response("integration", "create_person_201")


def test_create_person_answers_null_and_empty_lists_for_what_the_person_did_not_tell(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreatePersonPortStub(person=TEST_MINIMAL_PERSON))

    response = _handle("http_api_v2_create_person")

    assert to_json_response(response) == load_response("integration", "create_person_201_minimal")


def test_create_person_answers_an_address_without_its_missing_parts_as_null(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreatePersonPortStub(person=replace(TEST_MINIMAL_PERSON, addresses=(_BARE_ADDRESS,))))

    response = _handle("http_api_v2_create_person")

    assert to_json_response(response) == load_response("integration", "create_person_201_bare_address")


def test_create_person_fails_the_invocation_on_a_person_id_collision(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreatePersonPortStub(failure=PersonIdCollisionError("person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' belongs to another identity")))

    with pytest.raises(PersonIdCollisionError, match=r"^person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' belongs to another identity$"):
        _handle("http_api_v2_create_person")


@pytest.mark.parametrize(
    "event_name",
    ["http_api_v2_create_person_person_id_null", "http_api_v2_create_person_person_id_empty", "http_api_v2_create_person_person_id_present"],
    ids=["null", "empty", "present"],
)
def test_create_person_creates_whatever_person_id_the_context_carries(monkeypatch: pytest.MonkeyPatch, event_name: str) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    response = _handle(event_name)

    assert response["statusCode"] == 201
    assert [received.identity_id for received in port.received] == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


@pytest.mark.parametrize(
    "event_name",
    ["http_api_v2_create_person_broken_json", "http_api_v2_create_person_not_an_object", "http_api_v2_create_person_without_body"],
    ids=["broken-json", "not-an-object", "no-body"],
)
def test_create_person_rejects_a_broken_body(monkeypatch: pytest.MonkeyPatch, event_name: str) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    response = _handle(event_name)

    assert to_json_response(response) == load_response("integration", "create_person_400")
    assert port.received == []


@pytest.mark.parametrize("body", list(_INVALID_BODIES.values()), ids=list(_INVALID_BODIES))
def test_create_person_rejects_an_invalid_body(monkeypatch: pytest.MonkeyPatch, body: object) -> None:
    port = _wire(monkeypatch, CreatePersonPortStub())

    response = _handle_body(body)

    assert to_json_response(response) == load_response("integration", "create_person_400")
    assert port.received == []
