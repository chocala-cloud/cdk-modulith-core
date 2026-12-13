from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from modulith_core.organizations.domain.model.person import Person


class MemberRole(StrEnum):
    ORG_ADMIN = "ORG_ADMIN"
    ORG_MEMBER = "ORG_MEMBER"


class MemberStatus(StrEnum):
    ACTIVE = "ACTIVE"


class MemberScope(StrEnum):
    SELF = "SELF"
    DESCENDANTS = "DESCENDANTS"


@dataclass(frozen=True, slots=True, kw_only=True)
class Member:
    person: Person
    role: MemberRole
    scope: MemberScope
    status: MemberStatus
    joined_at: datetime | None = None
