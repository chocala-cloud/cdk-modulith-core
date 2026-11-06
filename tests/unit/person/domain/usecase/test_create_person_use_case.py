import pytest

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import PersonStatus
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue
from modulith_core.person.domain.usecase.create_person_use_case import CreatePersonUseCase
from tests.support.factory.person import TEST_EMAIL, TEST_IDENTITY_ID, TEST_NAME, create_person
from tests.support.person.stubs import PersonRepositoryStub

pytestmark = pytest.mark.unit

_INPUT = CreatePersonInputValue(identity_id=TEST_IDENTITY_ID, name=TEST_NAME, email=TEST_EMAIL)


def test_create_person_creates_an_active_person_for_the_identity() -> None:
    repository = PersonRepositoryStub()

    person = CreatePersonUseCase(person_repository=repository).handle(_INPUT)

    assert repository.created == [(TEST_IDENTITY_ID, "Ana Ávila", "ana@avila-labs.dev", PersonStatus.ACTIVE)]
    assert person == create_person()


def test_create_person_of_an_identity_with_a_person_fails() -> None:
    repository = PersonRepositoryStub(stored=[create_person()])

    with pytest.raises(PersonAlreadyExistsError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' already has a person$"):
        CreatePersonUseCase(person_repository=repository).handle(_INPUT)

    assert repository.created == []
