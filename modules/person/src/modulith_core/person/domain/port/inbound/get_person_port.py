from dataclasses import dataclass
from typing import Protocol

from modulith_core.person.domain.model.person import IdentityId, Person


@dataclass(frozen=True, slots=True, kw_only=True)
class GetPersonInputValue:
    identity_id: IdentityId


class GetPersonPort(Protocol):
    def handle(self, get_person_input_value: GetPersonInputValue) -> Person:
        """Returns the person of the identity, as stored. Raises PersonNotFoundError when the identity has none."""
        ...
