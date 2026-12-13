from dataclasses import dataclass
from typing import Protocol

from modulith_core.catalog.domain.model.value import Value


@dataclass(frozen=True, slots=True, kw_only=True)
class ListAssignableValuesInputValue:
    category: str
    kind: str
    plan: str


class ListAssignableValuesPort(Protocol):
    def handle(self, list_assignable_values_input_value: ListAssignableValuesInputValue) -> tuple[Value, ...]:
        """Returns the values a group of the category and kind can be assigned on the plan, in catalogue order. Raises
        NotInCatalogError when the catalogue has no such category or plan, or the kind is not of the category."""
        ...
