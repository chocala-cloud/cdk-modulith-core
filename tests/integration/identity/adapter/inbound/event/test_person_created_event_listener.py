import pytest

from modulith_core.identity.domain.model.identity import IdentityId, PersonId
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue
from modulith_core.identity.lambdas import link_person_to_identity_function
from tests.support.fixtures import load_event, load_response
from tests.support.identity.stubs import LinkPersonToIdentityPortStub
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-identity-link-person-to-identity-development")
_ANA = LinkPersonToIdentityInputValue(identity_id=IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V"), person_id=PersonId("01JC5Z8Y6QA1B2C3D4E5F6G7H8"))
_LEO = LinkPersonToIdentityInputValue(identity_id=IdentityId("01JC5Z8Y6QB2C3D4E5F6G7H8J9"), person_id=PersonId("01JC5Z8Y6QC3D4E5F6G7H8J9KA"))


def _wire(monkeypatch: pytest.MonkeyPatch, port: LinkPersonToIdentityPortStub) -> LinkPersonToIdentityPortStub:
    monkeypatch.setattr(link_person_to_identity_function, "_build_port", lambda: port)
    return port


def test_link_person_to_identity_links_every_person_created(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, LinkPersonToIdentityPortStub())

    response = link_person_to_identity_function.handler(load_event("integration", "sqs_person_created"), _CONTEXT)

    assert port.received == [_ANA, _LEO]
    assert response == load_response("integration", "link_person_to_identity_all_linked")


def test_link_person_to_identity_reports_only_the_failing_message(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, LinkPersonToIdentityPortStub(failing_identity_ids=frozenset({_LEO.identity_id})))

    response = link_person_to_identity_function.handler(load_event("integration", "sqs_person_created"), _CONTEXT)

    assert port.received == [_ANA, _LEO]
    assert response == load_response("integration", "link_person_to_identity_second_failed")


def test_link_person_to_identity_reports_a_message_whose_body_is_not_text(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, LinkPersonToIdentityPortStub())

    response = link_person_to_identity_function.handler(load_event("integration", "sqs_person_created_body_not_text"), _CONTEXT)

    assert port.received == [_LEO]
    assert response == load_response("integration", "link_person_to_identity_first_failed")


def test_link_person_to_identity_reports_a_message_that_is_not_a_person_created_event(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, LinkPersonToIdentityPortStub())

    response = link_person_to_identity_function.handler(load_event("integration", "sqs_person_created_body_not_an_event"), _CONTEXT)

    assert port.received == [_LEO]
    assert response == load_response("integration", "link_person_to_identity_first_failed")
