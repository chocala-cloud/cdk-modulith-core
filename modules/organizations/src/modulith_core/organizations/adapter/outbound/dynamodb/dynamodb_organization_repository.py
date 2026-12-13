from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeDeserializer, TypeSerializer
from ulid import ULID

from modulith_core.organizations.domain.model.errors import OrganizationLimitReachedError, SlugTakenError
from modulith_core.organizations.domain.model.member import Member, MemberStatus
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
from modulith_core.organizations.domain.model.slug import Slug, SlugStatus
from modulith_core.organizations.domain.model.subscriber import SubscriberId
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table
    from mypy_boto3_dynamodb.type_defs import KeysAndAttributesUnionTypeDef, TransactWriteItemTypeDef

_SERIALIZER = TypeSerializer()
_DESERIALIZER = TypeDeserializer()
_CONDITIONAL_CHECK_FAILED = "ConditionalCheckFailed"
_SLUG_ACTION = 0
_SUBSCRIBER_COUNTER_ACTION = 1
_ORGANIZATION_TYPE = "COMPANY"
_BY_PERSON_INDEX = "byPerson"
_BATCH_GET_MAX_KEYS = 100


def _now() -> datetime:
    return datetime.now(UTC)


def _new_ulid() -> str:
    return str(ULID())


@dataclass(frozen=True)
class DynamoDbOrganizationRepository(OrganizationRepository):
    organizations: Table
    organization_slugs: Table
    members: Table
    subscriber_counters: Table
    clock: Callable[[], datetime] = _now
    new_id: Callable[[], str] = _new_ulid

    def create(self, organization: Organization, *, correlation_id: str) -> Organization:
        now = self.clock()
        timestamp = _to_timestamp(now)
        org_id = OrganizationId(self.new_id())
        joined = tuple(replace(member, joined_at=now) for member in organization.members)
        created = replace(organization, id=org_id, created_at=now, members=joined)
        member_puts: list[TransactWriteItemTypeDef] = [
            {"Put": {"TableName": self.members.name, "Item": _serialize(_to_member_item(org_id, member, timestamp))}} for member in joined
        ]
        client = self.organizations.meta.client
        try:
            client.transact_write_items(
                TransactItems=[
                    # Keep this order: _SLUG_ACTION and _SUBSCRIBER_COUNTER_ACTION index the cancellation reasons
                    {
                        "Put": {
                            "TableName": self.organization_slugs.name,
                            "Item": _serialize({"slug": created.slug, "orgId": org_id, "status": SlugStatus.TAKEN.value, "createdAt": timestamp}),
                            "ConditionExpression": "attribute_not_exists(slug)",
                        }
                    },
                    {
                        "Update": {
                            "TableName": self.subscriber_counters.name,
                            "Key": _serialize({"subscriberId": created.subscriber_id}),
                            "UpdateExpression": "SET freeOrganizationsCount = if_not_exists(freeOrganizationsCount, :zero) + :one, updatedAt = :now",
                            "ConditionExpression": "attribute_not_exists(subscriberId) OR freeOrganizationsCount < maxFreeOrganizations",
                            "ExpressionAttributeValues": _serialize({":zero": 0, ":one": 1, ":now": timestamp}),
                        }
                    },
                    {
                        "Put": {
                            "TableName": self.organizations.name,
                            "Item": _serialize(_to_organization_item(org_id, created, timestamp, correlation_id)),
                        }
                    },
                    *member_puts,
                ]
            )
        except client.exceptions.TransactionCanceledException as error:
            reasons = error.response.get("CancellationReasons", [])
            if _is_failed_condition(reasons, _SLUG_ACTION):
                raise SlugTakenError(created.slug) from error
            if _is_failed_condition(reasons, _SUBSCRIBER_COUNTER_ACTION):
                raise OrganizationLimitReachedError(created.subscriber_id) from error
            raise
        return created

    def find_created_by(self, slug: Slug, person_id: PersonId) -> Organization | None:
        slug_item = self.organization_slugs.get_item(Key={"slug": slug}, ConsistentRead=True).get("Item")
        if slug_item is None:
            return None
        item = self.organizations.get_item(Key={"orgId": slug_item["orgId"]}, ConsistentRead=True).get("Item")
        if item is None or item["createdByPersonId"] != person_id:
            return None
        return _to_organization(item)

    def find_taken_slugs(self, slugs: tuple[Slug, ...]) -> frozenset[Slug]:
        client = self.organization_slugs.meta.client
        table_name = self.organization_slugs.name
        request: Mapping[str, KeysAndAttributesUnionTypeDef] = {
            table_name: {"Keys": [{"slug": {"S": slug}} for slug in slugs], "ProjectionExpression": "slug"}
        }
        taken: set[Slug] = set()
        while request:
            response = client.batch_get_item(RequestItems=request)
            taken.update(Slug(item["slug"]["S"]) for item in response["Responses"].get(table_name, []))
            request = response.get("UnprocessedKeys", {})
        return frozenset(taken)

    def find_by_person(self, person_id: PersonId) -> tuple[Organization, ...]:
        org_ids = self._find_active_org_ids(person_id)
        items = self._find_organization_items(org_ids)
        return tuple(_to_organization(items[org_id]) for org_id in org_ids if org_id in items)

    def _find_active_org_ids(self, person_id: PersonId) -> tuple[str, ...]:
        org_ids: list[str] = []
        query: dict[str, Any] = {"IndexName": _BY_PERSON_INDEX, "KeyConditionExpression": Key("personId").eq(person_id)}
        while True:
            response = self.members.query(**query)
            org_ids.extend(str(item["orgId"]) for item in response["Items"] if item["status"] == MemberStatus.ACTIVE.value)
            if "LastEvaluatedKey" not in response:
                return tuple(org_ids)
            query["ExclusiveStartKey"] = response["LastEvaluatedKey"]

    def _find_organization_items(self, org_ids: tuple[str, ...]) -> dict[str, dict[str, Any]]:
        client = self.organizations.meta.client
        table_name = self.organizations.name
        items: dict[str, dict[str, Any]] = {}
        for start in range(0, len(org_ids), _BATCH_GET_MAX_KEYS):
            request: Mapping[str, KeysAndAttributesUnionTypeDef] = {
                table_name: {"Keys": [{"orgId": {"S": org_id}} for org_id in org_ids[start : start + _BATCH_GET_MAX_KEYS]], "ConsistentRead": True}
            }
            while request:
                response = client.batch_get_item(RequestItems=request)
                items.update({item["orgId"]["S"]: _deserialize(item) for item in response["Responses"].get(table_name, [])})
                request = response.get("UnprocessedKeys", {})
        return items


