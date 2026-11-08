import pytest

from modulith_core.identity.domain.model.errors import UserNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue
from modulith_core.identity.lambdas import get_identity_function
from tests.support.expected import to_json_response
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_PERSON_ID
from tests.support.fixtures import load_event, load_response
from tests.support.identity.stubs import GetIdentityPortStub
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-identity-get-identity-development")
_OUTPUT = GetIdentityOutputValue(identity_id=TEST_IDENTITY_ID, person_id=TEST_PERSON_ID, email="ana@avila-labs.dev")


def _wire(monkeypatch: pytest.MonkeyPatch, port: GetIdentityPortStub) -> GetIdentityPortStub:
    monkeypatch.setattr(get_identity_function, "_build_port", lambda: port)
    return port


def test_get_identity_reads_the_identity_from_the_authorizer_context(monkeypatch: pytest.MonkeyPatch) -> None:
    port = _wire(monkeypatch, GetIdentityPortStub(output=_OUTPUT))

    get_identity_function.handler(load_event("integration", "http_api_v2_get_identity"), _CONTEXT)

    assert port.received == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


def test_get_identity_answers_200_with_the_identity_and_its_email(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetIdentityPortStub(output=_OUTPUT))

    response = get_identity_function.handler(load_event("integration", "http_api_v2_get_identity"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "get_identity_200")


def test_get_identity_answers_404_when_the_identity_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetIdentityPortStub(output=None))

    response = get_identity_function.handler(load_event("integration", "http_api_v2_get_identity"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "get_identity_404_identity_not_found")


def test_get_identity_answers_404_when_the_cognito_user_is_gone(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, GetIdentityPortStub(failure=UserNotFoundError("user 'ana' not found in eu-west-1_Test")))

    response = get_identity_function.handler(load_event("integration", "http_api_v2_get_identity"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "get_identity_404_user_not_found")
