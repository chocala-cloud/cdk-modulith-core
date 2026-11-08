from dataclasses import replace
from datetime import UTC, datetime

from modulith_core.identity.domain.model.identity import Identity, IdentityId, IdentityStatus, PersonId, UserId

TEST_NOW = datetime(2026, 11, 7, 10, 0, tzinfo=UTC)
TEST_IDENTITY_ID = IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")
TEST_USER_ID = UserId("sub-ana")
TEST_USERNAME = "ana"
TEST_PERSON_ID = PersonId("01JC5Z8Y6QA1B2C3D4E5F6G7H8")
TEST_USER_POOL_ID = "eu-west-1_Test"


def create_identity(
    *,
    identity_id: IdentityId = TEST_IDENTITY_ID,
    user_id: UserId = TEST_USER_ID,
    username: str = TEST_USERNAME,
    status: IdentityStatus = IdentityStatus.ACTIVE,
    created_at: datetime = TEST_NOW,
    updated_at: datetime = TEST_NOW,
    person_id: PersonId | None = None,
) -> Identity:
    return Identity(
        identity_id=identity_id,
        user_id=user_id,
        username=username,
        status=status,
        created_at=created_at,
        updated_at=updated_at,
        person_id=person_id,
    )


def unsaved(identity: Identity) -> Identity:
    # The identity as the use case hands it to the repository: without what the repository gives it
    return replace(identity, identity_id=None, created_at=None, updated_at=None)
