import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from ulid import ULID

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError, PersonIdCollisionError
from modulith_core.person.domain.model.person import IdentityId, Person, PersonId, PersonStatus
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class DynamoDbPersonRepository(PersonRepository):
    table: Table
    clock: Callable[[], datetime] = _now

    def create(self, *, identity_id: IdentityId, name: str, email: str, status: PersonStatus) -> Person:
        now = self.clock()
        person = Person(
            person_id=_to_person_id(identity_id),
            identity_id=identity_id,
            name=name,
            email=email,
            status=status,
            created_at=now,
            updated_at=now,
        )
        try:
            self.table.put_item(Item=_to_item(person), ConditionExpression="attribute_not_exists(personId)")
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as error:
            raise PersonAlreadyExistsError(f"identity {identity_id!r} already has a person") from error
        return person

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        person_id = _to_person_id(identity_id)
        item = self.table.get_item(Key={"personId": person_id}, ConsistentRead=True).get("Item")
        if item is None:
            return None
        if item["identityId"] != identity_id:
            raise PersonIdCollisionError(f"person {person_id!r} of identity {identity_id!r} belongs to identity {item['identityId']!r}")
        return _to_person(item)


def _to_person_id(identity_id: IdentityId) -> PersonId:
    # One identity can only ever produce one person id: the key itself enforces "one person per identity"
    timestamp = ULID.from_str(identity_id).bytes[:6]
    randomness = hashlib.sha256(f"person:{identity_id}".encode()).digest()[:10]
    return PersonId(str(ULID.from_bytes(timestamp + randomness)))


def _to_item(person: Person) -> dict[str, str]:
    return {
        "personId": person.person_id,
        "identityId": person.identity_id,
        "name": person.name,
        "email": person.email,
        "status": person.status.value,
        "createdAt": _to_timestamp(person.created_at),
        "updatedAt": _to_timestamp(person.updated_at),
    }


def _to_person(item: Mapping[str, Any]) -> Person:
    return Person(
        person_id=PersonId(str(item["personId"])),
        identity_id=IdentityId(str(item["identityId"])),
        name=str(item["name"]),
        email=str(item["email"]),
        status=PersonStatus(str(item["status"])),
        created_at=datetime.fromisoformat(str(item["createdAt"])),
        updated_at=datetime.fromisoformat(str(item["updatedAt"])),
    )


def _to_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
