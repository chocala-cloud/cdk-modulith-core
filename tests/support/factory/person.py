from datetime import UTC, datetime

from modulith_core.person.domain.model.person import IdentityId, Person, PersonId, PersonStatus

TEST_NOW = datetime(2026, 11, 7, 10, 0, tzinfo=UTC)
TEST_IDENTITY_ID = IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")
TEST_PERSON_ID = PersonId("01JC5Z8Y6QXD2PHWEXH1FBKA6G")  # derived from TEST_IDENTITY_ID
TEST_NAME = "Ana Ávila"
TEST_EMAIL = "ana@avila-labs.dev"


def create_person(
    *,
    person_id: PersonId = TEST_PERSON_ID,
    identity_id: IdentityId = TEST_IDENTITY_ID,
    name: str = TEST_NAME,
    email: str = TEST_EMAIL,
    status: PersonStatus = PersonStatus.ACTIVE,
    created_at: datetime = TEST_NOW,
    updated_at: datetime = TEST_NOW,
) -> Person:
    return Person(
        person_id=person_id,
        identity_id=identity_id,
        name=name,
        email=email,
        status=status,
        created_at=created_at,
        updated_at=updated_at,
    )
