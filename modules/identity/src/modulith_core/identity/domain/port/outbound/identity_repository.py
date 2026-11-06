from typing import Protocol

from modulith_core.identity.domain.model.identity import Identity, IdentityId, IdentityStatus, UserId


class IdentityRepository(Protocol):
    def create(self, *, user_id: UserId, username: str, status: IdentityStatus) -> Identity:
        """Returns the new identity with its generated id and timestamps. Raises IdentityAlreadyExistsError,
        writing nothing, when the Cognito user already has an identity."""
        ...

    def update(self, identity: Identity) -> Identity:
        """Returns the identity as stored, with its new updated_at. Raises IdentityNotFoundError, writing
        nothing, when the identity does not exist."""
        ...

    def find_by_user_id(self, user_id: UserId) -> Identity | None: ...

    def find_by_identity_id(self, identity_id: IdentityId) -> Identity | None: ...
