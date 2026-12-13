from typing import Protocol

from modulith_core.organizations.domain.model.person import IdentityId, Person


class PersonClient(Protocol):
    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        """Returns the identity's person, or None when it has none yet."""
        ...
