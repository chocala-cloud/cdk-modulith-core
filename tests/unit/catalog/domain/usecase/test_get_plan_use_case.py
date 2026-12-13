import pytest

from modulith_core.catalog.domain.model.errors import NotInCatalogError
from modulith_core.catalog.domain.model.plan import Entitlements, Plan, PlanCode
from modulith_core.catalog.domain.port.inbound.get_plan_port import GetPlanInputValue
from modulith_core.catalog.domain.usecase.get_plan_use_case import GetPlanUseCase

pytestmark = pytest.mark.unit


def test_get_plan_returns_the_free_plan_with_its_entitlements() -> None:
    plan = GetPlanUseCase().handle(GetPlanInputValue(code="FREE"))

    assert plan == Plan(
        code=PlanCode.FREE,
        name="Free",
        entitlements=Entitlements(max_people=5, kudos_cap=10, max_values=5, team_values=False, max_teams=1, max_free_organizations=1),
    )


def test_get_plan_rejects_a_plan_the_catalogue_does_not_have() -> None:
    with pytest.raises(NotInCatalogError, match=r"^the catalogue has no plan 'PREMIUM'$"):
        GetPlanUseCase().handle(GetPlanInputValue(code="PREMIUM"))
