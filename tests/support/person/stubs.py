from dataclasses import dataclass, field

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import IdentityId, Person, PersonStatus
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository
from tests.support.factory.person import create_person


@dataclass
class PersonRepositoryStub(PersonRepository):
    stored: list[Person] = field(default_factory=list)
    created: list[tuple[IdentityId, str, str, PersonStatus]] = field(default_factory=list)

    def create(self, *, identity_id: IdentityId, name: str, email: str, status: PersonStatus) -> Person:
        self.created.append((identity_id, name, email, status))
        person = create_person(identity_id=identity_id, name=name, email=email, status=status)
        self.stored.append(person)
        return person

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        return next((person for person in self.stored if person.identity_id == identity_id), None)


@dataclass
class CreatePersonPortStub(CreatePersonPort):
    person: Person | None = field(default_factory=create_person)
    received: list[CreatePersonInputValue] = field(default_factory=list)

    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        self.received.append(create_person_input_value)
        if self.person is None:
            raise PersonAlreadyExistsError(f"identity {create_person_input_value.identity_id!r} already has a person")
        return self.person
