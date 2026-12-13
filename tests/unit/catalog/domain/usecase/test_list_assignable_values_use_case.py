import pytest

from modulith_core.catalog.domain.model.errors import NotInCatalogError
from modulith_core.catalog.domain.port.inbound.list_assignable_values_port import ListAssignableValuesInputValue
from modulith_core.catalog.domain.usecase.list_assignable_values_use_case import ListAssignableValuesUseCase

pytestmark = pytest.mark.unit

_WORK_VALUES = ["OWNERSHIP", "CUSTOMER_FIRST", "TEAMWORK", "BOLD_IDEAS", "INTEGRITY"]
_SPORTS_VALUES = ["EFFORT", "TEAM_PLAY", "GOOD_COMMS", "LEADERSHIP", "CLUTCH_MOMENT"]
_EDUCATION_VALUES = ["TEAMWORK", "HELPING_OUT", "CURIOSITY", "PERSEVERANCE", "GREAT_IDEA"]
_COMMUNITY_VALUES = ["TEAMWORK", "SHOWING_UP", "KINDNESS", "INITIATIVE", "GENEROSITY"]


def _list_codes(category: str, kind: str, plan: str) -> list[str]:
    values = ListAssignableValuesUseCase().handle(ListAssignableValuesInputValue(category=category, kind=kind, plan=plan))
    return [value.code for value in values]


@pytest.mark.parametrize(
    ("category", "kind", "expected"),
    [
        ("WORK", "COMPANY", _WORK_VALUES),
        ("WORK", "COMPANY_TEAM", _WORK_VALUES),
        ("SPORTS", "SPORTS_TEAM", _SPORTS_VALUES),
        ("SPORTS", "ESPORTS_TEAM", _SPORTS_VALUES),
        ("EDUCATION", "STUDENTS", _EDUCATION_VALUES),
        ("EDUCATION", "CLASS", _EDUCATION_VALUES),
        ("COMMUNITY", "VOLUNTEERS", _COMMUNITY_VALUES),
        ("COMMUNITY", "FRIENDS_FAMILY", _COMMUNITY_VALUES),
        ("COMMUNITY", "OTHER", _COMMUNITY_VALUES),
    ],
    ids=["company", "company-team", "sports-team", "esports-team", "students", "class", "volunteers", "friends-family", "other"],
)
def test_list_assignable_values_gives_each_kind_the_five_values_of_its_category_on_the_free_plan(
    category: str, kind: str, expected: list[str]
) -> None:
    assert _list_codes(category, kind, "FREE") == expected


def test_list_assignable_values_rejects_a_category_the_catalogue_does_not_have() -> None:
    with pytest.raises(NotInCatalogError, match=r"^the catalogue has no category 'KITCHEN'$"):
        _list_codes("KITCHEN", "COMPANY", "FREE")


def test_list_assignable_values_rejects_a_kind_of_another_category() -> None:
    with pytest.raises(NotInCatalogError, match=r"^category WORK has no kind 'SPORTS_TEAM'$"):
        _list_codes("WORK", "SPORTS_TEAM", "FREE")


def test_list_assignable_values_rejects_a_plan_the_catalogue_does_not_have() -> None:
    with pytest.raises(NotInCatalogError, match=r"^the catalogue has no plan 'PREMIUM'$"):
        _list_codes("WORK", "COMPANY", "PREMIUM")
