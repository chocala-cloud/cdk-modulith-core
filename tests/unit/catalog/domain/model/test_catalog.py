import re

import pytest

from modulith_core.catalog.domain.model.catalog import CATEGORIES, PLANS, VALUES, find_category, find_plan
from modulith_core.catalog.domain.model.category import Category, CategoryCode, Kind, KindCode
from modulith_core.catalog.domain.model.plan import Plan, PlanCode

pytestmark = pytest.mark.unit

_CODE = re.compile(r"[A-Z]+(_[A-Z]+)*")


def _get_kinds() -> list[Kind]:
    kinds: list[Kind] = []
    for category in CATEGORIES:
        kinds.extend(category.kinds)
    return kinds


def _get_groups_on_plans() -> list[tuple[Category, Kind, Plan]]:
    groups: list[tuple[Category, Kind, Plan]] = []
    for category in CATEGORIES:
        for kind in category.kinds:
            groups.extend((category, kind, plan) for plan in PLANS)
    return groups


def _to_group_id(group: tuple[Category, Kind, Plan]) -> str:
    _, kind, plan = group
    return f"{kind.code}-{plan.code}"


@pytest.mark.parametrize("group", _get_groups_on_plans(), ids=_to_group_id)
def test_catalog_never_starts_a_group_with_more_values_than_its_plan_allows(group: tuple[Category, Kind, Plan]) -> None:
    category, kind, plan = group

    assignable = [value.code for value in VALUES if value.is_assignable_to(category.code, kind.code, plan.code)]

    # Fails on purpose when a value is added without raising maxValues: a group starts with every value it can be assigned
    assert len(assignable) <= plan.entitlements.max_values, (
        f"{kind.code} on {plan.code} would start with {len(assignable)} values {assignable}, but the plan allows "
        f"{plan.entitlements.max_values}: assign fewer values to the kind or raise the plan's maxValues"
    )


def test_catalog_offers_each_category_once_in_the_onboarding_order() -> None:
    assert [category.code for category in CATEGORIES] == [CategoryCode.WORK, CategoryCode.SPORTS, CategoryCode.EDUCATION, CategoryCode.COMMUNITY]


def test_catalog_offers_each_kind_in_exactly_one_category() -> None:
    assert sorted(kind.code for kind in _get_kinds()) == sorted(KindCode)


def test_catalog_has_a_plan_for_each_plan_code() -> None:
    assert [plan.code for plan in PLANS] == list(PlanCode)


def test_catalog_value_codes_are_unique() -> None:
    codes = [value.code for value in VALUES]

    assert len(codes) == len(set(codes)), codes


@pytest.mark.parametrize(
    "codes",
    [
        [category.code for category in CATEGORIES],
        [kind.code for kind in _get_kinds()],
        [value.code for value in VALUES],
        [plan.code for plan in PLANS],
    ],
    ids=["categories", "kinds", "values", "plans"],
)
def test_catalog_codes_are_uppercase_words_joined_by_underscores(codes: list[str]) -> None:
    assert codes, "no code: the format check would be vacuous"

    assert [code for code in codes if not _CODE.fullmatch(code)] == []


def test_catalog_assigns_every_value_only_to_categories_it_offers() -> None:
    offered = {category.code for category in CATEGORIES}

    assert [value.code for value in VALUES if not set(value.categories) <= offered] == []


def test_catalog_assigns_every_value_only_to_kinds_it_offers() -> None:
    offered = {kind.code for kind in _get_kinds()}

    assert [value.code for value in VALUES if not set(value.kinds) <= offered] == []


def test_catalog_assigns_every_value_only_to_plans_it_offers() -> None:
    offered = {plan.code for plan in PLANS}

    assert [value.code for value in VALUES if not set(value.plans) <= offered] == []


def test_catalog_can_assign_every_value_to_some_group_on_some_plan() -> None:
    assert [value.code for value in VALUES if not (value.categories or value.kinds) or not value.plans] == []


def test_find_category_finds_the_category_of_the_code() -> None:
    category = find_category("EDUCATION")

    assert category is not None
    assert (category.code, category.name) == (CategoryCode.EDUCATION, "Education")


def test_find_category_finds_nothing_for_an_unknown_code() -> None:
    assert find_category("KITCHEN") is None


def test_find_plan_finds_the_plan_of_the_code() -> None:
    plan = find_plan("FREE")

    assert plan is not None
    assert (plan.code, plan.name) == (PlanCode.FREE, "Free")


def test_find_plan_finds_nothing_for_an_unknown_code() -> None:
    assert find_plan("PREMIUM") is None
