from dataclasses import dataclass
from typing import Protocol

from modulith_core.identity.domain.model.identity import Identity, UserId


@dataclass(frozen=True, slots=True)
class CreateIdentityInputValue:
    user_id: UserId
    username: str


class CreateIdentityPort(Protocol):
    def handle(self, create_identity_input_value: CreateIdentityInputValue) -> Identity:
        """Creates the identity of the Cognito user. Raises IdentityAlreadyExistsError when it already has one."""
        ...
