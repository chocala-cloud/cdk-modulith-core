from typing import Any

import pytest

from modulith_core.organizations.domain.model.errors import InvalidSlugError
from modulith_core.organizations.domain.model.slug import Slug, SlugStatus
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import (
    CheckOrganizationSlugInputValue,
    CheckOrganizationSlugOutputValue,
)
from modulith_core.organizations.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.factory.organizations import TEST_SLUG
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.organizations.stubs import CheckOrganizationSlugPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")
_TAKEN = CheckOrganizationSlugOutputValue(
    slug=TEST_SLUG,
    status=SlugStatus.TAKEN,
    suggestions=(Slug("los-pinos-padel-2"), Slug("los-pinos-padel-3"), Slug("los-pinos-padel-4")),
)
_RESERVED = CheckOrganizationSlugOutputValue(slug=TEST_SLUG, status=SlugStatus.RESERVED)


def _wire(monkeypatch: pytest.MonkeyPatch, port: CheckOrganizationSlugPortStub) -> CheckOrganizationSlugPortStub:
    monkeypatch.setattr(http_function, "_build_check_organization_slug_port", lambda: port)
    return port


def _handle() -> dict[str, Any]:
    return http_function.handler(load_event("integration", "http_api_v2_check_organization_slug"), _CONTEXT)


def test_check_organization_slug_passes_the_slug_of_the_path_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CheckOrganizationSlugPortStub())

    _handle()

    assert port.received == [CheckOrganizationSlugInputValue(slug="los-pinos-padel")]


def test_check_organization_slug_answers_a_free_slug_without_suggestions(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CheckOrganizationSlugPortStub())

    response = _handle()

    assert to_json_response(response) == load_response("integration", "check_organization_slug_200_available")


def test_check_organization_slug_answers_a_taken_slug_with_its_suggestions(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CheckOrganizationSlugPortStub(checked=_TAKEN))

    response = _handle()

    assert to_json_response(response) == load_response("integration", "check_organization_slug_200_taken")


def test_check_organization_slug_answers_a_reserved_slug_without_suggestions(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CheckOrganizationSlugPortStub(checked=_RESERVED))

    response = _handle()

    assert to_json_response(response) == load_response("integration", "check_organization_slug_200_reserved")


def test_check_organization_slug_answers_400_to_a_slug_that_breaks_the_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CheckOrganizationSlugPortStub(failure=InvalidSlugError("Los Pinos")))

    response = _handle()

    assert to_json_response(response) == load_response("integration", "check_organization_slug_400")
