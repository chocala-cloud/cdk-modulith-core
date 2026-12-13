from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from botocore.exceptions import ClientError
from ulid import ULID

from modulith_core.organizations.adapter.outbound.dynamodb.dynamodb_organization_repository import DynamoDbOrganizationRepository
from modulith_core.organizations.domain.model.errors import OrganizationLimitReachedError, SlugTakenError
from modulith_core.organizations.domain.model.organization import (
    Company,
    CompanySize,
    CompanyTeam,
    EsportsTeam,
    FriendsFamily,
    GroupKind,
    Organization,
    OrganizationId,
    Other,
    SchoolClass,
    SportsTeam,
    Students,
    Volunteers,
)
from modulith_core.organizations.domain.model.person import PersonId
from modulith_core.organizations.domain.model.slug import Slug
from modulith_core.organizations.domain.model.subscriber import SubscriberId
from tests.support.aws import create_dynamodb_resource
from tests.support.containers import DynamoDbLocal, TableName, WireMock
from tests.support.factory.organizations import (
    TEST_CORRELATION_ID,
    TEST_NOW,
    TEST_ORG_ID,
    TEST_ORGANIZATION,
    TEST_OTHER_PERSON_ID,
    TEST_PERSON_ID,
    TEST_SLUG,
    unsaved,
    without_members,
)
from tests.support.fixtures import load_json

pytestmark = pytest.mark.integration

_LA_CANTERA = Organization(
    id=OrganizationId("01JF9A2B3C4D5E6F7G8H9J0K1M"),
    slug=Slug("la-cantera"),
    name="La Cantera",
    kind=Students(school="IES La Cantera"),
    time_zone="Europe/Madrid",
    created_by_person_id=TEST_OTHER_PERSON_ID,
    subscriber_id=SubscriberId(TEST_OTHER_PERSON_ID),
    created_at=TEST_NOW,
)
_KINDS_WITH_EVERY_DETAIL: list[GroupKind] = [
    Company(company="Ávila Labs", size=CompanySize.FROM_11_TO_50),
    CompanyTeam(company="Ávila Labs"),
    SportsTeam(sport="Pádel"),
    EsportsTeam(game="Rocket League"),
    Students(school="IES La Cantera"),
    SchoolClass(course="2º de Bachillerato"),
    Volunteers(cause="Banco de alimentos"),
    FriendsFamily(),
    Other(description="Leemos un libro al mes"),
]
_KINDS_WITHOUT_DETAILS: list[GroupKind] = [Company(), CompanyTeam(), SportsTeam(), EsportsTeam(), Students(), SchoolClass(), Volunteers(), Other()]


@pytest.fixture
def repository(dynamodb: DynamoDbLocal) -> DynamoDbOrganizationRepository:
    return _build_repository(dynamodb, clock=lambda: TEST_NOW, new_id=lambda: TEST_ORG_ID)


_TRANSACT_WRITE_ITEMS = {"method": "POST", "url": "/", "headers": {"X-Amz-Target": {"equalTo": "DynamoDB_20120810.TransactWriteItems"}}}


@pytest.fixture
def waits() -> list[float]:
    return []


@pytest.fixture
def repository_on_wiremock(wiremock: WireMock, waits: list[float]) -> DynamoDbOrganizationRepository:
    # DynamoDB Local runs one transaction at a time: only a stubbed endpoint answers a TransactionConflict
    dynamodb = create_dynamodb_resource(wiremock.endpoint)
    return DynamoDbOrganizationRepository(
        organizations=dynamodb.Table("organizations"),
        organization_slugs=dynamodb.Table("organization-slugs"),
        members=dynamodb.Table("members"),
        subscriber_counters=dynamodb.Table("subscriber-counters"),
        clock=lambda: TEST_NOW,
        new_id=lambda: TEST_ORG_ID,
        sleep=waits.append,
    )


def _build_repository(dynamodb: DynamoDbLocal, **overrides: Any) -> DynamoDbOrganizationRepository:
    return DynamoDbOrganizationRepository(
        organizations=dynamodb.table("organizations"),
        organization_slugs=dynamodb.table("organization-slugs"),
        members=dynamodb.table("members"),
        subscriber_counters=dynamodb.table("subscriber-counters"),
        **overrides,
    )


def _create(repository: DynamoDbOrganizationRepository, organization: Organization = TEST_ORGANIZATION) -> Organization:
    return repository.create(unsaved(organization), correlation_id=TEST_CORRELATION_ID)


def _get_item(dynamodb: DynamoDbLocal, table: TableName, key: dict[str, str]) -> dict[str, Any]:
    item: dict[str, Any] = dynamodb.table(table).get_item(Key=key)["Item"]
    return item


