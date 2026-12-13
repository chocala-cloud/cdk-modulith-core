from dataclasses import dataclass, field, replace

from modulith_core.organizations.domain.model.errors import OrganizationLimitReachedError, SlugTakenError
from modulith_core.organizations.domain.model.organization import Organization
from modulith_core.organizations.domain.model.person import IdentityId, Person, PersonId
from modulith_core.organizations.domain.model.slug import Slug, SlugStatus
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import (
    CheckOrganizationSlugInputValue,
    CheckOrganizationSlugOutputValue,
    CheckOrganizationSlugPort,
)
from modulith_core.organizations.domain.port.inbound.create_organization_port import CreateOrganizationInputValue, CreateOrganizationPort
from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import (
    ListPersonOrganizationsInputValue,
    ListPersonOrganizationsPort,
)
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository
from modulith_core.organizations.domain.port.outbound.person_client import PersonClient
from tests.support.factory.organizations import TEST_NOW, TEST_ORG_ID, TEST_ORGANIZATION, TEST_PERSON, TEST_SLUG, without_members

_AVAILABLE = CheckOrganizationSlugOutputValue(slug=TEST_SLUG, status=SlugStatus.AVAILABLE)
_FOUND = (without_members(TEST_ORGANIZATION),)


@dataclass
class OrganizationRepositoryStub(OrganizationRepository):
    stored: list[Organization] = field(default_factory=list)
    created: list[Organization] = field(default_factory=list)
    correlation_ids: list[str] = field(default_factory=list)
    limit_reached: bool = False
    asked_slugs: list[tuple[Slug, ...]] = field(default_factory=list)
    asked_person_ids: list[PersonId] = field(default_factory=list)

    def create(self, organization: Organization, *, correlation_id: str) -> Organization:
        self.created.append(organization)
        self.correlation_ids.append(correlation_id)
        if any(stored.slug == organization.slug for stored in self.stored):
            raise SlugTakenError(organization.slug)
        if self.limit_reached:
            raise OrganizationLimitReachedError(organization.subscriber_id)
        joined = tuple(replace(member, joined_at=TEST_NOW) for member in organization.members)
        saved = replace(organization, id=TEST_ORG_ID, created_at=TEST_NOW, members=joined)
        self.stored.append(saved)
        return saved

    def find_by_slug(self, slug: Slug) -> Organization | None:
        return next((without_members(stored) for stored in self.stored if stored.slug == slug), None)

    def find_by_slugs(self, slugs: tuple[Slug, ...]) -> tuple[Organization, ...]:
        self.asked_slugs.append(slugs)
        return tuple(without_members(stored) for stored in self.stored if stored.slug in slugs)

    def find_by_person(self, person_id: PersonId) -> tuple[Organization, ...]:
        self.asked_person_ids.append(person_id)
        return tuple(without_members(stored) for stored in self.stored)


@dataclass
class PersonClientStub(PersonClient):
    person: Person | None = TEST_PERSON
    received: list[IdentityId] = field(default_factory=list)

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        self.received.append(identity_id)
        return self.person


@dataclass
class CreateOrganizationPortStub(CreateOrganizationPort):
    organization: Organization = TEST_ORGANIZATION
    failure: Exception | None = None
    received: list[CreateOrganizationInputValue] = field(default_factory=list)

    def handle(self, create_organization_input_value: CreateOrganizationInputValue) -> Organization:
        self.received.append(create_organization_input_value)
        if self.failure is not None:
            raise self.failure
        return self.organization


@dataclass
class CheckOrganizationSlugPortStub(CheckOrganizationSlugPort):
    checked: CheckOrganizationSlugOutputValue = _AVAILABLE
    failure: Exception | None = None
    received: list[CheckOrganizationSlugInputValue] = field(default_factory=list)

    def handle(self, check_organization_slug_input_value: CheckOrganizationSlugInputValue) -> CheckOrganizationSlugOutputValue:
        self.received.append(check_organization_slug_input_value)
        if self.failure is not None:
            raise self.failure
        return self.checked


@dataclass
class ListPersonOrganizationsPortStub(ListPersonOrganizationsPort):
    organizations: tuple[Organization, ...] = _FOUND
    received: list[ListPersonOrganizationsInputValue] = field(default_factory=list)

    def handle(self, list_person_organizations_input_value: ListPersonOrganizationsInputValue) -> tuple[Organization, ...]:
        self.received.append(list_person_organizations_input_value)
        return self.organizations
