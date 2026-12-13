from modulith_core.person.adapter.inbound.internal.person_internal_client import PersonInternalClient


def build_person_internal_client() -> PersonInternalClient:
    import boto3

    from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
    from modulith_core.person.config.app_config import AppConfig
    from modulith_core.person.domain.usecase.get_person_use_case import GetPersonUseCase

    config = AppConfig.load()
    persons_table = boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url).Table(config.persons_table_name)
    return PersonInternalClient(get_person_port=GetPersonUseCase(person_repository=DynamoDbPersonRepository(table=persons_table)))
