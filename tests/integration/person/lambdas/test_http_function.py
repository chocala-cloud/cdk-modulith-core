import pytest

from modulith_core.person.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.person.stubs import CreatePersonPortStub, GetPersonPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")


def test_http_function_answers_404_to_a_route_it_does_not_serve(monkeypatch: pytest.MonkeyPatch) -> None:
    create_person_port = CreatePersonPortStub()
    get_person_port = GetPersonPortStub()
    monkeypatch.setattr(http_function, "_build_create_person_port", lambda: create_person_port)
    monkeypatch.setattr(http_function, "_build_get_person_port", lambda: get_person_port)

    response = http_function.handler(load_event("integration", "http_api_v2_unknown_person_route"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "person_route_404")
    assert create_person_port.received == []
    assert get_person_port.received == []
