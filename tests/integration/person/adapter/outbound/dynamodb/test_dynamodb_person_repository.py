from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest

from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
from modulith_core.person.domain.model.errors import PersonAlreadyExistsError, PersonIdCollisionError
from modulith_core.person.domain.model.person import IdentityId, Person, PersonStatus
from tests.support.factory.person import TEST_EMAIL, TEST_IDENTITY_ID, TEST_NAME, TEST_NOW, create_person

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration

_LEO_IDENTITY_ID = IdentityId("01JC5Z8Y6QB2C3D4E5F6G7H8J9")


def _repository(table: Table) -> DynamoDbPersonRepository:
    return DynamoDbPersonRepository(table=table, clock=lambda: TEST_NOW)


def _create(repository: DynamoDbPersonRepository, identity_id: IdentityId = TEST_IDENTITY_ID) -> Person:
    return repository.create(identity_id=identity_id, name=TEST_NAME, email=TEST_EMAIL, status=PersonStatus.ACTIVE)


def test_create_writes_the_person_under_the_id_derived_from_the_identity(persons_table: Table) -> None:
    person = _create(_repository(persons_table))

    assert person == create_person()
    assert persons_table.get_item(Key={"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"})["Item"] == {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "name": "Ana Ávila",
        "email": "ana@avila-labs.dev",
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_create_stamps_the_current_utc_time_by_default(persons_table: Table) -> None:
    before = datetime.now(UTC)

    person = _create(DynamoDbPersonRepository(table=persons_table))

    assert person.created_at.tzinfo is UTC
    assert before <= person.created_at == person.updated_at <= datetime.now(UTC)


def test_create_gives_each_identity_its_own_person(persons_table: Table) -> None:
    repository = _repository(persons_table)

    ana = repository.create(identity_id=TEST_IDENTITY_ID, name="Ana", email=TEST_EMAIL, status=PersonStatus.ACTIVE)
    leo = repository.create(identity_id=_LEO_IDENTITY_ID, name="Leo", email="leo@avila-labs.dev", status=PersonStatus.ACTIVE)

    assert (ana.person_id, leo.person_id) == ("01JC5Z8Y6QXD2PHWEXH1FBKA6G", "01JC5Z8Y6Q6R9C11HKKFW6TS88")


def test_create_refuses_a_second_person_for_the_identity(persons_table: Table) -> None:
    repository = _repository(persons_table)
    _create(repository)

    with pytest.raises(PersonAlreadyExistsError, match=r"^identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V' already has a person$"):
        _create(repository)

    assert len(persons_table.scan()["Items"]) == 1


def test_find_by_identity_id_reads_it_back(persons_table: Table) -> None:
    repository = _repository(persons_table)
    created = _create(repository)

    assert repository.find_by_identity_id(TEST_IDENTITY_ID) == created


def test_find_by_identity_id_of_an_identity_without_person_is_none(persons_table: Table) -> None:
    assert _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID) is None


def test_find_by_identity_id_refuses_a_person_of_another_identity(persons_table: Table) -> None:
    # Simulates an 80-bit hash collision: the derived key already holds another identity's person
    persons_table.put_item(Item={**_ana_item(), "identityId": "01JC5Z8Y6QOTHERIDENTITYZZZ"})

    with pytest.raises(PersonIdCollisionError, match=r"belongs to identity '01JC5Z8Y6QOTHERIDENTITYZZZ'$"):
        _repository(persons_table).find_by_identity_id(TEST_IDENTITY_ID)


def _ana_item() -> dict[str, str]:
    return {
        "personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "name": "Ana Ávila",
        "email": "ana@avila-labs.dev",
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }
