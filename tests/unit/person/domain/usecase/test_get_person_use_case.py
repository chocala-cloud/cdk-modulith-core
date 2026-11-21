from dataclasses import replace

import pytest

from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.model.person import IdentityId
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue
from modulith_core.person.domain.usecase.get_person_use_case import GetPersonUseCase
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON, TEST_PERSON
from tests.support.person.stubs import PersonRepositoryStub

pytestmark = pytest.mark.unit

_LEO = replace(TEST_MINIMAL_PERSON, identity_id=IdentityId("01JC5Z8Y6QB2C3D4E5F6G7H8J9"), first_name="Leo", email="leo@avila-labs.dev")


def test_get_person_returns_the_stored_person_of_the_identity() -> None:
    repository = PersonRepositoryStub(stored=[_LEO, TEST_PERSON])

    person = GetPersonUseCase(person_repository=repository).handle(GetPersonInputValue(identity_id=TEST_IDENTITY_ID))

    assert person == TEST_PERSON


def test_get_person_of_an_identity_without_a_person_raises_not_found() -> None:
    repository = PersonRepositoryStub(stored=[_LEO])

    with pytest.raises(PersonNotFoundError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person$"):
        GetPersonUseCase(person_repository=repository).handle(GetPersonInputValue(identity_id=TEST_IDENTITY_ID))


def test_get_person_writes_nothing() -> None:
    repository = PersonRepositoryStub(stored=[TEST_PERSON])

    GetPersonUseCase(person_repository=repository).handle(GetPersonInputValue(identity_id=TEST_IDENTITY_ID))

    assert repository.created == []
    assert repository.stored == [TEST_PERSON]
