from functools import lru_cache
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.identity.adapter.inbound.http.get_identity_controller import handle
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityPort

logger = Logger()


@lru_cache(maxsize=1)
def _build_port() -> GetIdentityPort:
    import boto3

    from modulith_core.identity.adapter.outbound.cognito.cognito_user_directory import CognitoUserDirectory
    from modulith_core.identity.adapter.outbound.dynamodb.dynamodb_identity_repository import DynamoDbIdentityRepository
    from modulith_core.identity.config.app_config import AppConfig
    from modulith_core.identity.domain.usecase.get_identity_use_case import GetIdentityUseCase

    config = AppConfig.load()
    table = boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url).Table(config.identities_table_name)
    cognito = boto3.client("cognito-idp", endpoint_url=config.cognito_endpoint_url)
    return GetIdentityUseCase(
        identity_repository=DynamoDbIdentityRepository(table=table, user_pool_id=config.user_pool_id),
        user_directory=CognitoUserDirectory(client=cognito, user_pool_id=config.user_pool_id),
    )


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return handle(event, _build_port())
