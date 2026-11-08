from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from typing import NewType

PersonId = NewType("PersonId", str)
IdentityId = NewType("IdentityId", str)


class PersonStatus(StrEnum):
    ACTIVE = "active"


class Salutation(StrEnum):
    MR = "MR"
    MRS = "MRS"
    MS = "MS"
    MX = "MX"


class Gender(StrEnum):
    FEMALE = "FEMALE"
    MALE = "MALE"
    NON_BINARY = "NON_BINARY"


class TravelDocumentType(StrEnum):
    PASSPORT = "PASSPORT"
    NATIONAL_ID = "NATIONAL_ID"


class PhoneType(StrEnum):
    MOBILE = "MOBILE"
    HOME = "HOME"
    WORK = "WORK"


class AddressType(StrEnum):
    HOME = "HOME"
    WORK = "WORK"


@dataclass(frozen=True, slots=True, kw_only=True)
class TravelDocument:
    type: TravelDocumentType
    number: str
    country: str
    expiration_date: date


@dataclass(frozen=True, slots=True, kw_only=True)
class Phone:
    prefix: str
    number: str
    type: PhoneType


@dataclass(frozen=True, slots=True, kw_only=True)
class Address:
    type: AddressType
    street: str
    apartment: str | None = None
    city: str
    state: str | None = None
    postal_code: str | None = None
    country: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Person:
    person_id: PersonId | None = None
    identity_id: IdentityId
    first_name: str
    middle_name: str | None = None
    last_name: str | None = None
    salutation: Salutation | None = None
    birth_date: date | None = None
    gender: Gender | None = None
    locale: str | None = None
    nationality: str
    # The person's id outside the platform: where it was brought from (an identity provider) or also created in
    external_id: str | None = None
    email: str
    travel_docs: tuple[TravelDocument, ...] = ()
    phones: tuple[Phone, ...] = ()
    addresses: tuple[Address, ...] = ()
    status: PersonStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None
