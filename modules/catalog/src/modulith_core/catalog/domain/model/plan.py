from dataclasses import dataclass
from enum import StrEnum


class PlanCode(StrEnum):
    FREE = "FREE"


@dataclass(frozen=True, slots=True, kw_only=True)
class Entitlements:
    max_people: int
    kudos_cap: int
    max_values: int
    team_values: bool
    max_teams: int
    max_free_organizations: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Plan:
    code: PlanCode
    name: str
    entitlements: Entitlements
