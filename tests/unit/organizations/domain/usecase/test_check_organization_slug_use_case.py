from dataclasses import replace

import pytest

from modulith_core.organizations.domain.model.errors import InvalidSlugError
from modulith_core.organizations.domain.model.slug import Slug, SlugStatus
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import (
    CheckOrganizationSlugInputValue,
    CheckOrganizationSlugOutputValue,
)
from modulith_core.organizations.domain.usecase.check_organization_slug_use_case import CheckOrganizationSlugUseCase
from tests.support.factory.organizations import TEST_ORGANIZATION
from tests.support.organizations.stubs import OrganizationRepositoryStub

pytestmark = pytest.mark.unit


def test_check_organization_slug_that_breaks_the_rules_raises_invalid() -> None:
    with pytest.raises(InvalidSlugError, match=r"^slug 'Los Pinos' breaks the slug rules$"):
        CheckOrganizationSlugUseCase(organization_repository=OrganizationRepositoryStub()).handle(CheckOrganizationSlugInputValue(slug="Los Pinos"))


def test_check_organization_slug_reserved_answers_reserved_without_reading_the_slugs() -> None:
    repository = OrganizationRepositoryStub()

    checked = CheckOrganizationSlugUseCase(organization_repository=repository).handle(CheckOrganizationSlugInputValue(slug="admin"))

    assert checked == CheckOrganizationSlugOutputValue(slug=Slug("admin"), status=SlugStatus.RESERVED)
    assert repository.asked_slugs == []


def test_check_organization_slug_reads_the_slug_and_its_candidates_at_once() -> None:
    repository = OrganizationRepositoryStub()

    CheckOrganizationSlugUseCase(organization_repository=repository).handle(CheckOrganizationSlugInputValue(slug="los-pinos"))

    assert repository.asked_slugs == [("los-pinos", "los-pinos-2", "los-pinos-3", "los-pinos-4", "los-pinos-5", "los-pinos-6", "los-pinos-7")]


def test_check_organization_slug_no_organization_holds_answers_available() -> None:
    checked = CheckOrganizationSlugUseCase(organization_repository=OrganizationRepositoryStub()).handle(
        CheckOrganizationSlugInputValue(slug="los-pinos-padel")
    )

    assert checked == CheckOrganizationSlugOutputValue(slug=Slug("los-pinos-padel"), status=SlugStatus.AVAILABLE)


def test_check_organization_slug_an_organization_holds_answers_taken_with_the_free_candidates() -> None:
    repository = OrganizationRepositoryStub(stored=[TEST_ORGANIZATION, replace(TEST_ORGANIZATION, slug=Slug("los-pinos-padel-2"))])

    checked = CheckOrganizationSlugUseCase(organization_repository=repository).handle(CheckOrganizationSlugInputValue(slug="los-pinos-padel"))

    assert checked == CheckOrganizationSlugOutputValue(
        slug=Slug("los-pinos-padel"),
        status=SlugStatus.TAKEN,
        suggestions=(Slug("los-pinos-padel-3"), Slug("los-pinos-padel-4"), Slug("los-pinos-padel-5")),
    )
