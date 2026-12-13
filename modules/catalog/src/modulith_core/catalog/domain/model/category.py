from dataclasses import dataclass
from enum import StrEnum


class CategoryCode(StrEnum):
    WORK = "WORK"
    SPORTS = "SPORTS"
    EDUCATION = "EDUCATION"
    COMMUNITY = "COMMUNITY"


class KindCode(StrEnum):
    COMPANY = "COMPANY"
    COMPANY_TEAM = "COMPANY_TEAM"
    SPORTS_TEAM = "SPORTS_TEAM"
    ESPORTS_TEAM = "ESPORTS_TEAM"
    STUDENTS = "STUDENTS"
    CLASS = "CLASS"
    VOLUNTEERS = "VOLUNTEERS"
    FRIENDS_FAMILY = "FRIENDS_FAMILY"
    OTHER = "OTHER"


@dataclass(frozen=True, slots=True, kw_only=True)
class Kind:
    code: KindCode
    name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Category:
    code: CategoryCode
    name: str
    kinds: tuple[Kind, ...]

    def find_kind(self, code: str) -> Kind | None:
        return next((kind for kind in self.kinds if kind.code == code), None)
