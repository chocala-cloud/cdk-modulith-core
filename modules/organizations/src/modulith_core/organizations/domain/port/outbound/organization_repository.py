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

    def find_by_slug(self, slug: Slug) -> Organization | None:
        """Returns the organization that holds the slug, read strongly consistent, without its members; None when no
        organization holds it."""
        ...

    def find_by_slugs(self, slugs: tuple[Slug, ...]) -> tuple[Organization, ...]:
        """Returns the organizations that hold the slugs, in no order, read strongly consistent, without their
        members. A slug no organization holds adds none."""
        ...

    def find_by_person(self, person_id: PersonId) -> tuple[Organization, ...]:
        """Returns the organizations where the person is an active member, oldest first, without their members. A
        member written a fraction of a second ago may be missing."""
        ...
