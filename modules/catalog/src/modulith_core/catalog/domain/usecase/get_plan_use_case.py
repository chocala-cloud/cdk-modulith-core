from dataclasses import dataclass

from modulith_core.catalog.domain.model.catalog import find_plan
from modulith_core.catalog.domain.model.errors import NotInCatalogError
from modulith_core.catalog.domain.model.plan import Plan
from modulith_core.catalog.domain.port.inbound.get_plan_port import GetPlanInputValue, GetPlanPort


@dataclass(frozen=True, slots=True)
class GetPlanUseCase(GetPlanPort):
    def handle(self, get_plan_input_value: GetPlanInputValue) -> Plan:
        plan = find_plan(get_plan_input_value.code)
        if plan is None:
            raise NotInCatalogError(f"the catalogue has no plan {get_plan_input_value.code!r}")
        return plan