def _is_failed_condition(reasons: Sequence[Mapping[str, object]], action: int) -> bool:
    return action < len(reasons) and reasons[action].get("Code") == _CONDITIONAL_CHECK_FAILED


def _serialize(attributes: Mapping[str, Any]) -> dict[str, Any]:
    return {name: _SERIALIZER.serialize(value) for name, value in attributes.items()}


def _deserialize(item: Mapping[str, Any]) -> dict[str, Any]:
    return {name: _DESERIALIZER.deserialize(value) for name, value in item.items()}


def _to_organization_item(org_id: OrganizationId, organization: Organization, timestamp: str, correlation_id: str) -> dict[str, Any]:
    return {
        "orgId": org_id,
        "slug": organization.slug,
        "name": organization.name,
        "type": _ORGANIZATION_TYPE,
        "category": organization.kind.CATEGORY.value,
        "kind": organization.kind.NAME,
        "kindDetails": _to_kind_details(organization.kind),
        "timeZone": organization.time_zone,
        "createdByPersonId": organization.created_by_person_id,
        "subscriberId": organization.subscriber_id,
        "countedAsFree": True,
        "orgAdminCount": 1,
        "activeMemberCount": 1,
        "correlationId": correlation_id,
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }


def _to_member_item(org_id: OrganizationId, member: Member, timestamp: str) -> dict[str, Any]:
    attributes = {
        "orgId": org_id,
        "personId": member.person.id,
        "firstName": member.person.first_name,
        "lastName": member.person.last_name,
        "email": member.person.email,
        "role": member.role.value,
        "scope": member.scope.value,
        "status": member.status.value,
        "createdAt": timestamp,
        "joinedAt": timestamp,
        "updatedAt": timestamp,
    }
    return {name: value for name, value in attributes.items() if value is not None}


def _to_kind_details(kind: GroupKind) -> dict[str, str]:
    # A detail left out is no attribute: str(None) would store "None"
    return {name: str(value) for name, value in asdict(kind).items() if value is not None}


_GROUP_KIND_BUILDERS: Mapping[str, Callable[[Mapping[str, str]], GroupKind]] = {
    Company.NAME: lambda details: Company(company=details.get("company"), size=_optional(details, "size", CompanySize)),
    CompanyTeam.NAME: lambda details: CompanyTeam(company=details.get("company")),
    SportsTeam.NAME: lambda details: SportsTeam(sport=details.get("sport")),
    EsportsTeam.NAME: lambda details: EsportsTeam(game=details.get("game")),
    Students.NAME: lambda details: Students(school=details.get("school")),
    SchoolClass.NAME: lambda details: SchoolClass(course=details.get("course")),
    Volunteers.NAME: lambda details: Volunteers(cause=details.get("cause")),
    FriendsFamily.NAME: lambda _: FriendsFamily(),
    Other.NAME: lambda details: Other(description=details.get("description")),
}


def _to_group_kind(name: str, details: Mapping[str, str]) -> GroupKind:
    return _GROUP_KIND_BUILDERS[name](details)


def _to_organization(item: Mapping[str, Any]) -> Organization:
    return Organization(
        id=OrganizationId(str(item["orgId"])),
        slug=Slug(str(item["slug"])),
        name=str(item["name"]),
        kind=_to_group_kind(str(item["kind"]), item["kindDetails"]),
        time_zone=str(item["timeZone"]),
        created_by_person_id=PersonId(str(item["createdByPersonId"])),
        subscriber_id=SubscriberId(str(item["subscriberId"])),
        created_at=datetime.fromisoformat(str(item["createdAt"])),
    )


def _optional[T](attributes: Mapping[str, str], name: str, convert: Callable[[str], T]) -> T | None:
    value = attributes.get(name)
    return None if value is None else convert(value)


def _to_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
