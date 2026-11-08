from dataclasses import dataclass

from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError
from modulith_core.identity.domain.model.identity import Identity, IdentityStatus
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue, CreateIdentityPort
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository


@dataclass(frozen=True, slots=True)
class CreateIdentityUseCase(CreateIdentityPort):
    identity_repository: IdentityRepository

    def handle(self, create_identity_input_value: CreateIdentityInputValue) -> Identity:
        user_id = create_identity_input_value.user_id
        if self.identity_repository.find_by_user_id(user_id) is not None:
            raise IdentityAlreadyExistsError(f"user {user_id!r} already has an identity")

        return self.identity_repository.create(Identity(user_id=user_id, username=create_identity_input_value.username, status=IdentityStatus.ACTIVE))
