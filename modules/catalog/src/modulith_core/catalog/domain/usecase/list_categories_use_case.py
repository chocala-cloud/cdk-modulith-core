from dataclasses import dataclass

from modulith_core.catalog.domain.model.catalog import CATEGORIES
from modulith_core.catalog.domain.model.category import Category
from modulith_core.catalog.domain.port.inbound.list_categories_port import ListCategoriesPort


@dataclass(frozen=True, slots=True)
class ListCategoriesUseCase(ListCategoriesPort):
    def handle(self) -> tuple[Category, ...]:
        return CATEGORIES
