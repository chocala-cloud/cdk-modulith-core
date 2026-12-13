import pytest

from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import ListPersonOrganizationsInputValue
from modulith_core.organizations.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.factory.organizations import TEST_PERSON_ID
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.organizations.stubs import ListPersonOrganizationsPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")


def _wire(monkeypatch: pytest.MonkeyPatch, port: ListPersonOrganizationsPortStub) -> ListPersonOrganizationsPortStub:
    monkeypatch.setattr(http_function, "_build_list_person_organizations_port", lambda: port)
    return port


def test_list_person_organizations_passes_the_person_from_the_context_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, ListPersonOrganizationsPortStub())

    http_function.handler(load_event("integration", "http_api_v2_list_person_organizations"), _CONTEXT)

    assert port.received == [ListPersonOrganizationsInputValue(person_id=TEST_PERSON_ID)]


def test_list_person_organizations_answers_200_with_a_bare_array_of_organizations(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, ListPersonOrganizationsPortStub())

    response = http_function.handler(load_event("integration", "http_api_v2_list_person_organizations"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "list_person_organizations_200")


@pytest.mark.parametrize(
    "event_name",
    [
        "http_api_v2_list_person_organizations_person_id_missing",
        "http_api_v2_list_person_organizations_person_id_null",
        "http_api_v2_list_person_organizations_person_id_empty",
    ],
    ids=["missing", "null", "empty"],
)
def test_list_person_organizations_without_a_person_answers_an_empty_array_without_asking(monkeypatch: pytest.MonkeyPatch, event_name: str) -> None:
    port = _wire(monkeypatch, ListPersonOrganizationsPortStub())

    response = http_function.handler(load_event("integration", event_name), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "list_person_organizations_200_empty")
    assert port.received == []
