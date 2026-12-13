import pytest

from modulith_core.organizations.adapter.outbound.internal.internal_person_client import InternalPersonClient
from modulith_core.organizations.domain.model.person import Person
from modulith_core.person.adapter.inbound.internal.person_internal_client import PersonInternalClient
from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue
from tests.support.factory import person
from tests.support.factory.organizations import TEST_IDENTITY_ID, TEST_PERSON
from tests.support.person.stubs import GetPersonPortStub

pytestmark = pytest.mark.integration


def _build_client(port: GetPersonPortStub) -> InternalPersonClient:
    return InternalPersonClient(person_internal_client=PersonInternalClient(get_person_port=port))


def test_internal_person_client_asks_the_person_module_for_the_person_of_the_identity() -> None:
    port = GetPersonPortStub()

    _build_client(port).find_by_identity_id(TEST_IDENTITY_ID)

    assert port.received == [GetPersonInputValue(identity_id=person.TEST_IDENTITY_ID)]


def test_internal_person_client_returns_the_person_as_organizations_knows_it() -> None:
    found = _build_client(GetPersonPortStub()).find_by_identity_id(TEST_IDENTITY_ID)

    assert found == TEST_PERSON


def test_internal_person_client_returns_a_person_without_a_last_name_when_they_have_none() -> None:
    found = _build_client(GetPersonPortStub(person=person.TEST_MINIMAL_PERSON)).find_by_identity_id(TEST_IDENTITY_ID)

    assert found == Person(id=TEST_PERSON.id, first_name="Ana", last_name=None, email="ana@avila-labs.dev")


def test_internal_person_client_returns_none_when_the_identity_has_no_person() -> None:
    port = GetPersonPortStub(failure=PersonNotFoundError("identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person"))

    found = _build_client(port).find_by_identity_id(TEST_IDENTITY_ID)

    assert found is None
