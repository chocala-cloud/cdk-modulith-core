from dataclasses import replace

import pytest

from modulith_core.organizations.domain.model.errors import (
    InvalidSlugError,
    OrganizationLimitReachedError,
    PersonNotFoundError,
    SlugReservedError,
    SlugTakenError,
)
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.usecase.create_organization_use_case import CreateOrganizationUseCase
from tests.support.factory.organizations import (
    TEST_CORRELATION_ID,
    TEST_IDENTITY_ID,
    TEST_ORGANIZATION,
    TEST_OTHER_PERSON_ID,
    create_organization_input_value,
    unsaved,
    without_members,
)
from tests.support.organizations.stubs import OrganizationRepositoryStub, PersonClientStub

pytestmark = pytest.mark.unit

_SOMEONE_ELSES = replace(TEST_ORGANIZATION, created_by_person_id=TEST_OTHER_PERSON_ID, members=())


def test_create_organization_hands_the_repository_the_organization_with_its_creator_as_its_admin() -> None:
    repository = OrganizationRepositoryStub()

    CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub()).handle(
        create_organization_input_value(TEST_ORGANIZATION)
    )

    assert repository.created == [unsaved(TEST_ORGANIZATION)]
    assert repository.correlation_ids == [TEST_CORRELATION_ID]


def test_create_organization_returns_what_the_repository_stored() -> None:
    repository = OrganizationRepositoryStub()

    created = CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub()).handle(
        create_organization_input_value(TEST_ORGANIZATION)
    )

    assert created == TEST_ORGANIZATION


def test_create_organization_reads_the_creator_by_their_identity() -> None:
    person_client = PersonClientStub()

    CreateOrganizationUseCase(organization_repository=OrganizationRepositoryStub(), person_client=person_client).handle(
        create_organization_input_value(TEST_ORGANIZATION)
    )

    assert person_client.received == [TEST_IDENTITY_ID]


def test_create_organization_with_an_invalid_slug_raises_before_reading_the_person() -> None:
    person_client = PersonClientStub()
    input_value = replace(create_organization_input_value(TEST_ORGANIZATION), slug="Los Pinos")

    with pytest.raises(InvalidSlugError, match=r"^slug 'Los Pinos' breaks the slug rules$"):
        CreateOrganizationUseCase(organization_repository=OrganizationRepositoryStub(), person_client=person_client).handle(input_value)

    assert person_client.received == []


def test_create_organization_with_a_reserved_slug_raises_before_reading_the_person() -> None:
    person_client = PersonClientStub()
    input_value = replace(create_organization_input_value(TEST_ORGANIZATION), slug="admin")

    with pytest.raises(SlugReservedError, match=r"^slug 'admin' is reserved$"):
        CreateOrganizationUseCase(organization_repository=OrganizationRepositoryStub(), person_client=person_client).handle(input_value)

    assert person_client.received == []


def test_create_organization_without_a_person_raises_and_creates_nothing() -> None:
    repository = OrganizationRepositoryStub()

    with pytest.raises(PersonNotFoundError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' has no person$"):
        CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub(person=None)).handle(
            create_organization_input_value(TEST_ORGANIZATION)
        )

    assert repository.created == []


def test_create_organization_of_a_slug_the_creator_holds_returns_the_stored_organization() -> None:
    repository = OrganizationRepositoryStub(stored=[TEST_ORGANIZATION])

    returned = CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub()).handle(
        create_organization_input_value(TEST_ORGANIZATION)
    )

    assert returned == without_members(TEST_ORGANIZATION)
    assert repository.stored == [TEST_ORGANIZATION]


def test_create_organization_of_someone_elses_slug_raises_taken_with_the_free_candidates() -> None:
    repository = OrganizationRepositoryStub(stored=[_SOMEONE_ELSES, replace(_SOMEONE_ELSES, slug=Slug("los-pinos-padel-3"))])

    with pytest.raises(SlugTakenError, match=r"^slug 'los-pinos-padel' is taken$") as error:
        CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub()).handle(
            create_organization_input_value(TEST_ORGANIZATION)
        )

    assert error.value.suggestions == ("los-pinos-padel-2", "los-pinos-padel-4", "los-pinos-padel-5")


def test_create_organization_over_the_free_limit_raises_limit_reached() -> None:
    repository = OrganizationRepositoryStub(limit_reached=True)

    with pytest.raises(OrganizationLimitReachedError, match=r"^subscriber '01JC5Z8Y6QXD2PHWEXH1FBKA6G' already holds all its free organizations$"):
        CreateOrganizationUseCase(organization_repository=repository, person_client=PersonClientStub()).handle(
            create_organization_input_value(TEST_ORGANIZATION)
        )

    assert repository.stored == []
