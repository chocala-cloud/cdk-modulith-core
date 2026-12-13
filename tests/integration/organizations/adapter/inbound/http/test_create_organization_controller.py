import json
from typing import Any

import pytest

from modulith_core.organizations.domain.model.errors import (
    InvalidSlugError,
    OrganizationLimitReachedError,
    PersonNotFoundError,
    SlugReservedError,
    SlugTakenError,
)
from modulith_core.organizations.domain.model.organization import (
    Company,
    CompanySize,
    CompanyTeam,
    EsportsTeam,
    FriendsFamily,
    GroupKind,
    Other,
    SchoolClass,
    SportsTeam,
    Students,
    Volunteers,
)
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import SubscriberId
from modulith_core.organizations.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.factory.organizations import TEST_ORGANIZATION, TEST_PERSON_ID, TEST_SLUG, create_organization_input_value
from tests.support.fixtures import load_event, load_json, load_response
from tests.support.lambda_context import create_lambda_context
from tests.support.organizations.stubs import CreateOrganizationPortStub

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-organizations-http-development")
_VALID_BODIES: dict[str, Any] = load_json("integration", "events", "create_organization_valid_bodies.json")
_INVALID_BODIES: dict[str, Any] = load_json("integration", "events", "create_organization_invalid_bodies.json")
_KINDS: dict[str, GroupKind] = {
    "COMPANY-told": Company(company="Ávila Labs", size=CompanySize.FROM_11_TO_50),
    "COMPANY_TEAM-told": CompanyTeam(company="Ávila Labs"),
    "SPORTS_TEAM-told": SportsTeam(sport="Pádel"),
    "ESPORTS_TEAM-told": EsportsTeam(game="Rocket League"),
    "STUDENTS-told": Students(school="IES La Cantera"),
    "CLASS-told": SchoolClass(course="2º de Bachillerato"),
    "VOLUNTEERS-told": Volunteers(cause="Banco de alimentos"),
    "FRIENDS_FAMILY-told": FriendsFamily(),
    "OTHER-told": Other(description="Leemos un libro al mes"),
    "COMPANY-empty-details": Company(),
    "OTHER-no-details": Other(),
    "SPORTS_TEAM-null-detail": SportsTeam(),
}
_FAILURES: dict[str, tuple[Exception, str]] = {
    "slug-invalid": (InvalidSlugError("Los Pinos"), "create_organization_400_slug_invalid"),
    "slug-reserved": (SlugReservedError(Slug("admin")), "create_organization_400_slug_reserved"),
    "person-not-found": (PersonNotFoundError("identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person"), "create_organization_403_person_not_found"),
    "limit-reached": (OrganizationLimitReachedError(SubscriberId(TEST_PERSON_ID)), "create_organization_403_limit_reached"),
    "slug-taken": (
        SlugTakenError(TEST_SLUG, (Slug("los-pinos-padel-2"), Slug("los-pinos-padel-3"), Slug("los-pinos-padel-4"))),
        "create_organization_409",
    ),
}


def _wire(monkeypatch: pytest.MonkeyPatch, port: CreateOrganizationPortStub) -> CreateOrganizationPortStub:
    monkeypatch.setattr(http_function, "_build_create_organization_port", lambda: port)
    return port


def _handle(event_name: str) -> dict[str, Any]:
    return http_function.handler(load_event("integration", event_name), _CONTEXT)


def _handle_body(body: object) -> dict[str, Any]:
    event = load_event("integration", "http_api_v2_create_organization")
    event["body"] = json.dumps(body)
    return http_function.handler(event, _CONTEXT)


def test_create_organization_passes_the_identity_the_body_and_the_request_id_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreateOrganizationPortStub())

    _handle("http_api_v2_create_organization")

    assert port.received == [create_organization_input_value(TEST_ORGANIZATION)]


@pytest.mark.parametrize("case", list(_KINDS))
def test_create_organization_takes_each_kind_with_its_details(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    port = _wire(monkeypatch, CreateOrganizationPortStub())

    _handle_body(_VALID_BODIES[case])

    assert [received.kind for received in port.received] == [_KINDS[case]]


def test_create_organization_strips_the_text_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreateOrganizationPortStub())

    _handle("http_api_v2_create_organization_with_padded_text")

    assert port.received == [create_organization_input_value(TEST_ORGANIZATION)]


def test_create_organization_answers_201_with_the_organization(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreateOrganizationPortStub())

    response = _handle("http_api_v2_create_organization")

    assert to_json_response(response) == load_response("integration", "create_organization_201")


@pytest.mark.parametrize("case", list(_FAILURES))
def test_create_organization_answers_each_refusal_with_its_code(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    failure, expected = _FAILURES[case]
    _wire(monkeypatch, CreateOrganizationPortStub(failure=failure))

    response = _handle("http_api_v2_create_organization")

    assert to_json_response(response) == load_response("integration", expected)


@pytest.mark.parametrize(
    "event_name",
    [
        "http_api_v2_create_organization_broken_json",
        "http_api_v2_create_organization_not_an_object",
        "http_api_v2_create_organization_without_body",
    ],
    ids=["broken-json", "not-an-object", "no-body"],
)
def test_create_organization_rejects_a_broken_body(monkeypatch: pytest.MonkeyPatch, event_name: str) -> None:
    port = _wire(monkeypatch, CreateOrganizationPortStub())

    response = _handle(event_name)

    assert to_json_response(response) == load_response("integration", "create_organization_400")
    assert port.received == []


@pytest.mark.parametrize("body", list(_INVALID_BODIES.values()), ids=list(_INVALID_BODIES))
def test_create_organization_rejects_an_invalid_body(monkeypatch: pytest.MonkeyPatch, body: object) -> None:
    port = _wire(monkeypatch, CreateOrganizationPortStub())

    response = _handle_body(body)

    assert to_json_response(response) == load_response("integration", "create_organization_400")
    assert port.received == []
