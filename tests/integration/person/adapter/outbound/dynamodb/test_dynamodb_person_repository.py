from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
from modulith_core.person.domain.model.errors import PersonAlreadyExistsError, PersonIdCollisionError
from modulith_core.person.domain.model.person import Address, AddressType, IdentityId, Person
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON, TEST_NOW, TEST_PERSON, unsaved
from tests.support.fixtures import load_json

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration

_WITH_A_BARE_ADDRESS = replace(TEST_MINIMAL_PERSON, addresses=(Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES"),))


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


@pytest.mark.dynamodb_items("persons", "ana.json")
def test_create_refuses_a_second_person_for_the_identity(persons_table: Table) -> None:
    with pytest.raises(PersonAlreadyExistsError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' already has a person$"):
        _repository(persons_table).create(unsaved(TEST_PERSON))

    assert len(persons_table.scan()["Items"]) == 1


@pytest.mark.parametrize(
    "person",
    [
        pytest.param(TEST_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana.json"), id="everything-told"),
        pytest.param(TEST_MINIMAL_PERSON, marks=pytest.mark.dynamodb_items("persons", "ana_minimal.json"), id="only-the-required"),
        pytest.param(_WITH_A_BARE_ADDRESS, marks=pytest.mark.dynamodb_items("persons", "ana_bare_address.json"), id="bare-address"),
    ],
)
def test_find_by_identity_id_reads_the_stored_person(persons_table: Table, person: Person) -> None:
    assert _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID) == person


def test_find_by_identity_id_of_an_identity_without_person_is_none(persons_table: Table) -> None:
    assert _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID) is None


# The fixture simulates an 80-bit hash collision: the derived key already holds another identity's person
@pytest.mark.dynamodb_items("persons", "ana_of_another_identity.json")
def test_find_by_identity_id_refuses_a_person_of_another_identity(persons_table: Table) -> None:
    with pytest.raises(PersonIdCollisionError, match=r"belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$"):
        _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)
