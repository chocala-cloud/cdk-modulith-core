from dataclasses import dataclass

from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.model.person import Person
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue, GetPersonPort
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository


@dataclass(frozen=True, slots=True)
class GetPersonUseCase(GetPersonPort):
    person_repository: PersonRepository

    def handle(self, get_person_input_value: GetPersonInputValue) -> Person:
        identity_id = get_person_input_value.identity_id
        person = self.person_repository.find_by_identity_id(identity_id)
        if person is None:
            raise PersonNotFoundError(f"identity {identity_id!r} has no person")
        return person
