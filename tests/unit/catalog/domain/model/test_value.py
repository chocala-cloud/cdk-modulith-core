import pytest

from modulith_core.catalog.domain.model.category import CategoryCode, KindCode
from modulith_core.catalog.domain.model.plan import PlanCode
from modulith_core.catalog.domain.model.value import Value
from tests.support.factory.catalog import TEST_CATEGORY_VALUE, TEST_KIND_VALUE

pytestmark = pytest.mark.unit


def test_value_listing_a_category_is_assignable_to_every_kind_of_it() -> None:
    assignable = [
        TEST_CATEGORY_VALUE.is_assignable_to(CategoryCode.SPORTS, kind, PlanCode.FREE) for kind in (KindCode.SPORTS_TEAM, KindCode.ESPORTS_TEAM)
    ]

    assert assignable == [True, True]


def test_value_listing_a_kind_is_assignable_to_that_kind() -> None:
    assert TEST_KIND_VALUE.is_assignable_to(CategoryCode.SPORTS, KindCode.ESPORTS_TEAM, PlanCode.FREE)


def test_value_listing_a_kind_is_not_assignable_to_another_kind_of_its_category() -> None:
    assert not TEST_KIND_VALUE.is_assignable_to(CategoryCode.SPORTS, KindCode.SPORTS_TEAM, PlanCode.FREE)


def test_value_is_not_assignable_to_a_group_of_another_category() -> None:
    assert not TEST_CATEGORY_VALUE.is_assignable_to(CategoryCode.WORK, KindCode.COMPANY, PlanCode.FREE)


def test_value_is_not_assignable_on_a_plan_it_does_not_list() -> None:
    value = Value(code="EFFORT", name="Effort", description="Gives everything.", categories=(CategoryCode.SPORTS,), plans=())

    assert not value.is_assignable_to(CategoryCode.SPORTS, KindCode.SPORTS_TEAM, PlanCode.FREE)
