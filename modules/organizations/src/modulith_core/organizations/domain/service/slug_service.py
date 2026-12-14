import re

from modulith_core.organizations.domain.model.errors import InvalidSlugError
from modulith_core.organizations.domain.model.slug import Slug

SLUG_MIN_LENGTH = 3
SLUG_MAX_LENGTH = 39
_EXPRESSION_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_RESERVED_SLUGS = frozenset(
    {
        "admin",
        "administrator",
        "api",
        "app",
        "avila",
        "avila-labs",
        "billing",
        "categories",
        "chocala",
        "help",
        "new",
        "official",
        "root",
        "security",
        "settings",
        "slugs",
        "staff",
        "status",
        "support",
        "system",
        "www",
    }
)
_SUGGESTION_NUMBERS = range(2, 8)
_SUGGESTION_COUNT = 3


def validate_slug(slug: str) -> None:
    if not SLUG_MIN_LENGTH <= len(slug) <= SLUG_MAX_LENGTH:
        raise InvalidSlugError(slug)
    if not _EXPRESSION_SLUG.fullmatch(slug):
        raise InvalidSlugError(slug)


def is_reserved_slug(slug: Slug) -> bool:
    return slug in _RESERVED_SLUGS


def build_slug_candidates(slug: Slug) -> tuple[Slug, ...]:
    candidates: list[Slug] = []
    for number in _SUGGESTION_NUMBERS:
        suffix = f"-{number}"
        base = slug[: SLUG_MAX_LENGTH - len(suffix)].rstrip("-")
        candidate = Slug(base + suffix)
        # A 39-character slug ending in its own suffix is its own candidate: BatchGetItem refuses repeated keys
        if candidate != slug:
            candidates.append(candidate)
    return tuple(candidates)


def pick_free_slugs(candidates: tuple[Slug, ...], taken: frozenset[Slug]) -> tuple[Slug, ...]:
    free = [candidate for candidate in candidates if candidate not in taken]
    return tuple(free[:_SUGGESTION_COUNT])
