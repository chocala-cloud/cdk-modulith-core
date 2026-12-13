from typing import Protocol

from modulith_core.catalog.domain.model.value import Value


class ListValuesPort(Protocol):
    def handle(self) -> tuple[Value, ...]:
        """Returns every value of the catalogue, with the categories, kinds and plans it can be assigned to."""
        ...
