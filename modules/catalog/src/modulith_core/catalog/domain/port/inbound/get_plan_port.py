from dataclasses import dataclass
from typing import Protocol

from modulith_core.catalog.domain.model.plan import Plan


@dataclass(frozen=True, slots=True, kw_only=True)
class GetPlanInputValue:
    code: str


class GetPlanPort(Protocol):
    def handle(self, get_plan_input_value: GetPlanInputValue) -> Plan:
        """Returns the plan of the code. Raises NotInCatalogError when the catalogue has no such plan."""
        ...
