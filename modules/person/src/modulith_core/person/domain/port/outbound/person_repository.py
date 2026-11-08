from typing import Protocol

from modulith_core.person.domain.model.person import IdentityId, Person


class PersonRepository(Protocol):
    def create(self, person: Person) -> Person:
        """Returns the person with what only the repository gives it: its id, derived from its identity, and its
        timestamps. Raises PersonAlreadyExistsError, writing nothing, when the identity already has a person."""
        ...

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        """Raises PersonIdCollisionError when the identity's person id belongs to another identity's person."""
        ...
