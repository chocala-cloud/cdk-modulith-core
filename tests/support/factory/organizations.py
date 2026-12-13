from dataclasses import replace
from datetime import UTC, datetime

from modulith_core.organizations.domain.model.member import Member, MemberRole, MemberScope, MemberStatus
from modulith_core.organizations.domain.model.organization import Organization, OrganizationId, SportsTeam
from modulith_core.organizations.domain.model.person import IdentityId, Person, PersonId
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import SubscriberId
from modulith_core.organizations.domain.port.inbound.create_organization_port import CreateOrganizationInputValue

TEST_NOW = datetime(2026, 12, 9, 18, 0, tzinfo=UTC)
TEST_IDENTITY_ID = IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")
TEST_PERSON_ID = PersonId("01JC5Z8Y6QXD2PHWEXH1FBKA6G")  # derived from TEST_IDENTITY_ID
TEST_OTHER_PERSON_ID = PersonId("01JE2W4X6Y8Z0A1B2C3D4E5F6G")
TEST_ORG_ID = OrganizationId("01JF8XKQ6R4M3N2P1Q0R9S8T7V")
TEST_SLUG = Slug("los-pinos-padel")
TEST_CORRELATION_ID = "JKJaXmPLvHcESHA="

TEST_PERSON = Person(id=TEST_PERSON_ID, first_name="Ana", last_name="Ávila", email="ana@avila-labs.dev")

TEST_ORGANIZATION = Organization(
    id=TEST_ORG_ID,
    slug=TEST_SLUG,
    name="Los Pinos Pádel",
    kind=SportsTeam(sport="Pádel"),
    time_zone="Europe/Madrid",
    created_by_person_id=TEST_PERSON_ID,
    subscriber_id=SubscriberId(TEST_PERSON_ID),
    members=(Member(person=TEST_PERSON, role=MemberRole.ORG_ADMIN, scope=MemberScope.SELF, status=MemberStatus.ACTIVE, joined_at=TEST_NOW),),
    created_at=TEST_NOW,
)


def unsaved(organization: Organization) -> Organization:
    # The organization as the use case hands it to the repository: without what the repository gives it
    members = tuple(replace(member, joined_at=None) for member in organization.members)
    return replace(organization, id=None, created_at=None, members=members)


def without_members(organization: Organization) -> Organization:
    # The organization as the repository's finders return it: they never read the members
    return replace(organization, members=())


def create_organization_input_value(organization: Organization) -> CreateOrganizationInputValue:
    return CreateOrganizationInputValue(
        identity_id=TEST_IDENTITY_ID,
        name=organization.name,
        slug=organization.slug,
        kind=organization.kind,
        time_zone=organization.time_zone,
        correlation_id=TEST_CORRELATION_ID,
    )
