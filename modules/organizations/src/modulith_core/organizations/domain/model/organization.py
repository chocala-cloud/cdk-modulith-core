from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import ClassVar, NewType

from modulith_core.organizations.domain.model.member import Member
from modulith_core.organizations.domain.model.person import PersonId
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import SubscriberId

OrganizationId = NewType("OrganizationId", str)


class GroupCategory(StrEnum):
    WORK = "WORK"
    SPORTS = "SPORTS"
    EDUCATION = "EDUCATION"
    COMMUNITY = "COMMUNITY"


class CompanySize(StrEnum):
    FROM_1_TO_10 = "FROM_1_TO_10"
    FROM_11_TO_50 = "FROM_11_TO_50"
    FROM_51_TO_200 = "FROM_51_TO_200"
    FROM_201_TO_1000 = "FROM_201_TO_1000"
    OVER_1000 = "OVER_1000"


@dataclass(frozen=True, slots=True, kw_only=True)
class Company:
    NAME: ClassVar[str] = "COMPANY"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.WORK
    company: str | None = None
    size: CompanySize | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class CompanyTeam:
    NAME: ClassVar[str] = "COMPANY_TEAM"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.WORK
    company: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class SportsTeam:
    NAME: ClassVar[str] = "SPORTS_TEAM"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.SPORTS
    sport: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class EsportsTeam:
    NAME: ClassVar[str] = "ESPORTS_TEAM"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.SPORTS
    game: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Students:
    NAME: ClassVar[str] = "STUDENTS"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.EDUCATION
    school: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class SchoolClass:
    NAME: ClassVar[str] = "CLASS"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.EDUCATION
    course: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Volunteers:
    NAME: ClassVar[str] = "VOLUNTEERS"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.COMMUNITY
    cause: str | None = None


@dataclass(frozen=True, slots=True)
class FriendsFamily:
    NAME: ClassVar[str] = "FRIENDS_FAMILY"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.COMMUNITY


@dataclass(frozen=True, slots=True, kw_only=True)
class Other:
    NAME: ClassVar[str] = "OTHER"
    CATEGORY: ClassVar[GroupCategory] = GroupCategory.COMMUNITY
    description: str | None = None


type GroupKind = Company | CompanyTeam | SportsTeam | EsportsTeam | Students | SchoolClass | Volunteers | FriendsFamily | Other


@dataclass(frozen=True, slots=True, kw_only=True)
class Organization:
    id: OrganizationId | None = None
    slug: Slug
    name: str
    kind: GroupKind
    time_zone: str
    created_by_person_id: PersonId
    subscriber_id: SubscriberId
    members: tuple[Member, ...] = ()
    created_at: datetime | None = None
