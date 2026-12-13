from dataclasses import dataclass, field

from modulith_core.catalog.domain.model.category import Category
from modulith_core.catalog.domain.model.plan import Plan
from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.port.inbound.get_plan_port import GetPlanInputValue, GetPlanPort
from modulith_core.catalog.domain.port.inbound.list_assignable_values_port import ListAssignableValuesInputValue, ListAssignableValuesPort
from modulith_core.catalog.domain.port.inbound.list_categories_port import ListCategoriesPort
from modulith_core.catalog.domain.port.inbound.list_plans_port import ListPlansPort
from modulith_core.catalog.domain.port.inbound.list_values_port import ListValuesPort
from tests.support.factory.catalog import TEST_CATEGORY, TEST_CATEGORY_VALUE, TEST_KIND_VALUE, TEST_PLAN


@dataclass
class ListCategoriesPortStub(ListCategoriesPort):
    categories: tuple[Category, ...] = (TEST_CATEGORY,)
    calls: int = 0

    def handle(self) -> tuple[Category, ...]:
        self.calls += 1
        return self.categories


@dataclass
class ListValuesPortStub(ListValuesPort):
    values: tuple[Value, ...] = (TEST_CATEGORY_VALUE, TEST_KIND_VALUE)
    calls: int = 0

    def handle(self) -> tuple[Value, ...]:
        self.calls += 1
        return self.values


@dataclass
class ListPlansPortStub(ListPlansPort):
    plans: tuple[Plan, ...] = (TEST_PLAN,)
    calls: int = 0

    def handle(self) -> tuple[Plan, ...]:
        self.calls += 1
        return self.plans


@dataclass
class ListAssignableValuesPortStub(ListAssignableValuesPort):
    values: tuple[Value, ...] = (TEST_CATEGORY_VALUE, TEST_KIND_VALUE)
    failure: Exception | None = None
    received: list[ListAssignableValuesInputValue] = field(default_factory=list)

    def handle(self, list_assignable_values_input_value: ListAssignableValuesInputValue) -> tuple[Value, ...]:
        self.received.append(list_assignable_values_input_value)
        if self.failure is not None:
            raise self.failure
        return self.values


@dataclass
class GetPlanPortStub(GetPlanPort):
    plan: Plan = TEST_PLAN
    failure: Exception | None = None
    received: list[GetPlanInputValue] = field(default_factory=list)

    def handle(self, get_plan_input_value: GetPlanInputValue) -> Plan:
        self.received.append(get_plan_input_value)
        if self.failure is not None:
            raise self.failure
        return self.plan
