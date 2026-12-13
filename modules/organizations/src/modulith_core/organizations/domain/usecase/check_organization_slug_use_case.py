from dataclasses import dataclass

from modulith_core.organizations.domain.model.slug import Slug, SlugStatus
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import (
    CheckOrganizationSlugInputValue,
    CheckOrganizationSlugOutputValue,
    CheckOrganizationSlugPort,
)
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository
from modulith_core.organizations.domain.service.slug_service import build_slug_candidates, is_reserved_slug, pick_free_slugs, validate_slug


@dataclass(frozen=True, slots=True)
class CheckOrganizationSlugUseCase(CheckOrganizationSlugPort):
    organization_repository: OrganizationRepository

    def handle(self, check_organization_slug_input_value: CheckOrganizationSlugInputValue) -> CheckOrganizationSlugOutputValue:
        validate_slug(check_organization_slug_input_value.slug)
        slug = Slug(check_organization_slug_input_value.slug)
        if is_reserved_slug(slug):
            return CheckOrganizationSlugOutputValue(slug=slug, status=SlugStatus.RESERVED)
        candidates = build_slug_candidates(slug)
        holders = self.organization_repository.find_by_slugs((slug, *candidates))
        taken = frozenset(holder.slug for holder in holders)
        if slug not in taken:
            return CheckOrganizationSlugOutputValue(slug=slug, status=SlugStatus.AVAILABLE)
        return CheckOrganizationSlugOutputValue(slug=slug, status=SlugStatus.TAKEN, suggestions=pick_free_slugs(candidates, taken))
