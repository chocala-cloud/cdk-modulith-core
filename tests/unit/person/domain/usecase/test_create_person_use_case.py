import pytest

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import Person
from modulith_core.person.domain.usecase.create_person_use_case import CreatePersonUseCase
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON, TEST_PERSON, create_person_input_value, unsaved
from tests.support.person.stubs import PersonRepositoryStub

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("person", [TEST_PERSON, TEST_MINIMAL_PERSON], ids=["everything-told", "only-the-required"])
def test_create_person_hands_the_repository_an_active_person_with_what_the_person_told(person: Person) -> None:
    repository = PersonRepositoryStub()

    created = CreatePersonUseCase(person_repository=repository).handle(create_person_input_value(person))

    assert repository.created == [unsaved(person)]
    assert created == person


def test_create_person_of_an_identity_with_a_person_returns_the_stored_person() -> None:
    repository = PersonRepositoryStub(stored=[TEST_MINIMAL_PERSON])

    returned = CreatePersonUseCase(person_repository=repository).handle(create_person_input_value(TEST_PERSON))

    assert returned == TEST_MINIMAL_PERSON
    assert repository.stored == [TEST_MINIMAL_PERSON]


def test_create_person_raises_already_exists_when_the_stored_person_cannot_be_read() -> None:
    repository = PersonRepositoryStub(taken_identity_ids=frozenset({TEST_IDENTITY_ID}))

    with pytest.raises(PersonAlreadyExistsError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' already has a person$"):
        CreatePersonUseCase(person_repository=repository).handle(create_person_input_value(TEST_PERSON))
