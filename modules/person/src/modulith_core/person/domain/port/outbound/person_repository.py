from typing import Protocol

from modulith_core.person.domain.model.person import IdentityId, Person, PersonStatus


class PersonRepository(Protocol):
    def create(self, *, identity_id: IdentityId, name: str, email: str, status: PersonStatus) -> Person:
        """Returns the new person with its id, derived from the identity, and its timestamps. Raises
        PersonAlreadyExistsError, writing nothing, when the identity already has a person."""
        ...

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        """Raises PersonIdCollisionError when the identity's person id belongs to another identity's person."""
        ...
