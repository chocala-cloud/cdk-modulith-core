from dataclasses import dataclass

from modulith_core.catalog.domain.model.catalog import PLANS
from modulith_core.catalog.domain.model.plan import Plan
from modulith_core.catalog.domain.port.inbound.list_plans_port import ListPlansPort


@dataclass(frozen=True, slots=True)
class ListPlansUseCase(ListPlansPort):
    def handle(self) -> tuple[Plan, ...]:
        return PLANS
