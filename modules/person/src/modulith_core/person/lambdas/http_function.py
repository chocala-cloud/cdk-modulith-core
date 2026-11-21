from functools import lru_cache
from typing import TYPE_CHECKING, Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.person.adapter.inbound.http import create_person_controller, get_person_controller
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonPort
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonPort

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

logger = Logger()
app = APIGatewayHttpResolver()


@lru_cache(maxsize=1)
def _get_persons_table() -> Table:
    import boto3

    from modulith_core.person.config.app_config import AppConfig

    config = AppConfig.load()
    return boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url).Table(config.persons_table_name)


@lru_cache(maxsize=1)
def _build_create_person_port() -> CreatePersonPort:
    from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
    from modulith_core.person.domain.usecase.create_person_use_case import CreatePersonUseCase

    return CreatePersonUseCase(person_repository=DynamoDbPersonRepository(table=_get_persons_table()))


@lru_cache(maxsize=1)
def _build_get_person_port() -> GetPersonPort:
    from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
    from modulith_core.person.domain.usecase.get_person_use_case import GetPersonUseCase

    return GetPersonUseCase(person_repository=DynamoDbPersonRepository(table=_get_persons_table()))


@app.post("/v1/people")
def create_person() -> Response[str]:
    return create_person_controller.handle(app.current_event.raw_event, _build_create_person_port())


@app.get("/v1/people/me")
def get_person() -> Response[str]:
    return get_person_controller.handle(app.current_event.raw_event, _build_get_person_port())


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return app.resolve(event, context)
