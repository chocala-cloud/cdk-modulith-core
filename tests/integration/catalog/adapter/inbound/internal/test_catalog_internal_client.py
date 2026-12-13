import pytest

from modulith_core.catalog.adapter.inbound.internal.catalog_internal_client import CatalogInternalClient, EntitlementsResponse, ValueResponse
from modulith_core.catalog.domain.model.errors import NotInCatalogError
from modulith_core.catalog.domain.port.inbound.get_plan_port import GetPlanInputValue
from modulith_core.catalog.domain.port.inbound.list_assignable_values_port import ListAssignableValuesInputValue
from tests.support.catalog.stubs import GetPlanPortStub, ListAssignableValuesPortStub

pytestmark = pytest.mark.integration


def _create_client(
    list_assignable_values_port: ListAssignableValuesPortStub | None = None, get_plan_port: GetPlanPortStub | None = None
) -> CatalogInternalClient:
    return CatalogInternalClient(
        list_assignable_values_port=list_assignable_values_port or ListAssignableValuesPortStub(),
        get_plan_port=get_plan_port or GetPlanPortStub(),
    )


def test_catalog_internal_client_asks_the_port_for_the_values_of_the_category_kind_and_plan() -> None:
    port = ListAssignableValuesPortStub()

    _create_client(list_assignable_values_port=port).list_assignable_values("SPORTS", "ESPORTS_TEAM", "FREE")

    assert port.received == [ListAssignableValuesInputValue(category="SPORTS", kind="ESPORTS_TEAM", plan="FREE")]


def test_catalog_internal_client_answers_the_code_name_and_description_of_each_assignable_value() -> None:
    values = _create_client().list_assignable_values("SPORTS", "ESPORTS_TEAM", "FREE")

    assert values == (
        ValueResponse(code="EFFORT", name="Effort", description="Gives everything in every practice and every game."),
        ValueResponse(code="GOOD_AIM", name="Good aim", description="Lands the shot that decides the round."),
    )


def test_catalog_internal_client_lets_a_group_the_catalogue_does_not_have_fail_the_values_call() -> None:
    port = ListAssignableValuesPortStub(failure=NotInCatalogError("category WORK has no kind 'SPORTS_TEAM'"))

    with pytest.raises(NotInCatalogError, match=r"^category WORK has no kind 'SPORTS_TEAM'$"):
        _create_client(list_assignable_values_port=port).list_assignable_values("WORK", "SPORTS_TEAM", "FREE")


def test_catalog_internal_client_asks_the_port_for_the_plan_of_the_code() -> None:
    port = GetPlanPortStub()

    _create_client(get_plan_port=port).get_entitlements("FREE")

    assert port.received == [GetPlanInputValue(code="FREE")]


def test_catalog_internal_client_answers_the_entitlements_of_the_plan() -> None:
    entitlements = _create_client().get_entitlements("FREE")

    assert entitlements == EntitlementsResponse(max_people=25, kudos_cap=20, max_values=8, team_values=True, max_teams=3, max_free_organizations=2)


def test_catalog_internal_client_lets_a_plan_the_catalogue_does_not_have_fail_the_entitlements_call() -> None:
    port = GetPlanPortStub(failure=NotInCatalogError("the catalogue has no plan 'PREMIUM'"))

    with pytest.raises(NotInCatalogError, match=r"^the catalogue has no plan 'PREMIUM'$"):
        _create_client(get_plan_port=port).get_entitlements("PREMIUM")