def _scan(dynamodb: DynamoDbLocal, table: TableName) -> list[dict[str, Any]]:
    return list(dynamodb.table(table).scan()["Items"])


def _load_item(table: TableName, file: str) -> dict[str, Any]:
    item: dict[str, Any] = load_json("integration", "dynamodb", table, file)[0]
    return item


def test_create_returns_the_organization_with_its_id_its_creation_time_and_its_joined_members(repository: DynamoDbOrganizationRepository) -> None:
    created = _create(repository)

    assert created == TEST_ORGANIZATION


def test_create_writes_the_organization_counted_as_free(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal) -> None:
    _create(repository)

    assert _get_item(dynamodb, "organizations", {"orgId": TEST_ORG_ID}) == _load_item("organizations", "los_pinos_padel.json")


def test_create_takes_the_slug(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal) -> None:
    _create(repository)

    assert _get_item(dynamodb, "organization-slugs", {"slug": TEST_SLUG}) == _load_item("organization-slugs", "los_pinos_padel.json")


def test_create_writes_the_creator_as_admin_keyed_by_their_person_and_nothing_else_of_them(
    repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal
) -> None:
    _create(repository)

    member = _get_item(dynamodb, "members", {"orgId": TEST_ORG_ID, "personId": TEST_PERSON_ID})
    assert member == _load_item("members", "ana_admin_of_los_pinos_padel.json")


def test_create_counts_the_organization_on_its_subscriber(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal) -> None:
    _create(repository)

    counter = _get_item(dynamodb, "subscriber-counters", {"subscriberId": TEST_PERSON_ID})
    assert counter == _load_item("subscriber-counters", "ana_holds_one.json")


@pytest.mark.dynamodb_items("organization-slugs", "los_pinos_padel.json")
def test_create_of_a_taken_slug_raises_taken_and_writes_nothing(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal) -> None:
    with pytest.raises(SlugTakenError, match=r"^slug 'los-pinos-padel' is taken$"):
        _create(repository)

    assert _scan(dynamodb, "organizations") == []
    assert _scan(dynamodb, "members") == []
    assert _scan(dynamodb, "subscriber-counters") == []


@pytest.mark.parametrize(
    "counter",
    [
        pytest.param("ana_holds_one.json", marks=pytest.mark.dynamodb_items("subscriber-counters", "ana_holds_one.json"), id="no-limit-yet"),
        pytest.param(
            "ana_holds_one_of_one.json", marks=pytest.mark.dynamodb_items("subscriber-counters", "ana_holds_one_of_one.json"), id="limit-of-one"
        ),
    ],
)
def test_create_over_the_free_limit_raises_limit_reached_and_writes_nothing(
    repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal, counter: str
) -> None:
    with pytest.raises(OrganizationLimitReachedError, match=r"^subscriber '01JC5Z8Y6QXD2PHWEXH1FBKA6G' already holds all its free organizations$"):
        _create(repository)

    assert _scan(dynamodb, "organizations") == []
    assert _scan(dynamodb, "organization-slugs") == []


@pytest.mark.parametrize(
    "count",
    [
        pytest.param(2, marks=pytest.mark.dynamodb_items("subscriber-counters", "ana_holds_one_of_two.json"), id="limit-of-two"),
        pytest.param(1, marks=pytest.mark.dynamodb_items("subscriber-counters", "ana_holds_none_of_one.json"), id="free-group-gone-paid"),
    ],
)
def test_create_under_the_free_limit_counts_one_more(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal, count: int) -> None:
    _create(repository)

    assert _get_item(dynamodb, "subscriber-counters", {"subscriberId": TEST_PERSON_ID})["freeOrganizationsCount"] == count


@pytest.mark.parametrize(
    "kind",
    _KINDS_WITH_EVERY_DETAIL + _KINDS_WITHOUT_DETAILS,
    ids=[f"{kind.NAME}-told" for kind in _KINDS_WITH_EVERY_DETAIL] + [f"{kind.NAME}-untold" for kind in _KINDS_WITHOUT_DETAILS],
)
def test_create_stores_every_kind_and_reads_it_back(repository: DynamoDbOrganizationRepository, kind: GroupKind) -> None:
    organization = replace(TEST_ORGANIZATION, kind=kind)
    _create(repository, organization)

    found = repository.find_by_slug(TEST_SLUG)

    assert found == without_members(organization)


@pytest.mark.parametrize("kind", _KINDS_WITHOUT_DETAILS, ids=lambda kind: kind.NAME)
def test_create_stores_no_detail_the_kind_was_not_told(repository: DynamoDbOrganizationRepository, dynamodb: DynamoDbLocal, kind: GroupKind) -> None:
    _create(repository, replace(TEST_ORGANIZATION, kind=kind))

    assert _get_item(dynamodb, "organizations", {"orgId": TEST_ORG_ID})["kindDetails"] == {}


