import copy
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
from modulith_core.person.domain.model.errors import PersonIdCollisionError
from modulith_core.person.domain.model.person import Address, AddressType, IdentityId, Person
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON, TEST_NOW, TEST_PERSON, unsaved
from tests.support.fixtures import load_json

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration

_WITH_A_BARE_ADDRESS = replace(TEST_MINIMAL_PERSON, addresses=(Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES"),))
_GET_ITEM_PARAMS_EVENT = "provide-client-params.dynamodb.GetItem"


@pytest.fixture
def sent_get_items(persons_table: Table) -> Iterator[list[dict[str, Any]]]:
    # The client is shared by the whole run: a hook left registered would record every later test's reads
    sent: list[dict[str, Any]] = []
    events = persons_table.meta.client.meta.events

    def record(params: dict[str, Any], **_: Any) -> None:
        sent.append(copy.deepcopy(params))

    events.register(_GET_ITEM_PARAMS_EVENT, record, unique_id="sent-get-items")
    yield sent
    events.unregister(_GET_ITEM_PARAMS_EVENT, unique_id="sent-get-items")


def _repository(table: Table) -> DynamoDbPersonRepository:
    return DynamoDbPersonRepository(table=table, clock=lambda: TEST_NOW)


def _stored(table: Table) -> dict[str, Any]:
    return table.get_item(Key={"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"})["Item"]


def _load_item(file: str) -> dict[str, Any]:
    item: dict[str, Any] = load_json("integration", "dynamodb", "persons", file)[0]
    return item


def test_create_gives_the_person_the_id_derived_from_its_identity_and_the_timestamps(persons_table: Table) -> None:
    person = _repository(persons_table).create(unsaved(TEST_PERSON))

    assert person == TEST_PERSON
    assert _stored(persons_table) == _load_item("ana.json")


def test_create_writes_no_attribute_for_what_the_person_did_not_tell(persons_table: Table) -> None:
    _repository(persons_table).create(unsaved(TEST_MINIMAL_PERSON))

    assert _stored(persons_table) == _load_item("ana_minimal.json")


def test_create_writes_an_address_without_the_parts_it_lacks(persons_table: Table) -> None:
    _repository(persons_table).create(unsaved(_WITH_A_BARE_ADDRESS))

    assert _stored(persons_table)["addresses"] == _load_item("ana_bare_address.json")["addresses"]


def test_create_stamps_the_current_utc_time_by_default(persons_table: Table) -> None:
    before = datetime.now(UTC)

    person = DynamoDbPersonRepository(table=persons_table).create(unsaved(TEST_PERSON))

    created_at = person.created_at
    assert created_at is not None
    assert created_at.tzinfo is UTC
    assert before <= created_at <= datetime.now(UTC)
    assert person.updated_at == created_at


def test_create_gives_each_identity_its_own_person(persons_table: Table) -> None:
    repository = _repository(persons_table)
    leo = unsaved(replace(TEST_MINIMAL_PERSON, identity_id=IdentityId("01JC5Z8Y6QB2C3D4E5F6G7H8J9"), first_name="Leo", email="leo@avila-labs.dev"))

    ana_id = repository.create(unsaved(TEST_PERSON)).person_id
    leo_id = repository.create(leo).person_id

    assert (ana_id, leo_id) == ("01JC5Z8Y6QXD2PHWEXH1FBKA6G", "01JC5Z8Y6Q6R9C11HKKFW6TS88")


# The vectors cdk-bff-subscriptions pins for to_person_id: a different answer points sessions at other persons
@pytest.mark.parametrize(
    ("identity_id", "person_id"),
    [
        ("01JD8X3Q5M7G2V9K4T6R8W0Y1Z", "01JD8X3Q5MEMXSH19EWRKPH0Q2"),
        ("01KAB2C3D4E5F6G7H8J9K0M1N2", "01KAB2C3D4BJSWVF2XN63Z44G7"),
        ("00000000000000000000000000", "0000000000SRM5HVRQYFG7QWQG"),
        ("7ZZZZZZZZZZZZZZZZZZZZZZZZZ", "7ZZZZZZZZZH73A7590K301A64T"),
    ],
    ids=["2024", "2025", "earliest-ulid", "latest-ulid"],
)
def test_create_derives_the_person_id_as_cdk_bff_subscriptions_derives_it(persons_table: Table, identity_id: str, person_id: str) -> None:
    person = _repository(persons_table).create(unsaved(replace(TEST_MINIMAL_PERSON, identity_id=IdentityId(identity_id))))

    assert person.person_id == person_id


@pytest.mark.parametrize(
    ("file", "person"),
    [
        pytest.param("ana.json", TEST_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana.json"), id="everything-told"),
        pytest.param(
            "ana_minimal.json", TEST_MINIMAL_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana_minimal.json"), id="only-the-required"
        ),
        pytest.param(
            "ana_bare_address.json", _WITH_A_BARE_ADDRESS, marks=pytest.mark.dynamodb_items("persons", "ana_bare_address.json"), id="bare-address"
        ),
    ],
)
def test_create_of_an_identity_with_a_person_returns_the_stored_person_writing_nothing(persons_table: Table, file: str, person: Person) -> None:
    later = DynamoDbPersonRepository(table=persons_table, clock=lambda: TEST_NOW + timedelta(minutes=5))

    returned = later.create(unsaved(replace(TEST_PERSON, first_name="Anna")))

    assert returned == person
    assert persons_table.scan()["Items"] == [_load_item(file)]


# The fixture simulates an 80-bit hash collision: the derived key already holds another identity's person
@pytest.mark.dynamodb_items("persons", "ana_of_another_identity.json")
def test_create_refuses_the_person_of_another_identity_at_the_derived_id(persons_table: Table) -> None:
    with pytest.raises(
        PersonIdCollisionError,
        match=r"^person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' of identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$",
    ):
        _repository(persons_table).create(unsaved(TEST_PERSON))

    assert persons_table.scan()["Items"] == [_load_item("ana_of_another_identity.json")]


@pytest.mark.parametrize(
    "person",
    [
        pytest.param(TEST_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana.json"), id="everything-told"),
        pytest.param(TEST_MINIMAL_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana_minimal.json"), id="only-the-required"),
        pytest.param(_WITH_A_BARE_ADDRESS, marks=pytest.mark.dynamodb_items("persons", "ana_bare_address.json"), id="bare-address"),
    ],
)
def test_find_by_identity_id_returns_the_stored_person(persons_table: Table, person: Person) -> None:
    found = _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)

    assert found == person


@pytest.mark.dynamodb_items("persons", "luis.json")
def test_find_by_identity_id_returns_none_when_the_identity_has_no_person(persons_table: Table) -> None:
    found = _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)

    assert found is None


def test_find_by_identity_id_returns_the_person_right_after_its_creation(persons_table: Table) -> None:
    repository = _repository(persons_table)
    created = repository.create(unsaved(TEST_PERSON))

    found = repository.find_by_identity_id(TEST_IDENTITY_ID)

    assert found == created


def test_find_by_identity_id_reads_strongly_consistent(persons_table: Table, sent_get_items: list[dict[str, Any]]) -> None:
    _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)

    assert sent_get_items == [{"TableName": "persons", "Key": {"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"}, "ConsistentRead": True}]


# The fixture simulates an 80-bit hash collision: the derived key already holds another identity's person
@pytest.mark.dynamodb_items("persons", "ana_of_another_identity.json")
def test_find_by_identity_id_refuses_the_person_of_another_identity_at_the_derived_id(persons_table: Table) -> None:
    with pytest.raises(
        PersonIdCollisionError,
        match=r"^person '01JC5Z8Y6QXD2PHWEXH1FBKA6G' of identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$",
    ):
        _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)
