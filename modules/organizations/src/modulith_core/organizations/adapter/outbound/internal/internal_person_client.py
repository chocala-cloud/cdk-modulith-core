from dataclasses import dataclass

from modulith_core.organizations.domain.model.person import IdentityId, Person, PersonId
from modulith_core.organizations.domain.port.outbound.person_client import PersonClient
from modulith_core.person.adapter.inbound.internal.person_internal_client import PersonInternalClient


@dataclass(frozen=True, slots=True)
class InternalPersonClient(PersonClient):
    person_internal_client: PersonInternalClient

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        response = self.person_internal_client.find_by_identity_id(identity_id)
        if response is None:
            return None
        return Person(id=PersonId(response.person_id), first_name=response.first_name, last_name=response.last_name, email=response.email)
