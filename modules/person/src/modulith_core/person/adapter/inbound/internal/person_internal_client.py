from dataclasses import dataclass

from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.model.person import IdentityId, Person
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue, GetPersonPort


@dataclass(frozen=True, slots=True)
class PersonResponse:
    person_id: str
    first_name: str
    last_name: str | None
    email: str


@dataclass(frozen=True, slots=True)
class PersonInternalClient:
    get_person_port: GetPersonPort

    def find_by_identity_id(self, identity_id: str) -> PersonResponse | None:
        try:
            person = self.get_person_port.handle(GetPersonInputValue(identity_id=IdentityId(identity_id)))
        except PersonNotFoundError:
            return None
        return _to_response(person)


def _to_response(person: Person) -> PersonResponse:
    return PersonResponse(person_id=str(person.person_id), first_name=person.first_name, last_name=person.last_name, email=person.email)
