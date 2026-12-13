import pytest

from modulith_core.organizations.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.organizations.stubs import CheckOrganizationSlugPortStub, CreateOrganizationPortStub, ListPersonOrganizationsPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")


def test_http_function_answers_404_to_a_route_it_does_not_serve(monkeypatch: pytest.MonkeyPatch) -> None:
    create_organization_port = CreateOrganizationPortStub()
    check_organization_slug_port = CheckOrganizationSlugPortStub()
    list_person_organizations_port = ListPersonOrganizationsPortStub()
    monkeypatch.setattr(http_function, "_build_create_organization_port", lambda: create_organization_port)
    monkeypatch.setattr(http_function, "_build_check_organization_slug_port", lambda: check_organization_slug_port)
    monkeypatch.setattr(http_function, "_build_list_person_organizations_port", lambda: list_person_organizations_port)

    response = http_function.handler(load_event("integration", "http_api_v2_unknown_organizations_route"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "organizations_route_404")
    assert create_organization_port.received == []
    assert check_organization_slug_port.received == []
    assert list_person_organizations_port.received == []
