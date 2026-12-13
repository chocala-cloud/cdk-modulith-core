from enum import StrEnum
from typing import NewType

Slug = NewType("Slug", str)


class SlugStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    RESERVED = "RESERVED"
    TAKEN = "TAKEN"
    RETIRED = "RETIRED"
