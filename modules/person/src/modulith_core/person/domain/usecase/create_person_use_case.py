from dataclasses import dataclass

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import Person, PersonStatus
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort
from modulith_core.person.domain.port.outbound.person_repository import PersonRepository


@dataclass(frozen=True, slots=True)
class CreatePersonUseCase(CreatePersonPort):
    person_repository: PersonRepository

    def handle(self, create_person_input_value: CreatePersonInputValue) -> Person:
        identity_id = create_person_input_value.identity_id
        if self.person_repository.find_by_identity_id(identity_id) is not None:
            raise PersonAlreadyExistsError(f"identity {identity_id!r} already has a person")

        return self.person_repository.create(
            Person(
                identity_id=identity_id,
                first_name=create_person_input_value.first_name,
                middle_name=create_person_input_value.middle_name,
                last_name=create_person_input_value.last_name,
                salutation=create_person_input_value.salutation,
                birth_date=create_person_input_value.birth_date,
                gender=create_person_input_value.gender,
                locale=create_person_input_value.locale,
                nationality=create_person_input_value.nationality,
                external_id=create_person_input_value.external_id,
                email=create_person_input_value.email,
                travel_docs=create_person_input_value.travel_docs,
                phones=create_person_input_value.phones,
                addresses=create_person_input_value.addresses,
                status=PersonStatus.ACTIVE,
            )
        )
