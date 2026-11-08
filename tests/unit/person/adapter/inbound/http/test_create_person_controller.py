import json
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import pytest

from modulith_core.person.adapter.inbound.http.create_person_controller import handle
from modulith_core.person.domain.model.person import Address, AddressType, Gender, IdentityId, Salutation
from tests.support.events import load_event
from tests.support.factory.person import TEST_MINIMAL_PERSON, TEST_PERSON, create_person_input_value
from tests.support.person.stubs import CreatePersonPortStub

pytestmark = pytest.mark.unit

_ABSENT = object()
_TRAVEL_DOC = {"type": "PASSPORT", "number": "PAA123456", "country": "ES", "expirationDate": "2030-12-31"}
_PHONE = {"prefix": "+34", "number": "612345678", "type": "MOBILE"}
_ADDRESS = {"type": "HOME", "street": "Calle Mayor 1", "apartment": "3B", "city": "Madrid", "state": "Madrid", "postalCode": "28013", "country": "ES"}


def _event_with_body(body: str | None) -> dict[str, Any]:
    event = load_event("unit", "http_api_v2_create_person")
    event["body"] = body
    return event


def _event(**body_changes: Any) -> dict[str, Any]:
    # The fixture's body tells every field of the person: a test changes, or drops with _ABSENT, only what it is about
    body = {**json.loads(load_event("unit", "http_api_v2_create_person")["body"]), **body_changes}
    return _event_with_body(json.dumps({key: value for key, value in body.items() if value is not _ABSENT}))


def _without(part: Mapping[str, str], key: str) -> dict[str, str]:
    return {name: value for name, value in part.items() if name != key}


def test_handle_passes_the_identity_from_the_context_and_the_whole_body_to_the_port() -> None:
    port = CreatePersonPortStub()

    handle(_event(), port)

    assert port.received == [create_person_input_value(TEST_PERSON)]
    assert [received.identity_id for received in port.received] == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


def test_handle_needs_only_the_first_name_the_nationality_and_the_email() -> None:
    port = CreatePersonPortStub()

    response = handle(_event_with_body(json.dumps({"firstName": "Ana", "nationality": "ES", "email": "ana@avila-labs.dev"})), port)

    assert response["statusCode"] == 201
    assert port.received == [create_person_input_value(TEST_MINIMAL_PERSON)]


def test_handle_takes_null_as_not_told() -> None:
    port = CreatePersonPortStub()
    nulls = ["middleName", "lastName", "salutation", "birthDate", "gender", "locale", "externalId", "travelDocs", "phones", "addresses"]

    handle(_event(**dict.fromkeys(nulls)), port)

    assert port.received == [create_person_input_value(TEST_MINIMAL_PERSON)]


@pytest.mark.parametrize(("value", "salutation"), [("MR", Salutation.MR), ("MRS", Salutation.MRS), ("MS", Salutation.MS), ("MX", Salutation.MX)])
def test_handle_takes_each_salutation(value: str, salutation: Salutation) -> None:
    port = CreatePersonPortStub()

    handle(_event(salutation=value), port)

    assert [received.salutation for received in port.received] == [salutation]


@pytest.mark.parametrize(("value", "gender"), [("FEMALE", Gender.FEMALE), ("MALE", Gender.MALE), ("NON_BINARY", Gender.NON_BINARY)])
def test_handle_takes_each_gender(value: str, gender: Gender) -> None:
    port = CreatePersonPortStub()

    handle(_event(gender=value), port)

    assert [received.gender for received in port.received] == [gender]


