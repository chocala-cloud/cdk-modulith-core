import pytest

from modulith_core.catalog.domain.model.category import CategoryCode
from modulith_core.catalog.domain.model.plan import PlanCode
from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.usecase.list_values_use_case import ListValuesUseCase

pytestmark = pytest.mark.unit


def test_list_values_returns_the_eighteen_values_in_catalogue_order() -> None:
    values = ListValuesUseCase().handle()

    assert [value.code for value in values] == [
        "OWNERSHIP",
        "CUSTOMER_FIRST",
        "TEAMWORK",
        "BOLD_IDEAS",
        "INTEGRITY",
        "EFFORT",
        "TEAM_PLAY",
        "GOOD_COMMS",
        "LEADERSHIP",
        "CLUTCH_MOMENT",
        "HELPING_OUT",
        "CURIOSITY",
        "PERSEVERANCE",
        "GREAT_IDEA",
        "SHOWING_UP",
        "KINDNESS",
        "INITIATIVE",
        "GENEROSITY",
    ]


def test_list_values_assigns_teamwork_to_work_education_and_community_on_the_free_plan() -> None:
    values = ListValuesUseCase().handle()

    assert next(value for value in values if value.code == "TEAMWORK") == Value(
        code="TEAMWORK",
        name="Teamwork",
        description="Works with others towards a shared goal.",
        categories=(CategoryCode.WORK, CategoryCode.EDUCATION, CategoryCode.COMMUNITY),
        plans=(PlanCode.FREE,),
    )
