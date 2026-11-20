from functools import lru_cache
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.person.adapter.inbound.http import create_person_controller
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonPort

logger = Logger()
app = APIGatewayHttpResolver()


@lru_cache(maxsize=1)
def _build_port() -> CreatePersonPort:
    import boto3

    from modulith_core.person.adapter.outbound.dynamodb.dynamodb_person_repository import DynamoDbPersonRepository
    from modulith_core.person.config.app_config import AppConfig
    from modulith_core.person.domain.usecase.create_person_use_case import CreatePersonUseCase

    config = AppConfig.load()
    table = boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url).Table(config.persons_table_name)
    return CreatePersonUseCase(person_repository=DynamoDbPersonRepository(table=table))


@app.post("/v1/people")
def create_person() -> Response[str]:
    return create_person_controller.handle(app.current_event.raw_event, _build_port())


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return app.resolve(event, context)
