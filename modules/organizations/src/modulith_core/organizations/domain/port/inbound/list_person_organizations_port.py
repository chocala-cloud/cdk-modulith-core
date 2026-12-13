from dataclasses import dataclass
from typing import Protocol

from modulith_core.organizations.domain.model.organization import Organization
from modulith_core.organizations.domain.model.person import PersonId


@dataclass(frozen=True, slots=True, kw_only=True)
class ListPersonOrganizationsInputValue:
    person_id: PersonId


class ListPersonOrganizationsPort(Protocol):
    def handle(self, list_person_organizations_input_value: ListPersonOrganizationsInputValue) -> tuple[Organization, ...]:
        """Returns the organizations where the person is an active member, oldest first, without their members."""
        ...