def test_create_gives_a_new_ulid_and_the_current_utc_time_by_default(dynamodb: DynamoDbLocal) -> None:
    before = datetime.now(UTC)

    created = _create(_build_repository(dynamodb))

    assert created.id is not None
    assert str(ULID.from_str(created.id)) == created.id
    assert created.created_at is not None
    assert before <= created.created_at <= datetime.now(UTC)


@pytest.mark.wiremock_stubs("dynamodb/transact_write_items_conflict_then_success.json")
def test_create_writes_again_after_a_conflicting_transaction(
    repository_on_wiremock: DynamoDbOrganizationRepository, wiremock: WireMock, waits: list[float]
) -> None:
    created = _create(repository_on_wiremock)

    assert created == TEST_ORGANIZATION
    assert wiremock.count_requests(_TRANSACT_WRITE_ITEMS) == 2
    assert waits == [0.05]


@pytest.mark.wiremock_stubs("dynamodb/transact_write_items_conflict_then_slug_taken.json")
def test_create_raises_taken_when_the_conflicting_transaction_took_the_slug(
    repository_on_wiremock: DynamoDbOrganizationRepository, wiremock: WireMock, waits: list[float]
) -> None:
    with pytest.raises(SlugTakenError, match=r"^slug 'los-pinos-padel' is taken$"):
        _create(repository_on_wiremock)

    assert wiremock.count_requests(_TRANSACT_WRITE_ITEMS) == 2
    assert waits == [0.05]


@pytest.mark.wiremock_stubs("dynamodb/transact_write_items_conflict_every_time.json")
def test_create_gives_up_after_three_conflicting_attempts(
    repository_on_wiremock: DynamoDbOrganizationRepository, wiremock: WireMock, waits: list[float]
) -> None:
    with pytest.raises(ClientError, match=r"\(TransactionCanceledException\) when calling the TransactWriteItems operation"):
        _create(repository_on_wiremock)

    assert wiremock.count_requests(_TRANSACT_WRITE_ITEMS) == 3
    assert waits == [0.05, 0.1]


@pytest.mark.dynamodb_items("organizations", "los_pinos_padel.json")
@pytest.mark.dynamodb_items("organization-slugs", "los_pinos_padel.json")
def test_find_by_slug_returns_the_organization_that_holds_it_without_its_members(repository: DynamoDbOrganizationRepository) -> None:
    found = repository.find_by_slug(TEST_SLUG)

    assert found == without_members(TEST_ORGANIZATION)


def test_find_by_slug_no_organization_holds_returns_none(repository: DynamoDbOrganizationRepository) -> None:
    assert repository.find_by_slug(TEST_SLUG) is None


@pytest.mark.dynamodb_items("organization-slugs", "los_pinos_padel.json")
def test_find_by_slug_held_for_an_organization_not_stored_returns_none(repository: DynamoDbOrganizationRepository) -> None:
    assert repository.find_by_slug(TEST_SLUG) is None


@pytest.mark.dynamodb_items("organizations", "los_pinos_padel.json", "la_cantera_and_club_de_lectura.json")
@pytest.mark.dynamodb_items("organization-slugs", "los_pinos_padel.json", "la_cantera_and_club_de_lectura.json")
def test_find_by_slugs_returns_the_organizations_that_hold_them(repository: DynamoDbOrganizationRepository) -> None:
    found = repository.find_by_slugs((TEST_SLUG, Slug("la-cantera"), Slug("los-pinos-padel-2")))

    assert sorted(found, key=lambda organization: organization.slug) == [_LA_CANTERA, without_members(TEST_ORGANIZATION)]


def test_find_by_slugs_no_organization_holds_returns_none(repository: DynamoDbOrganizationRepository) -> None:
    assert repository.find_by_slugs((TEST_SLUG, Slug("la-cantera"))) == ()


@pytest.mark.dynamodb_items("organizations", "los_pinos_padel.json", "la_cantera_and_club_de_lectura.json")
@pytest.mark.dynamodb_items("members", "ana_in_three_organizations.json")
def test_find_by_person_returns_the_organizations_where_they_are_active_oldest_first(repository: DynamoDbOrganizationRepository) -> None:
    found = repository.find_by_person(TEST_PERSON_ID)

    assert found == (without_members(TEST_ORGANIZATION), _LA_CANTERA)


@pytest.mark.dynamodb_items("organizations", "los_pinos_padel.json")
@pytest.mark.dynamodb_items("members", "ana_admin_of_los_pinos_padel.json")
def test_find_by_person_without_organizations_returns_none(repository: DynamoDbOrganizationRepository) -> None:
    assert repository.find_by_person(PersonId(TEST_OTHER_PERSON_ID)) == ()
