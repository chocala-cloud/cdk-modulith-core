from dataclasses import dataclass, field, replace

from modulith_core.identity.domain.model.errors import IdentityNotFoundError, UserNotFoundError
from modulith_core.identity.domain.model.identity import Identity, IdentityId, UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue, CreateIdentityPort
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue, GetIdentityPort
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository
from modulith_core.identity.domain.port.outbound.user_client import UserClient
from tests.support.factory.identity import TEST_NOW, create_identity

CREATED_IDENTITY_ID = IdentityId("01JC5Z8Y6QNEWNEWNEWNEWNEWN")


@dataclass
class IdentityRepositoryStub(IdentityRepository):
    stored: list[Identity] = field(default_factory=list)
    created: list[Identity] = field(default_factory=list)

    def create(self, identity: Identity) -> Identity:
        self.created.append(identity)
        saved = replace(identity, identity_id=CREATED_IDENTITY_ID, created_at=TEST_NOW, updated_at=TEST_NOW)
        self.stored.append(saved)
        return saved

    def find_by_user_id(self, user_id: UserId) -> Identity | None:
        return next((identity for identity in self.stored if identity.user_id == user_id), None)

    def find_by_identity_id(self, identity_id: IdentityId) -> Identity | None:
        return next((identity for identity in self.stored if identity.identity_id == identity_id), None)


@dataclass
class UserClientStub(UserClient):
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
