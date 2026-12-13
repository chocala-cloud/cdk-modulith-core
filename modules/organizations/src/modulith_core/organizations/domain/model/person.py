from dataclasses import dataclass
from typing import NewType

PersonId = NewType("PersonId", str)
IdentityId = NewType("IdentityId", str)


@dataclass(frozen=True, slots=True, kw_only=True)
class Person:
    id: PersonId
    first_name: str
    last_name: str | None = None
    email: str

    @property
    def full_name(self) -> str:
        if self.last_name is None:
            return self.first_name
        return f"{self.first_name} {self.last_name}"
