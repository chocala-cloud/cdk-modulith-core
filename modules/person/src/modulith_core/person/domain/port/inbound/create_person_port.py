from dataclasses import dataclass
from typing import Protocol

from modulith_core.person.domain.model.person import IdentityId, Person


@dataclass(frozen=True, slots=True)
class CreatePersonInputValue:
    identity_id: IdentityId
    name: str
    email: str


class CreatePersonPort(Protocol):
    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        """Creates the person of the identity. Raises PersonAlreadyExistsError when the identity already has one."""
        ...
