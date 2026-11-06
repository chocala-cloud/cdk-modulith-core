from dataclasses import dataclass
from typing import Protocol

from modulith_core.identity.domain.model.identity import Identity, IdentityId, PersonId


@dataclass(frozen=True, slots=True)
class LinkPersonToIdentityInputValue:
    identity_id: IdentityId
    person_id: PersonId


class LinkPersonToIdentityPort(Protocol):
    def handle(self, link_person_to_identity_input_value: LinkPersonToIdentityInputValue) -> Identity:
        """Returns the identity linked to the person, also when it already was. Raises IdentityNotFoundError when
        no identity has the id, and IdentityAlreadyLinkedError when it is linked to another person."""
        ...
