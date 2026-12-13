from dataclasses import dataclass

from modulith_core.organizations.domain.model.errors import PersonNotFoundError, SlugReservedError, SlugTakenError
from modulith_core.organizations.domain.model.member import Member, MemberRole, MemberScope, MemberStatus
from modulith_core.organizations.domain.model.organization import Organization
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import to_individual_subscriber_id
from modulith_core.organizations.domain.port.inbound.create_organization_port import CreateOrganizationInputValue, CreateOrganizationPort
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository
from modulith_core.organizations.domain.port.outbound.person_client import PersonClient
from modulith_core.organizations.domain.service.slug_service import build_slug_candidates, is_reserved_slug, pick_free_slugs, validate_slug


@dataclass(frozen=True, slots=True)
class CreateOrganizationUseCase(CreateOrganizationPort):
    organization_repository: OrganizationRepository
    person_client: PersonClient

    def handle(self, create_organization_input_value: CreateOrganizationInputValue) -> Organization:
        validate_slug(create_organization_input_value.slug)
        slug = Slug(create_organization_input_value.slug)
        if is_reserved_slug(slug):
            raise SlugReservedError(slug)
        identity_id = create_organization_input_value.identity_id
        person = self.person_client.find_by_identity_id(identity_id)
        if person is None:
            raise PersonNotFoundError(f"identity {identity_id!r} has no person")

        organization = Organization(
            slug=slug,
            name=create_organization_input_value.name,
            kind=create_organization_input_value.kind,
            time_zone=create_organization_input_value.time_zone,
            created_by_person_id=person.id,
            subscriber_id=to_individual_subscriber_id(person.id),
            members=(Member(person=person, role=MemberRole.ORG_ADMIN, scope=MemberScope.SELF, status=MemberStatus.ACTIVE),),
        )
        try:
            return self.organization_repository.create(organization, correlation_id=create_organization_input_value.correlation_id)
        except SlugTakenError as error:
            existing = self.organization_repository.find_by_slug(slug)
            if existing is not None and existing.created_by_person_id == person.id:
                return existing
            candidates = build_slug_candidates(slug)
            holders = self.organization_repository.find_by_slugs(candidates)
            taken = frozenset(holder.slug for holder in holders)
            raise SlugTakenError(slug, pick_free_slugs(candidates, taken)) from error
