from dataclasses import dataclass

from modulith_core.organizations.domain.model.organization import Organization
from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import (
    ListPersonOrganizationsInputValue,
    ListPersonOrganizationsPort,
)
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository


@dataclass(frozen=True, slots=True)
class ListPersonOrganizationsUseCase(ListPersonOrganizationsPort):
    organization_repository: OrganizationRepository

    def handle(self, list_person_organizations_input_value: ListPersonOrganizationsInputValue) -> tuple[Organization, ...]:
        return self.organization_repository.find_by_person(list_person_organizations_input_value.person_id)