def test_handle_takes_an_address_without_apartment_state_or_postal_code() -> None:
    port = CreatePersonPortStub()

    handle(_event(addresses=[{"type": "WORK", "street": "Gran Vía 28", "city": "Madrid", "country": "ES"}]), port)

    assert [received.addresses for received in port.received] == [
        (Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES"),)
    ]


def test_handle_strips_the_text_fields() -> None:
    port = CreatePersonPortStub()

    handle(_event(firstName="  Ana  ", lastName=" Ávila "), port)

    assert port.received == [create_person_input_value(TEST_PERSON)]


def test_handle_ignores_a_currency_since_a_person_has_none() -> None:
    port = CreatePersonPortStub()

    response = handle(_event(currency="USD"), port)

    assert response["statusCode"] == 201
    assert port.received == [create_person_input_value(TEST_PERSON)]


def test_handle_answers_201_with_the_whole_person() -> None:
    response = handle(_event(), CreatePersonPortStub())

    assert response["statusCode"] == 201
    assert response["headers"] == {"Content-Type": "application/json"}
    assert json.loads(response["body"]) == {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "firstName": "Ana",
        "middleName": "María",
        "lastName": "Ávila",
        "salutation": "MS",
        "birthDate": "1990-01-15",
        "gender": "FEMALE",
        "locale": "es-ES",
        "nationality": "ES",
        "externalId": "EXT12345",
        "email": "ana@avila-labs.dev",
        "travelDocs": [_TRAVEL_DOC],
        "phones": [_PHONE],
        "addresses": [_ADDRESS],
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_handle_answers_null_and_empty_lists_for_what_the_person_did_not_tell() -> None:
    response = handle(_event(), CreatePersonPortStub(person=TEST_MINIMAL_PERSON))

    assert json.loads(response["body"]) == {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "firstName": "Ana",
        "middleName": None,
        "lastName": None,
        "salutation": None,
        "birthDate": None,
        "gender": None,
        "locale": None,
        "nationality": "ES",
        "externalId": None,
        "email": "ana@avila-labs.dev",
        "travelDocs": [],
        "phones": [],
        "addresses": [],
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_handle_answers_an_address_without_its_missing_parts_as_null() -> None:
    address = Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES")

    response = handle(_event(), CreatePersonPortStub(person=replace(TEST_MINIMAL_PERSON, addresses=(address,))))

    assert json.loads(response["body"])["addresses"] == [
        {"type": "WORK", "street": "Gran Vía 28", "apartment": None, "city": "Madrid", "state": None, "postalCode": None, "country": "ES"}
    ]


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


@pytest.mark.parametrize("body", ['{"firstName": "Ana"', "[]", None], ids=["broken-json", "not-an-object", "no-body"])
def test_handle_rejects_a_broken_body(body: str | None) -> None:
    port = CreatePersonPortStub()

    response = handle(_event_with_body(body), port)

    assert response["statusCode"] == 400
    assert json.loads(response["body"]) == {"message": "invalid request body"}
    assert port.received == []


@pytest.mark.parametrize(
    "body_changes",
    [
        pytest.param({"firstName": _ABSENT}, id="no-first-name"),
        pytest.param({"firstName": "   "}, id="blank-first-name"),
        pytest.param({"firstName": "A" * 101}, id="long-first-name"),
        pytest.param({"middleName": ""}, id="empty-middle-name"),
        pytest.param({"nationality": _ABSENT}, id="no-nationality"),
        pytest.param({"nationality": "es"}, id="lowercase-nationality"),
        pytest.param({"nationality": "ESP"}, id="alpha-3-nationality"),
        pytest.param({"email": _ABSENT}, id="no-email"),
        pytest.param({"email": "not-an-email"}, id="invalid-email"),
        pytest.param({"salutation": "SIR"}, id="unknown-salutation"),
        pytest.param({"gender": "OTHER"}, id="unknown-gender"),
        pytest.param({"gender": "female"}, id="lowercase-gender"),
        pytest.param({"birthDate": "2999-01-01"}, id="future-birth-date"),
        pytest.param({"birthDate": "15/01/1990"}, id="malformed-birth-date"),
        pytest.param({"locale": "spanish"}, id="malformed-locale"),
        pytest.param({"travelDocs": [_without(_TRAVEL_DOC, "type")]}, id="travel-doc-without-type"),
        pytest.param({"travelDocs": [_without(_TRAVEL_DOC, "number")]}, id="travel-doc-without-number"),
        pytest.param({"travelDocs": [_without(_TRAVEL_DOC, "country")]}, id="travel-doc-without-country"),
        pytest.param({"travelDocs": [_without(_TRAVEL_DOC, "expirationDate")]}, id="travel-doc-without-expiration-date"),
        pytest.param({"travelDocs": [{**_TRAVEL_DOC, "type": "VISA"}]}, id="unknown-travel-doc-type"),
        pytest.param({"phones": [{**_PHONE, "prefix": "34"}]}, id="phone-prefix-without-plus"),
        pytest.param({"phones": [{**_PHONE, "number": "612-345-678"}]}, id="phone-number-not-digits"),
        pytest.param({"phones": [_without(_PHONE, "type")]}, id="phone-without-type"),
        pytest.param({"phones": [_PHONE] * 11}, id="eleven-phones"),
        pytest.param({"addresses": [_without(_ADDRESS, "street")]}, id="address-without-street"),
        pytest.param({"addresses": [_without(_ADDRESS, "city")]}, id="address-without-city"),
        pytest.param({"addresses": [_without(_ADDRESS, "country")]}, id="address-without-country"),
    ],
)
def test_handle_rejects_an_invalid_body(body_changes: dict[str, Any]) -> None:
    port = CreatePersonPortStub()

    response = handle(_event(**body_changes), port)

    assert response["statusCode"] == 400
    assert json.loads(response["body"]) == {"message": "invalid request body"}
    assert port.received == []
