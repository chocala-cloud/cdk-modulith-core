from dataclasses import dataclass

from modulith_core.catalog.domain.model.plan import Entitlements
from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.port.inbound.get_plan_port import GetPlanInputValue, GetPlanPort
from modulith_core.catalog.domain.port.inbound.list_assignable_values_port import ListAssignableValuesInputValue, ListAssignableValuesPort


@dataclass(frozen=True, slots=True)
class ValueResponse:
    code: str
    name: str
    description: str


@dataclass(frozen=True, slots=True)
class EntitlementsResponse:
    max_people: int
    kudos_cap: int
    max_values: int
    team_values: bool
    max_teams: int
    max_free_organizations: int


@dataclass(frozen=True, slots=True)
class CatalogInternalClient:
    list_assignable_values_port: ListAssignableValuesPort
    get_plan_port: GetPlanPort

    def list_assignable_values(self, category: str, kind: str, plan: str) -> tuple[ValueResponse, ...]:
        values = self.list_assignable_values_port.handle(ListAssignableValuesInputValue(category=category, kind=kind, plan=plan))
        return tuple(_to_value_response(value) for value in values)

    def get_entitlements(self, plan: str) -> EntitlementsResponse:
        found = self.get_plan_port.handle(GetPlanInputValue(code=plan))
        return _to_entitlements_response(found.entitlements)


def _to_value_response(value: Value) -> ValueResponse:
    return ValueResponse(code=value.code, name=value.name, description=value.description)


def _to_entitlements_response(entitlements: Entitlements) -> EntitlementsResponse:
    return EntitlementsResponse(
        max_people=entitlements.max_people,
        kudos_cap=entitlements.kudos_cap,
        max_values=entitlements.max_values,
        team_values=entitlements.team_values,
        max_teams=entitlements.max_teams,
        max_free_organizations=entitlements.max_free_organizations,
    )
