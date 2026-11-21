from datetime import UTC, date, datetime
from typing import Any

from modulith_core.person.domain.model.person import Person


def to_person_body(person: Person) -> dict[str, Any]:
    return {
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
            {"type": document.type, "number": document.number, "country": document.country, "expirationDate": document.expiration_date.isoformat()}
            for document in person.travel_docs
        ],
        "phones": [{"prefix": phone.prefix, "number": phone.number, "type": phone.type} for phone in person.phones],
        "addresses": [
            {
                "type": address.type,
                "street": address.street,
                "apartment": address.apartment,
                "city": address.city,
                "state": address.state,
                "postalCode": address.postal_code,
                "country": address.country,
            }
            for address in person.addresses
        ],
        "status": person.status.value,
        "createdAt": _to_timestamp(person.created_at),
        "updatedAt": _to_timestamp(person.updated_at),
    }


def _to_date(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
