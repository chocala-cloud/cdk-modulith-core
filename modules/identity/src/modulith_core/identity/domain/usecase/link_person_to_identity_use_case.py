from dataclasses import dataclass, replace

from modulith_core.identity.domain.model.errors import IdentityAlreadyLinkedError, IdentityNotFoundError
from modulith_core.identity.domain.model.identity import Identity
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue, LinkPersonToIdentityPort
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository


@dataclass(frozen=True, slots=True)
class LinkPersonToIdentityUseCase(LinkPersonToIdentityPort):
    identity_repository: IdentityRepository

    def handle(self, link_person_to_identity_input_value: LinkPersonToIdentityInputValue) -> Identity:
        identity_id = link_person_to_identity_input_value.identity_id
        person_id = link_person_to_identity_input_value.person_id
        identity = self.identity_repository.find_by_identity_id(identity_id)
        if identity is None:
            raise IdentityNotFoundError(f"no identity {identity_id!r}")
        if identity.person_id == person_id:
            return identity
        if identity.person_id is not None:
            raise IdentityAlreadyLinkedError(f"identity {identity_id!r} is linked to {identity.person_id!r}, not {person_id!r}")

        return self.identity_repository.update(replace(identity, person_id=person_id))
