from dataclasses import dataclass

from modulith_core.catalog.domain.model.catalog import VALUES
from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.port.inbound.list_values_port import ListValuesPort


@dataclass(frozen=True, slots=True)
class ListValuesUseCase(ListValuesPort):
    def handle(self) -> tuple[Value, ...]:
        return VALUES
