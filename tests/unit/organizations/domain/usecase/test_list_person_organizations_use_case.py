import pytest

from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import ListPersonOrganizationsInputValue
from modulith_core.organizations.domain.usecase.list_person_organizations_use_case import ListPersonOrganizationsUseCase
from tests.support.factory.organizations import TEST_ORGANIZATION, TEST_PERSON_ID, without_members
from tests.support.organizations.stubs import OrganizationRepositoryStub

pytestmark = pytest.mark.unit


def test_list_person_organizations_asks_the_repository_for_the_persons_organizations() -> None:
    repository = OrganizationRepositoryStub()

    ListPersonOrganizationsUseCase(organization_repository=repository).handle(ListPersonOrganizationsInputValue(person_id=TEST_PERSON_ID))

    assert repository.asked_person_ids == [TEST_PERSON_ID]


def test_list_person_organizations_returns_what_the_repository_found() -> None:
    repository = OrganizationRepositoryStub(stored=[TEST_ORGANIZATION])

    organizations = ListPersonOrganizationsUseCase(organization_repository=repository).handle(
        ListPersonOrganizationsInputValue(person_id=TEST_PERSON_ID)
    )

    assert organizations == (without_members(TEST_ORGANIZATION),)
