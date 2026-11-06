from dataclasses import dataclass

from modulith_core.identity.domain.model.errors import IdentityNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue, GetIdentityPort
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository
from modulith_core.identity.domain.port.outbound.user_directory import UserDirectory


@dataclass(frozen=True, slots=True)
class GetIdentityUseCase(GetIdentityPort):
    identity_repository: IdentityRepository
    user_directory: UserDirectory

    def handle(self, identity_id: IdentityId) -> GetIdentityOutputValue:
        identity = self.identity_repository.find_by_identity_id(identity_id)
        if identity is None:
            raise IdentityNotFoundError(f"no identity {identity_id!r}")

        email = self.user_directory.get_email(identity.username)
        return GetIdentityOutputValue(identity_id=identity.identity_id, person_id=identity.person_id, email=email)
