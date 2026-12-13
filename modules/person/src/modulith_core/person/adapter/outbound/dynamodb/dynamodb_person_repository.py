import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from ulid import ULID

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError, PersonIdCollisionError
from modulith_core.person.domain.model.person import (
    Address,
    AddressType,
    Gender,
    IdentityId,
    Person,
    PersonId,
    PersonStatus,
    Phone,
    PhoneType,
    Salutation,
    TravelDocument,
    TravelDocumentType,
)
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table
    from mypy_boto3_dynamodb.type_defs import GetItemOutputTableTypeDef


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class DynamoDbPersonRepository(PersonRepository):
    table: Table
    clock: Callable[[], datetime] = _now

    def create(self, person: Person) -> Person:
        now = self.clock()
        created = replace(person, person_id=_to_person_id(person.identity_id), created_at=now, updated_at=now)
        try:
            self.table.put_item(Item=_to_item(created), ConditionExpression="attribute_not_exists(personId)")
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as error:
            raise PersonAlreadyExistsError(f"identity {person.identity_id!r} already has a person") from error
        return created

    def find_by_identity_id(self, identity_id: IdentityId) -> Person | None:
        item = self._get_item(identity_id).get("Item")
        return None if item is None else _to_own_person(identity_id, item)

    def _get_item(self, identity_id: IdentityId) -> GetItemOutputTableTypeDef:
        return self.table.get_item(Key={"personId": _to_person_id(identity_id)}, ConsistentRead=True)


def _to_person_id(identity_id: IdentityId) -> PersonId:
    # Must stay identical to cdk-bff-subscriptions' to_person_id: any other derivation points the session at another person
    timestamp = ULID.from_str(identity_id).bytes[:6]
    randomness = hashlib.sha256(f"person:{identity_id}".encode()).digest()[:10]
    return PersonId(str(ULID.from_bytes(timestamp + randomness)))


def _to_own_person(identity_id: IdentityId, item: Mapping[str, Any]) -> Person:
    if item["identityId"] != identity_id:
        raise PersonIdCollisionError(f"person {item['personId']!r} of identity {identity_id!r} belongs to identity {item['identityId']!r}")
    return _to_person(item)


def _to_item(person: Person) -> dict[str, Any]:
    return _without_none(
        {
            "personId": person.person_id,
            "identityId": person.identity_id,
            "firstName": person.first_name,
            "middleName": person.middle_name,
            "lastName": person.last_name,
            "salutation": person.salutation,
            "birthDate": _to_date(person.birth_date),
            "gender": person.gender,
            "locale": person.locale,
            "nationality": person.nationality,
            "externalId": person.external_id,
            "email": person.email,
            "travelDocs": [
                {
                    "type": document.type,
                    "number": document.number,
                    "country": document.country,
                    "expirationDate": document.expiration_date.isoformat(),
                }
                for document in person.travel_docs
            ],
            "phones": [{"prefix": phone.prefix, "number": phone.number, "type": phone.type} for phone in person.phones],
            "addresses": [
                _without_none(
                    {
                        "type": address.type,
                        "street": address.street,
                        "apartment": address.apartment,
                        "city": address.city,
                        "state": address.state,
                        "postalCode": address.postal_code,
                        "country": address.country,
                    }
                )
                for address in person.addresses
            ],
            "status": person.status.value,
            "createdAt": _to_timestamp(person.created_at),
            "updatedAt": _to_timestamp(person.updated_at),
        }
    )


def _without_none(attributes: dict[str, Any]) -> dict[str, Any]:
    # What the person has not told is no attribute at all, not a NULL one
    return {name: value for name, value in attributes.items() if value is not None}


def _to_person(item: Mapping[str, Any]) -> Person:
    return Person(
        person_id=PersonId(str(item["personId"])),
        identity_id=IdentityId(str(item["identityId"])),
        first_name=str(item["firstName"]),
        middle_name=_optional(item, "middleName", str),
        last_name=_optional(item, "lastName", str),
        salutation=_optional(item, "salutation", Salutation),
        birth_date=_optional(item, "birthDate", date.fromisoformat),
        gender=_optional(item, "gender", Gender),
        locale=_optional(item, "locale", str),
        nationality=str(item["nationality"]),
        external_id=_optional(item, "externalId", str),
        email=str(item["email"]),
        travel_docs=tuple(_to_travel_document(document) for document in item["travelDocs"]),
        phones=tuple(_to_phone(phone) for phone in item["phones"]),
        addresses=tuple(_to_address(address) for address in item["addresses"]),
        # Persons stored before AVL-76's backfill hold "active": without upper() reading them fails and GET /v1/people/me answers 500
        status=PersonStatus(str(item["status"]).upper()),
        created_at=datetime.fromisoformat(str(item["createdAt"])),
        updated_at=datetime.fromisoformat(str(item["updatedAt"])),
    )


def _to_travel_document(attributes: Mapping[str, Any]) -> TravelDocument:
    return TravelDocument(
        type=TravelDocumentType(str(attributes["type"])),
        number=str(attributes["number"]),
        country=str(attributes["country"]),
        expiration_date=date.fromisoformat(str(attributes["expirationDate"])),
    )


def _to_phone(attributes: Mapping[str, Any]) -> Phone:
    return Phone(prefix=str(attributes["prefix"]), number=str(attributes["number"]), type=PhoneType(str(attributes["type"])))


def _to_address(attributes: Mapping[str, Any]) -> Address:
    return Address(
        type=AddressType(str(attributes["type"])),
        street=str(attributes["street"]),
        apartment=_optional(attributes, "apartment", str),
        city=str(attributes["city"]),
        state=_optional(attributes, "state", str),
        postal_code=_optional(attributes, "postalCode", str),
        country=str(attributes["country"]),
    )


def _optional[T](attributes: Mapping[str, Any], name: str, convert: Callable[[str], T]) -> T | None:
    value = attributes.get(name)
    return None if value is None else convert(str(value))


def _to_date(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
