import pytest

from modulith_core.person.adapter.inbound.internal.person_internal_client import PersonInternalClient, PersonResponse
from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON
from tests.support.person.stubs import GetPersonPortStub

pytestmark = pytest.mark.integration


def test_person_internal_client_asks_the_port_for_the_person_of_the_identity() -> None:
    port = GetPersonPortStub()

    PersonInternalClient(get_person_port=port).find_by_identity_id("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")

    assert port.received == [GetPersonInputValue(identity_id=TEST_IDENTITY_ID)]


def test_person_internal_client_answers_the_id_the_names_and_the_email_of_the_person() -> None:
    response = PersonInternalClient(get_person_port=GetPersonPortStub()).find_by_identity_id(TEST_IDENTITY_ID)

    assert response == PersonResponse(person_id="01JC5Z8Y6QXD2PHWEXH1FBKA6G", first_name="Ana", last_name="Ávila", email="ana@avila-labs.dev")


def test_person_internal_client_answers_no_last_name_when_the_person_has_none() -> None:
    response = PersonInternalClient(get_person_port=GetPersonPortStub(person=TEST_MINIMAL_PERSON)).find_by_identity_id(TEST_IDENTITY_ID)

    assert response == PersonResponse(person_id="01JC5Z8Y6QXD2PHWEXH1FBKA6G", first_name="Ana", last_name=None, email="ana@avila-labs.dev")


def test_person_internal_client_answers_none_when_the_identity_has_no_person() -> None:
    port = GetPersonPortStub(failure=PersonNotFoundError("identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person"))

    response = PersonInternalClient(get_person_port=port).find_by_identity_id(TEST_IDENTITY_ID)

    assert response is None
