from dataclasses import dataclass

from modulith_core.catalog.domain.model.catalog import VALUES, find_category, find_plan
from modulith_core.catalog.domain.model.errors import NotInCatalogError
from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.port.inbound.list_assignable_values_port import ListAssignableValuesInputValue, ListAssignableValuesPort


@dataclass(frozen=True, slots=True)
class ListAssignableValuesUseCase(ListAssignableValuesPort):
    def handle(self, list_assignable_values_input_value: ListAssignableValuesInputValue) -> tuple[Value, ...]:
        input_value = list_assignable_values_input_value
        category = find_category(input_value.category)
        if category is None:
            raise NotInCatalogError(f"the catalogue has no category {input_value.category!r}")
        kind = category.find_kind(input_value.kind)
        if kind is None:
            raise NotInCatalogError(f"category {category.code!s} has no kind {input_value.kind!r}")
        plan = find_plan(input_value.plan)
        if plan is None:
            raise NotInCatalogError(f"the catalogue has no plan {input_value.plan!r}")

        return tuple(value for value in VALUES if value.is_assignable_to(category.code, kind.code, plan.code))
