from typing import Protocol

from modulith_core.organizations.domain.model.organization import Organization
from modulith_core.organizations.domain.model.person import PersonId
from modulith_core.organizations.domain.model.slug import Slug


class OrganizationRepository(Protocol):
    def create(self, organization: Organization, *, correlation_id: str) -> Organization:
        """Writes the organization, its slug as TAKEN, each of its members keyed by their person, and counts it on its
        subscriber's counter, all or nothing. Returns it with its id and creation time. Raises SlugTakenError or
        OrganizationLimitReachedError, writing nothing."""
        ...

    def find_created_by(self, slug: Slug, person_id: PersonId) -> Organization | None:
        """Returns the organization of the slug when the person created it, read strongly consistent, without its
        members; otherwise None."""
        ...

    def find_taken_slugs(self, slugs: tuple[Slug, ...]) -> frozenset[Slug]:
        """Returns which of the slugs belong to an organization, read eventually consistent."""
        ...

    def find_by_person(self, person_id: PersonId) -> tuple[Organization, ...]:
        """Returns the organizations where the person is an active member, oldest first, without their members. A
        member written a fraction of a second ago may be missing."""
        ...
