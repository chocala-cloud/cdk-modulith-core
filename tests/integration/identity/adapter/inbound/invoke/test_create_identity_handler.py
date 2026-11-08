import pytest
from pydantic import ValidationError

from modulith_core.identity.domain.model.identity import UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue
from modulith_core.identity.lambdas import create_identity_function
from tests.support.fixtures import load_event, load_response
from tests.support.identity.stubs import CreateIdentityPortStub
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-identity-create-identity-development")


def _wire(monkeypatch: pytest.MonkeyPatch, port: CreateIdentityPortStub) -> CreateIdentityPortStub:
    monkeypatch.setattr(create_identity_function, "_build_port", lambda: port)
    return port


def test_create_identity_passes_the_user_id_and_username_to_the_port(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreateIdentityPortStub())

    create_identity_function.handler(load_event("integration", "invoke_create_identity"), _CONTEXT)

    assert port.received == [CreateIdentityInputValue(user_id=UserId("sub-ana"), username="ana")]


def test_create_identity_answers_with_the_whole_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, CreateIdentityPortStub())

    response = create_identity_function.handler(load_event("integration", "invoke_create_identity"), _CONTEXT)

    assert response == load_response("integration", "create_identity")


def test_create_identity_rejects_a_payload_without_username(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, CreateIdentityPortStub())

    with pytest.raises(ValidationError, match="username"):
        create_identity_function.handler(load_event("integration", "invoke_create_identity_without_username"), _CONTEXT)

    assert port.received == []
