from typing import Any

import pytest

from modulith_core.person.domain.model.errors import PersonIdCollisionError, PersonNotFoundError
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue
from modulith_core.person.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.factory.person import TEST_IDENTITY_ID
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.person.stubs import GetPersonPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")


def _wire(monkeypatch: pytest.MonkeyPatch, port: GetPersonPortStub) -> GetPersonPortStub:
    monkeypatch.setattr(http_function, "_build_get_person_port", lambda: port)
    return port


def _handle() -> dict[str, Any]:
    return http_function.handler(load_event("integration", "http_api_v2_get_person"), _CONTEXT)


def test_get_person_passes_the_identity_from_the_context_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, GetPersonPortStub())

    _handle()

    assert port.received == [GetPersonInputValue(identity_id=TEST_IDENTITY_ID)]


def test_get_person_answers_200_with_the_whole_person(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetPersonPortStub())

    response = _handle()

    assert to_json_response(response) == load_response("integration", "get_person_200")


def test_get_person_answers_404_with_its_code_when_the_identity_has_no_person(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetPersonPortStub(failure=PersonNotFoundError("identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person")))

    response = _handle()

    assert to_json_response(response) == load_response("integration", "get_person_404")


def test_get_person_fails_the_invocation_on_a_person_id_collision(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetPersonPortStub(failure=PersonIdCollisionError("person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' belongs to another identity")))

    with pytest.raises(PersonIdCollisionError, match=r"^person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' belongs to another identity$"):
        _handle()
