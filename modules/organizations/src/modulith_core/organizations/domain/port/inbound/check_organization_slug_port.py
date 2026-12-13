from dataclasses import dataclass
from typing import Protocol

from modulith_core.organizations.domain.model.slug import Slug, SlugStatus


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckOrganizationSlugInputValue:
    slug: str


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckOrganizationSlugOutputValue:
    slug: Slug
    status: SlugStatus
    suggestions: tuple[Slug, ...] = ()


class CheckOrganizationSlugPort(Protocol):
    def handle(self, check_organization_slug_input_value: CheckOrganizationSlugInputValue) -> CheckOrganizationSlugOutputValue:
        """Returns the slug's status, with free suggestions when it is TAKEN. Raises InvalidSlugError when the text
        breaks the slug rules."""
        ...
