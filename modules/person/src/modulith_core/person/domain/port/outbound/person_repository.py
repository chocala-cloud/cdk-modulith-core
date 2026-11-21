from typing import Protocol

from modulith_core.person.domain.model.person import IdentityId, Person


class PersonRepository(Protocol):
    def create(self, person: Person) -> Person:
        """Returns the person with what only the repository gives it: its id, derived from its identity, and its
        timestamps. When the identity already has a person, returns that one as stored, writing nothing. Raises
        PersonIdCollisionError when the derived id holds another identity's person."""
        ...

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        """Returns the identity's person as stored, read strongly consistent at the id derived from the identity,
        or None when it has none. Raises PersonIdCollisionError when the derived id holds another identity's person."""
        ...
