from dataclasses import dataclass, field

from modulith_core.identity.domain.model.errors import IdentityNotFoundError, UserNotFoundError
from modulith_core.identity.domain.model.identity import Identity, IdentityId, IdentityStatus, UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue, CreateIdentityPort
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue, GetIdentityPort
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue, LinkPersonToIdentityPort
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository
from modulith_core.identity.domain.port.outbound.user_directory import UserDirectory
from tests.support.factory.identity import create_identity

CREATED_IDENTITY_ID = IdentityId("01JC5Z8Y6QNEWNEWNEWNEWNEWN")


@dataclass
class IdentityRepositoryStub(IdentityRepository):
    stored: list[Identity] = field(default_factory=list)
    created: list[tuple[UserId, str, IdentityStatus]] = field(default_factory=list)
    updated: list[Identity] = field(default_factory=list)

    def create(self, *, user_id: UserId, username: str, status: IdentityStatus) -> Identity:
        self.created.append((user_id, username, status))
        identity = create_identity(identity_id=CREATED_IDENTITY_ID, user_id=user_id, username=username, status=status)
        self.stored.append(identity)
        return identity

    def update(self, identity: Identity) -> Identity:
        self.updated.append(identity)
        return identity

    def find_by_user_id(self, user_id: UserId) -> Identity | None:
        return next((identity for identity in self.stored if identity.user_id == user_id), None)

    def find_by_identity_id(self, identity_id: IdentityId) -> Identity | None:
        return next((identity for identity in self.stored if identity.identity_id == identity_id), None)


@dataclass
class UserDirectoryStub(UserDirectory):
    emails: dict[str, str] = field(default_factory=lambda: {"ana": "ana@avila-labs.dev"})

    def get_email(self, username: str) -> str:
        if username not in self.emails:
            raise UserNotFoundError(f"user {username!r} not found")
        return self.emails[username]


@dataclass
class CreateIdentityPortStub(CreateIdentityPort):
    identity: Identity = field(default_factory=create_identity)
    received: list[CreateIdentityInputValue] = field(default_factory=list)

    def handle(self, create_identity_input_value: CreateIdentityInputValue) -> Identity:
        self.received.append(create_identity_input_value)
        return self.identity


@dataclass
class GetIdentityPortStub(GetIdentityPort):
    output: GetIdentityOutputValue | None = None
    failure: Exception | None = None
    received: list[IdentityId] = field(default_factory=list)

    def handle(self, identity_id: IdentityId) -> GetIdentityOutputValue:
        self.received.append(identity_id)
        if self.failure is not None:
            raise self.failure
        if self.output is None:
            raise IdentityNotFoundError(f"no identity {identity_id!r}")
        return self.output


@dataclass
class LinkPersonToIdentityPortStub(LinkPersonToIdentityPort):
    failing_identity_ids: frozenset[IdentityId] = frozenset()
    received: list[LinkPersonToIdentityInputValue] = field(default_factory=list)

    def handle(self, link_person_to_identity_input_value: LinkPersonToIdentityInputValue) -> Identity:
        self.received.append(link_person_to_identity_input_value)
        if link_person_to_identity_input_value.identity_id in self.failing_identity_ids:
            raise IdentityNotFoundError(f"no identity {link_person_to_identity_input_value.identity_id!r}")
        return create_identity(identity_id=link_person_to_identity_input_value.identity_id, person_id=link_person_to_identity_input_value.person_id)
