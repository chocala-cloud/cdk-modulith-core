from typing import Protocol

from modulith_core.catalog.domain.model.category import Category


class ListCategoriesPort(Protocol):
    def handle(self) -> tuple[Category, ...]:
        """Returns every category with its kinds, both in the order the onboarding shows them."""
        ...
