from dataclasses import dataclass, field, replace

from modulith_core.person.domain.model.person import Person
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository
from tests.support.factory.person import TEST_NOW, TEST_PERSON, TEST_PERSON_ID


@dataclass
class PersonRepositoryStub(PersonRepository):
    stored: list[Person] = field(default_factory=list)
    created: list[Person] = field(default_factory=list)

    def create(self, person: Person) -> Person:
        self.created.append(person)
        existing = next((stored for stored in self.stored if stored.identity_id == person.identity_id), None)
        if existing is not None:
            return existing
        saved = replace(person, person_id=TEST_PERSON_ID, created_at=TEST_NOW, updated_at=TEST_NOW)
        self.stored.append(saved)
        return saved


@dataclass
class CreatePersonPortStub(CreatePersonPort):
    person: Person = TEST_PERSON
    failure: Exception | None = None
    received: list[CreatePersonInputValue] = field(default_factory=list)

    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        self.received.append(create_person_input_value)
        if self.failure is not None:
            raise self.failure
        return self.person
