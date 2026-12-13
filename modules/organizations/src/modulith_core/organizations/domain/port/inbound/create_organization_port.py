from dataclasses import dataclass
from typing import Protocol

from modulith_core.organizations.domain.model.organization import GroupKind, Organization
from modulith_core.organizations.domain.model.person import IdentityId


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrganizationInputValue:
    identity_id: IdentityId
    name: str
    slug: str
    kind: GroupKind
    time_zone: str
    correlation_id: str


class CreateOrganizationPort(Protocol):
    def handle(self, create_organization_input_value: CreateOrganizationInputValue) -> Organization:
        """Creates a free organization with its creator as its first member, or returns the one the creator already
        holds under the slug, as stored. Raises InvalidSlugError, SlugReservedError, PersonNotFoundError,
        OrganizationLimitReachedError, or SlugTakenError with free suggestions."""
        ...
