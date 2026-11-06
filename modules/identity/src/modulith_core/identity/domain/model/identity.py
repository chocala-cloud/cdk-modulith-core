from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType

IdentityId = NewType("IdentityId", str)
UserId = NewType("UserId", str)
PersonId = NewType("PersonId", str)


class IdentityStatus(StrEnum):
    ACTIVE = "active"


@dataclass(frozen=True, slots=True)
class Identity:
    identity_id: IdentityId
    user_id: UserId
    username: str
    status: IdentityStatus
    created_at: datetime
    updated_at: datetime
    person_id: PersonId | None = None
