from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from boto3.dynamodb.conditions import Key
from ulid import ULID

from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError, IdentityNotFoundError
from modulith_core.identity.domain.model.identity import Identity, IdentityId, IdentityStatus, PersonId, UserId
from modulith_core.identity.domain.port.outbound.identity_repository import IdentityRepository

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


def _new_identity_id() -> IdentityId:
    return IdentityId(str(ULID()))


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class DynamoDbIdentityRepository(IdentityRepository):
    table: Table
    user_pool_id: str
    new_identity_id: Callable[[], IdentityId] = _new_identity_id
    clock: Callable[[], datetime] = _now

    def create(self, identity: Identity) -> Identity:
        now = self.clock()
        created = replace(identity, identity_id=self.new_identity_id(), created_at=now, updated_at=now)
        try:
            self.table.put_item(Item=self._to_item(created), ConditionExpression="attribute_not_exists(providerSubject)")
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as error:
            raise IdentityAlreadyExistsError(f"user {identity.user_id!r} already has an identity") from error
        return created

    def update(self, identity: Identity) -> Identity:
        updated = replace(identity, updated_at=self.clock())
        try:
            self.table.put_item(Item=self._to_item(updated), ConditionExpression="attribute_exists(providerSubject)")
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as error:
            raise IdentityNotFoundError(f"no identity {identity.identity_id!r}") from error
        return updated

    def find_by_user_id(self, user_id: UserId) -> Identity | None:
        return self._get(self._to_provider_subject(user_id))

    def find_by_identity_id(self, identity_id: IdentityId) -> Identity | None:
        # The index is eventually consistent: it only finds the key, the item is read from the table
        keys = self.table.query(IndexName="byIdentityId", KeyConditionExpression=Key("identityId").eq(identity_id), Limit=1)["Items"]
        if not keys:
            return None
        return self._get(str(keys[0]["providerSubject"]))

    def _get(self, provider_subject: str) -> Identity | None:
        item = self.table.get_item(Key={"providerSubject": provider_subject}, ConsistentRead=True).get("Item")
        if item is None:
            return None
        return _to_identity(item)

    def _to_provider_subject(self, user_id: UserId) -> str:
        return f"cognito#{self.user_pool_id}#{user_id}"

    def _to_item(self, identity: Identity) -> dict[str, str]:
        item = {
            "providerSubject": self._to_provider_subject(identity.user_id),
            "identityId": identity.identity_id,
            "userId": identity.user_id,
            "username": identity.username,
            "status": identity.status.value,
            "personId": identity.person_id,
            "createdAt": _to_timestamp(identity.created_at),
            "updatedAt": _to_timestamp(identity.updated_at),
        }
        # An identity without a person yet has no personId attribute, not a NULL one
        return {name: value for name, value in item.items() if value is not None}


def _to_identity(item: Mapping[str, Any]) -> Identity:
    person_id = item.get("personId")
    return Identity(
        identity_id=IdentityId(str(item["identityId"])),
        user_id=UserId(str(item["userId"])),
        username=str(item["username"]),
        status=IdentityStatus(str(item["status"])),
        created_at=datetime.fromisoformat(str(item["createdAt"])),
        updated_at=datetime.fromisoformat(str(item["updatedAt"])),
        person_id=None if person_id is None else PersonId(str(person_id)),
    )


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
