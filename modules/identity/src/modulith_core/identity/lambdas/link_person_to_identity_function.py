from functools import lru_cache
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.identity.adapter.inbound.event.person_created_event_listener import handle
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityPort

logger = Logger()


@lru_cache(maxsize=1)
def _build_port() -> LinkPersonToIdentityPort:
    import boto3

    from modulith_core.identity.adapter.outbound.dynamodb.dynamodb_identity_repository import DynamoDbIdentityRepository
    from modulith_core.identity.config.app_config import AppConfig
    from modulith_core.identity.domain.usecase.link_person_to_identity_use_case import LinkPersonToIdentityUseCase

    config = AppConfig.load()
    table = boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url).Table(config.identities_table_name)
    return LinkPersonToIdentityUseCase(identity_repository=DynamoDbIdentityRepository(table=table, user_pool_id=config.user_pool_id))


@logger.inject_lambda_context
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, list[dict[str, str]]]:
    return handle(event, _build_port())
