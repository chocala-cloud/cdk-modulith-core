from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import SubscriberId


class InvalidSlugError(Exception):
    def __init__(self, slug: str) -> None:
        super().__init__(f"slug {slug!r} breaks the slug rules")


class SlugReservedError(Exception):
    def __init__(self, slug: Slug) -> None:
        super().__init__(f"slug {slug!r} is reserved")


class SlugTakenError(Exception):
    def __init__(self, slug: Slug, suggestions: tuple[Slug, ...] = ()) -> None:
        super().__init__(f"slug {slug!r} is taken")
        self.suggestions = suggestions


class OrganizationLimitReachedError(Exception):
    def __init__(self, subscriber_id: SubscriberId) -> None:
        super().__init__(f"subscriber {subscriber_id!r} already holds all its free organizations")


class PersonNotFoundError(Exception):
    pass
