from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType

PersonId = NewType("PersonId", str)
IdentityId = NewType("IdentityId", str)


class PersonStatus(StrEnum):
    ACTIVE = "active"


@dataclass(frozen=True, slots=True)
class Person:
    person_id: PersonId
    identity_id: IdentityId
    name: str
    email: str
    status: PersonStatus
    created_at: datetime
    updated_at: datetime
