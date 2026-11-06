from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from ulid import ULID

from modulith_core.identity.adapter.outbound.dynamodb.dynamodb_identity_repository import DynamoDbIdentityRepository
from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError, IdentityNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId, IdentityStatus, UserId
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_NOW, TEST_PERSON_ID, TEST_USER_ID, create_identity
from tests.support.identity.tables import TEST_USER_POOL_ID

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration

_LATER = TEST_NOW + timedelta(minutes=5)


def _repository(table: Table) -> DynamoDbIdentityRepository:
    return DynamoDbIdentityRepository(table=table, user_pool_id=TEST_USER_POOL_ID, new_identity_id=lambda: TEST_IDENTITY_ID, clock=lambda: TEST_NOW)


def test_create_writes_the_identity_with_a_generated_id_and_timestamps(identities_table: Table) -> None:
    identity = _repository(identities_table).create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)

    assert identity == create_identity()
    assert identities_table.get_item(Key={"providerSubject": "cognito#eu-west-1_Test#sub-ana"})["Item"] == {
        "providerSubject": "cognito#eu-west-1_Test#sub-ana",
        "identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "userId": "sub-ana",
        "username": "ana",
        "status": "active",
        "createdAt": "2026-11-07T10:00:00.000Z",
        "updatedAt": "2026-11-07T10:00:00.000Z",
    }


def test_create_generates_a_ulid_by_default(identities_table: Table) -> None:
    repository = DynamoDbIdentityRepository(table=identities_table, user_pool_id=TEST_USER_POOL_ID)

    identity = repository.create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)

    assert str(ULID.from_str(identity.identity_id)) == identity.identity_id


def test_create_refuses_a_user_with_an_identity(identities_table: Table) -> None:
    repository = _repository(identities_table)
    repository.create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)

    with pytest.raises(IdentityAlreadyExistsError, match=r"^user 'sub-ana' already has an identity$"):
        repository.create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)


def test_find_by_user_id_reads_it_back(identities_table: Table) -> None:
    repository = _repository(identities_table)
    created = repository.create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)

    assert repository.find_by_user_id(TEST_USER_ID) == created


def test_find_by_user_id_of_an_unknown_user_is_none(identities_table: Table) -> None:
    assert _repository(identities_table).find_by_user_id(UserId("sub-nobody")) is None


def test_find_by_identity_id_uses_the_index(identities_table: Table) -> None:
    repository = _repository(identities_table)
    created = repository.create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)

    assert repository.find_by_identity_id(TEST_IDENTITY_ID) == created


def test_find_by_identity_id_of_an_unknown_identity_is_none(identities_table: Table) -> None:
    assert _repository(identities_table).find_by_identity_id(IdentityId("01JC5Z8Y6QNOBODYNOBODYNOBO")) is None


def test_update_stores_the_person_and_renews_updated_at(identities_table: Table) -> None:
    created = _repository(identities_table).create(user_id=TEST_USER_ID, username="ana", status=IdentityStatus.ACTIVE)
    later = DynamoDbIdentityRepository(table=identities_table, user_pool_id=TEST_USER_POOL_ID, clock=lambda: _LATER)

    updated = later.update(replace(created, person_id=TEST_PERSON_ID))

    assert updated == replace(created, person_id=TEST_PERSON_ID, updated_at=_LATER)
    assert later.find_by_user_id(TEST_USER_ID) == updated


def test_update_of_a_missing_identity_fails(identities_table: Table) -> None:
    with pytest.raises(IdentityNotFoundError, match=r"^no identity '01JC5Z8Y6Q7K3M2N1P0R9S8T7V'$"):
        _repository(identities_table).update(create_identity())

    assert identities_table.scan()["Items"] == []
