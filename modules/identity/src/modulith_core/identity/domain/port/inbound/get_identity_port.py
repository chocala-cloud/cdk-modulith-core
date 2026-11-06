from dataclasses import dataclass
from typing import Protocol

from modulith_core.identity.domain.model.identity import IdentityId, PersonId


@dataclass(frozen=True, slots=True)
class GetIdentityOutputValue:
    identity_id: IdentityId
    person_id: PersonId | None
    email: str


class GetIdentityPort(Protocol):
    def handle(self, identity_id: IdentityId) -> GetIdentityOutputValue:
        """Raises IdentityNotFoundError when no identity has this id."""
        ...
