from typing import Protocol

from modulith_core.catalog.domain.model.plan import Plan


class ListPlansPort(Protocol):
    def handle(self) -> tuple[Plan, ...]:
        """Returns the current plans with their entitlements."""
        ...
