from dataclasses import fields, replace
from datetime import UTC, date, datetime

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
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue

TEST_NOW = datetime(2026, 11, 7, 10, 0, tzinfo=UTC)
TEST_IDENTITY_ID = IdentityId("01JC5Z8Y6Q7K3M2N1P0R9S8T7V")
TEST_PERSON_ID = PersonId("01JC5Z8Y6QXD2PHWEXH1FBKA6G")  # derived from TEST_IDENTITY_ID
TEST_EMAIL = "ana@avila-labs.dev"

TEST_PERSON = Person(
    person_id=TEST_PERSON_ID,
    identity_id=TEST_IDENTITY_ID,
    first_name="Ana",
    middle_name="María",
    last_name="Ávila",
    salutation=Salutation.MS,
    birth_date=date(1990, 1, 15),
    gender=Gender.FEMALE,
    locale="es-ES",
    nationality="ES",
    external_id="EXT12345",
    email=TEST_EMAIL,
    travel_docs=(TravelDocument(type=TravelDocumentType.PASSPORT, number="PAA123456", country="ES", expiration_date=date(2030, 12, 31)),),
    phones=(Phone(prefix="+34", number="612345678", type=PhoneType.MOBILE),),
    addresses=(
        Address(type=AddressType.HOME, street="Calle Mayor 1", apartment="3B", city="Madrid", state="Madrid", postal_code="28013", country="ES"),
    ),
    status=PersonStatus.ACTIVE,
    created_at=TEST_NOW,
    updated_at=TEST_NOW,
)
TEST_MINIMAL_PERSON = Person(
    person_id=TEST_PERSON_ID,
    identity_id=TEST_IDENTITY_ID,
    first_name="Ana",
    nationality="ES",
    email=TEST_EMAIL,
    status=PersonStatus.ACTIVE,
    created_at=TEST_NOW,
    updated_at=TEST_NOW,
)


def unsaved(person: Person) -> Person:
    # The person as the use case hands it to the repository: without what the repository gives it
    return replace(person, person_id=None, created_at=None, updated_at=None)


def create_person_input_value(person: Person) -> CreatePersonInputValue:
    # The input value carries what the person tells: the person without what the system gives it
    return CreatePersonInputValue(**{field.name: getattr(person, field.name) for field in fields(CreatePersonInputValue)})
