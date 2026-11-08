from dataclasses import replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import pytest

from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
from modulith_core.person.domain.model.errors import PersonAlreadyExistsError, PersonIdCollisionError
from modulith_core.person.domain.model.person import Address, AddressType, IdentityId, Person
from tests.support.factory.person import TEST_IDENTITY_ID, TEST_MINIMAL_PERSON, TEST_NOW, TEST_PERSON, unsaved

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration

_WITH_A_BARE_ADDRESS = replace(TEST_MINIMAL_PERSON, addresses=(Address(type=AddressType.WORK, street="Gran Vía 28", city="Madrid", country="ES"),))


def _repository(table: Table) -> DynamoDbPersonRepository:
    return DynamoDbPersonRepository(table=table, clock=lambda: TEST_NOW)


def _stored(table: Table) -> dict[str, Any]:
    return table.get_item(Key={"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"})["Item"]


def test_create_gives_the_person_the_id_derived_from_its_identity_and_the_timestamps(persons_table: Table) -> None:
    person = _repository(persons_table).create(unsaved(TEST_PERSON))

    assert person == TEST_PERSON
    assert _stored(persons_table) == _ana_item()


def test_create_writes_no_attribute_for_what_the_person_did_not_tell(persons_table: Table) -> None:
    _repository(persons_table).create(unsaved(TEST_MINIMAL_PERSON))

    assert _stored(persons_table) == {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "firstName": "Ana",
        "nationality": "ES",
        "email": "ana@avila-labs.dev",
        "travelDocs": [],
        "phones": [],
        "addresses": [],
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_create_writes_an_address_without_the_parts_it_lacks(persons_table: Table) -> None:
    _repository(persons_table).create(unsaved(_WITH_A_BARE_ADDRESS))

    assert _stored(persons_table)["addresses"] == [{"type": "WORK", "street": "Gran Vía 28", "city": "Madrid", "country": "ES"}]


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


def test_create_refuses_a_second_person_for_the_identity(persons_table: Table) -> None:
    repository = _repository(persons_table)
    repository.create(unsaved(TEST_PERSON))

    with pytest.raises(PersonAlreadyExistsError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' already has a person$"):
        repository.create(unsaved(TEST_PERSON))

    assert len(persons_table.scan()["Items"]) == 1


@pytest.mark.parametrize(
    "person",
    [TEST_PERSON, TEST_MINIMAL_PERSON, _WITH_A_BARE_ADDRESS],
    ids=["everything-told", "only-the-required", "bare-address"],
)
def test_find_by_identity_id_reads_back_what_create_wrote(persons_table: Table, person: Person) -> None:
    repository = _repository(persons_table)
    created = repository.create(unsaved(person))

    assert repository.find_by_identity_id(TEST_IDENTITY_ID) == created == person


def test_find_by_identity_id_of_an_identity_without_person_is_none(persons_table: Table) -> None:
    assert _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID) is None


def test_find_by_identity_id_refuses_a_person_of_another_identity(persons_table: Table) -> None:
    # Simulates an 80-bit hash collision: the derived key already holds another identity's person
    persons_table.put_item(Item={**_ana_item(), "identityId": "01JC5Z8Y6QOTHERIDENTITYZZZ"})

    with pytest.raises(PersonIdCollisionError, match=r"belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$"):
        _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)


def _ana_item() -> dict[str, Any]:
    return {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "firstName": "Ana",
        "middleName": "María",
        "lastName": "Ávila",
        "salutation": "MS",
        "birthDate": "1990-01-15",
        "gender": "FEMALE",
        "locale": "es-ES",
        "nationality": "ES",
        "externalId": "EXT12345",
        "email": "ana@avila-labs.dev",
        "travelDocs": [{"type": "PASSPORT", "number": "PAA123456", "country": "ES", "expirationDate": "2030-12-31"}],
        "phones": [{"prefix": "+34", "number": "612345678", "type": "MOBILE"}],
        "addresses": [
            {
                "type": "HOME",
                "street": "Calle Mayor 1",
                "apartment": "3B",
                "city": "Madrid",
                "state": "Madrid",
                "postalCode": "28013",
                "country": "ES",
            }
        ],
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }
