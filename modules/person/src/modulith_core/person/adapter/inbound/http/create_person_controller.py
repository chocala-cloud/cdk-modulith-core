import json
from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from pydantic import BaseModel, ConfigDict, EmailStr, Field, PastDate, ValidationError
from pydantic.alias_generators import to_camel

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import (
    Address,
    AddressType,
    Gender,
    IdentityId,
    Person,
    Phone,
    PhoneType,
    Salutation,
    TravelDocument,
    TravelDocumentType,
)
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort

_COUNTRY = r"^[A-Z]{2}$"  # ISO 3166-1 alpha-2
_LOCALE = r"^[a-z]{2,3}(-([A-Z]{2}|[0-9]{3}))?$"  # BCP 47 language[-region]: es, es-ES, es-419
_MAX_ITEMS = 10  # keeps the person's item far below DynamoDB's 400 KB


class UserContext(BaseModel):
    identity_id: str = Field(alias="identityId", min_length=1)


class _Body(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, str_strip_whitespace=True)


class TravelDocumentBody(_Body):
    type: TravelDocumentType
    number: str = Field(min_length=1, max_length=30)
    country: str = Field(pattern=_COUNTRY)
    expiration_date: date


class PhoneBody(_Body):
    prefix: str = Field(pattern=r"^\+[0-9]{1,4}$")
    number: str = Field(pattern=r"^[0-9]{4,15}$")
    type: PhoneType


class AddressBody(_Body):
    type: AddressType
    street: str = Field(min_length=1, max_length=200)
    apartment: str | None = Field(default=None, min_length=1, max_length=50)
    city: str = Field(min_length=1, max_length=100)
    state: str | None = Field(default=None, min_length=1, max_length=100)
    postal_code: str | None = Field(default=None, min_length=1, max_length=20)
    country: str = Field(pattern=_COUNTRY)


class CreatePersonBody(_Body):
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    salutation: Salutation | None = None
    birth_date: PastDate | None = None
    gender: Gender | None = None
    locale: str | None = Field(default=None, pattern=_LOCALE)
    nationality: str = Field(pattern=_COUNTRY)
    external_id: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr
    travel_docs: list[TravelDocumentBody] | None = Field(default=None, max_length=_MAX_ITEMS)
    phones: list[PhoneBody] | None = Field(default=None, max_length=_MAX_ITEMS)
    addresses: list[AddressBody] | None = Field(default=None, max_length=_MAX_ITEMS)


def handle(event: dict[str, Any], port: CreatePersonPort) -> Response[str]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)
    try:
        body = CreatePersonBody.model_validate_json(request.body if isinstance(request.body, str) else "")
    except ValidationError:
        return _response(400, {"message": "invalid request body"})

    try:
        person = port.handle(_to_input_value(IdentityId(user_context.identity_id), body))
    except PersonAlreadyExistsError:
        return _response(409, {"message": "person already exists"})
    return _response(201, _to_body(person))


def _to_input_value(identity_id: IdentityId, body: CreatePersonBody) -> CreatePersonInputValue:
    return CreatePersonInputValue(
        identity_id=identity_id,
        first_name=body.first_name,
        middle_name=body.middle_name,
        last_name=body.last_name,
        salutation=body.salutation,
        birth_date=body.birth_date,
        gender=body.gender,
        locale=body.locale,
        nationality=body.nationality,
        external_id=body.external_id,
        email=body.email,
        travel_docs=tuple(
            TravelDocument(type=document.type, number=document.number, country=document.country, expiration_date=document.expiration_date)
            for document in body.travel_docs or ()
        ),
        phones=tuple(Phone(prefix=phone.prefix, number=phone.number, type=phone.type) for phone in body.phones or ()),
        addresses=tuple(
            Address(
                type=address.type,
                street=address.street,
                apartment=address.apartment,
                city=address.city,
                state=address.state,
                postal_code=address.postal_code,
                country=address.country,
            )
            for address in body.addresses or ()
        ),
    )


def _to_body(person: Person) -> dict[str, Any]:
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


def _response(status_code: int, body: Mapping[str, Any]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))


def _to_date(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
