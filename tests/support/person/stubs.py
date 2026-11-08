from dataclasses import dataclass, field, replace

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import IdentityId, Person
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository
from tests.support.factory.person import TEST_NOW, TEST_PERSON, TEST_PERSON_ID


@dataclass
class PersonRepositoryStub(PersonRepository):
    stored: list[Person] = field(default_factory=list)
    created: list[Person] = field(default_factory=list)

    def create(self, person: Person) -> Person:
        self.created.append(person)
        saved = replace(person, person_id=TEST_PERSON_ID, created_at=TEST_NOW, updated_at=TEST_NOW)
        self.stored.append(saved)
        return saved

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        return next((person for person in self.stored if person.identity_id == identity_id), None)


@dataclass
class CreatePersonPortStub(CreatePersonPort):
    person: Person | None = TEST_PERSON
    received: list[CreatePersonInputValue] = field(default_factory=list)

    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        self.received.append(create_person_input_value)
        if self.person is None:
            raise PersonAlreadyExistsError(f"identity {create_person_input_value.identity_id!r} already has a person")
        return self.person
