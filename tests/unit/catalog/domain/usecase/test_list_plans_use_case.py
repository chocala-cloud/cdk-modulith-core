import pytest

from modulith_core.catalog.domain.model.plan import Entitlements, Plan, PlanCode
from modulith_core.catalog.domain.usecase.list_plans_use_case import ListPlansUseCase

pytestmark = pytest.mark.unit


def test_list_plans_returns_only_the_free_plan_with_its_entitlements() -> None:
    plans = ListPlansUseCase().handle()

    assert plans == (
        Plan(
            code=PlanCode.FREE,
            name="Free",
            entitlements=Entitlements(max_people=5, kudos_cap=10, max_values=5, team_values=False, max_teams=1, max_free_organizations=1),
        ),
    )
