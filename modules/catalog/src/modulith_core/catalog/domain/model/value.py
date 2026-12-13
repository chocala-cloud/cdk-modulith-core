from dataclasses import dataclass

from modulith_core.catalog.domain.model.category import CategoryCode, KindCode
from modulith_core.catalog.domain.model.plan import PlanCode


@dataclass(frozen=True, slots=True, kw_only=True)
class Value:
    code: str
    name: str
    description: str
    categories: tuple[CategoryCode, ...] = ()
    kinds: tuple[KindCode, ...] = ()
    plans: tuple[PlanCode, ...]

    def is_assignable_to(self, category: CategoryCode, kind: KindCode, plan: PlanCode) -> bool:
        is_offered_to_the_group = category in self.categories or kind in self.kinds
        return is_offered_to_the_group and plan in self.plans
