import pytest

from modulith_core.organizations.domain.model.errors import InvalidSlugError
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.service.slug_service import build_slug_candidates, is_reserved_slug, pick_free_slugs, validate_slug

pytestmark = pytest.mark.unit

_LONGEST_SLUG = "a" * 39


@pytest.mark.parametrize("slug", ["abc", "los-pinos-padel", "club-2024", _LONGEST_SLUG], ids=["shortest", "words", "digits", "longest"])
def test_validate_slug_accepts_a_slug_that_follows_the_rules(slug: str) -> None:
    validate_slug(slug)


@pytest.mark.parametrize(
    "slug",
    ["ab", "a" * 40, "Los-Pinos", "los--pinos", "-los-pinos", "los-pinos-", "los_pinos", "los pinos", "pádel", ""],
    ids=["too-short", "too-long", "uppercase", "double-hyphen", "leading-hyphen", "trailing-hyphen", "underscore", "space", "accent", "empty"],
)
def test_validate_slug_rejects_a_slug_that_breaks_the_rules(slug: str) -> None:
    with pytest.raises(InvalidSlugError, match=r"breaks the slug rules$"):
        validate_slug(slug)


@pytest.mark.parametrize("slug", ["admin", "categories", "slugs"])
def test_is_reserved_slug_holds_for_a_reserved_word(slug: str) -> None:
    assert is_reserved_slug(Slug(slug))


def test_is_reserved_slug_does_not_hold_for_an_ordinary_slug() -> None:
    assert not is_reserved_slug(Slug("los-pinos"))


def test_build_slug_candidates_numbers_the_slug_from_two_to_seven() -> None:
    candidates = build_slug_candidates(Slug("los-pinos"))

    assert candidates == ("los-pinos-2", "los-pinos-3", "los-pinos-4", "los-pinos-5", "los-pinos-6", "los-pinos-7")


def test_build_slug_candidates_cuts_a_long_slug_to_fit_the_suffix() -> None:
    candidates = build_slug_candidates(Slug(_LONGEST_SLUG))

    assert candidates[0] == "a" * 37 + "-2"
    assert {len(candidate) for candidate in candidates} == {39}


def test_build_slug_candidates_drops_the_hyphen_the_cut_leaves_at_the_end() -> None:
    candidates = build_slug_candidates(Slug("a" * 36 + "-bc"))

    assert candidates[0] == "a" * 36 + "-2"


def test_build_slug_candidates_never_offers_the_slug_itself() -> None:
    slug = Slug("a" * 37 + "-3")

    candidates = build_slug_candidates(slug)

    assert slug not in candidates
    assert len(candidates) == 5


def test_pick_free_slugs_offers_the_first_three_that_are_not_taken() -> None:
    candidates = build_slug_candidates(Slug("los-pinos"))

    free = pick_free_slugs(candidates, frozenset({Slug("los-pinos-2"), Slug("los-pinos-4")}))

    assert free == ("los-pinos-3", "los-pinos-5", "los-pinos-6")


def test_pick_free_slugs_offers_fewer_when_fewer_are_free() -> None:
    candidates = build_slug_candidates(Slug("los-pinos"))

    free = pick_free_slugs(candidates, frozenset(candidates[:5]))

    assert free == ("los-pinos-7",)
