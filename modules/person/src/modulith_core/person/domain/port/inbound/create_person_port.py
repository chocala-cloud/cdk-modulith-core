from dataclasses import dataclass
from datetime import date
from typing import Protocol

from modulith_core.person.domain.model.person import Address, Gender, IdentityId, Person, Phone, Salutation, TravelDocument


@dataclass(frozen=True, slots=True, kw_only=True)
class CreatePersonInputValue:
    identity_id: IdentityId
    first_name: str
    middle_name: str | None = None
    last_name: str | None = None
    salutation: Salutation | None = None
    birth_date: date | None = None
    gender: Gender | None = None
    locale: str | None = None
    nationality: str
    external_id: str | None = None
    email: str
    travel_docs: tuple[TravelDocument, ...] = ()
    phones: tuple[Phone, ...] = ()
    addresses: tuple[Address, ...] = ()


class CreatePersonPort(Protocol):
    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        """Creates the person of the identity. Raises PersonAlreadyExistsError when the identity already has one."""
        ...
