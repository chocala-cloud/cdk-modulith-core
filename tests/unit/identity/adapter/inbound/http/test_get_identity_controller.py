import json

import pytest

from modulith_core.identity.adapter.inbound.http.get_identity_controller import handle
from modulith_core.identity.domain.model.errors import UserNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue
from tests.support.events import load_event
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_PERSON_ID
from tests.support.identity.stubs import GetIdentityPortStub

pytestmark = pytest.mark.unit

_OUTPUT = GetIdentityOutputValue(identity_id=TEST_IDENTITY_ID, person_id=TEST_PERSON_ID, email="ana@avila-labs.dev")


def test_handle_reads_the_identity_from_the_authorizer_context() -> None:
    port = GetIdentityPortStub(output=_OUTPUT)

    handle(load_event("unit", "http_api_v2_get_identity"), port)

    assert port.received == [IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")]


def test_handle_answers_200_with_the_identity_and_its_email() -> None:
    response = handle(load_event("unit", "http_api_v2_get_identity"), GetIdentityPortStub(output=_OUTPUT))

    assert response["statusCode"] == 200
    assert response["headers"] == {"Content-Type": "application/json"}
    assert json.loads(response["body"]) == {
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "personId": "01JC5Z8Y6QA1B2C3D4E5F6G7H8",
        "email": "ana@avila-labs.dev",
    }


def test_handle_answers_404_when_the_identity_is_unknown() -> None:
    response = handle(load_event("unit", "http_api_v2_get_identity"), GetIdentityPortStub(output=None))

    assert response["statusCode"] == 404
    assert json.loads(response["body"]) == {"message": "identity not found"}


def test_handle_answers_404_when_the_cognito_user_is_gone() -> None:
    port = GetIdentityPortStub(failure=UserNotFoundError("user 'ana' not found in eu-west-1_Test"))

    response = handle(load_event("unit", "http_api_v2_get_identity"), port)

    assert response["statusCode"] == 404
    assert json.loads(response["body"]) == {"message": "user not found"}
