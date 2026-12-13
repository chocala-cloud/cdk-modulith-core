from functools import lru_cache
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.catalog.adapter.inbound.http import list_categories_controller, list_plans_controller, list_values_controller
from modulith_core.catalog.domain.port.inbound.list_categories_port import ListCategoriesPort
from modulith_core.catalog.domain.port.inbound.list_plans_port import ListPlansPort
from modulith_core.catalog.domain.port.inbound.list_values_port import ListValuesPort

logger = Logger()
app = APIGatewayHttpResolver()


@lru_cache(maxsize=1)
def _build_list_categories_port() -> ListCategoriesPort:
    from modulith_core.catalog.domain.usecase.list_categories_use_case import ListCategoriesUseCase

    return ListCategoriesUseCase()


@lru_cache(maxsize=1)
def _build_list_values_port() -> ListValuesPort:
    from modulith_core.catalog.domain.usecase.list_values_use_case import ListValuesUseCase

    return ListValuesUseCase()


@lru_cache(maxsize=1)
def _build_list_plans_port() -> ListPlansPort:
    from modulith_core.catalog.domain.usecase.list_plans_use_case import ListPlansUseCase

    return ListPlansUseCase()


@app.get("/v1/organizations/categories")
def list_categories() -> Response[str]:
    return list_categories_controller.handle(_build_list_categories_port())


@app.get("/v1/values")
def list_values() -> Response[str]:
    return list_values_controller.handle(_build_list_values_port())


@app.get("/v1/plans")
def list_plans() -> Response[str]:
    return list_plans_controller.handle(_build_list_plans_port())


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return app.resolve(event, context)
