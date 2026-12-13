from functools import lru_cache
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.event_handler import APIGatewayHttpResolver, Response
from aws_lambda_powertools.logging import correlation_paths
from aws_lambda_powertools.utilities.typing import LambdaContext

from modulith_core.organizations.adapter.inbound.http import (
    check_organization_slug_controller,
    create_organization_controller,
    list_person_organizations_controller,
)
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import CheckOrganizationSlugPort
from modulith_core.organizations.domain.port.inbound.create_organization_port import CreateOrganizationPort
from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import ListPersonOrganizationsPort
from modulith_core.organizations.domain.port.outbound.organization_repository import OrganizationRepository

logger = Logger()
app = APIGatewayHttpResolver()


@lru_cache(maxsize=1)
def _get_organization_repository() -> OrganizationRepository:
    import boto3

    from modulith_core.organizations.adapter.outbound.dynamodb.dynamodb_organization_repository import DynamoDbOrganizationRepository
    from modulith_core.organizations.config.app_config import AppConfig

    config = AppConfig.load()
    dynamodb = boto3.resource("dynamodb", endpoint_url=config.dynamodb_endpoint_url)
    return DynamoDbOrganizationRepository(
        organizations=dynamodb.Table(config.organizations_table_name),
        organization_slugs=dynamodb.Table(config.organization_slugs_table_name),
        members=dynamodb.Table(config.members_table_name),
        subscriber_counters=dynamodb.Table(config.subscriber_counters_table_name),
    )


@lru_cache(maxsize=1)
def _build_create_organization_port() -> CreateOrganizationPort:
    from modulith_core.organizations.adapter.outbound.internal.internal_person_client import InternalPersonClient
    from modulith_core.organizations.domain.usecase.create_organization_use_case import CreateOrganizationUseCase
    from modulith_core.person.config.person_internal_client_config import build_person_internal_client

    return CreateOrganizationUseCase(
        organization_repository=_get_organization_repository(),
        person_client=InternalPersonClient(person_internal_client=build_person_internal_client()),
    )


@lru_cache(maxsize=1)
def _build_check_organization_slug_port() -> CheckOrganizationSlugPort:
    from modulith_core.organizations.domain.usecase.check_organization_slug_use_case import CheckOrganizationSlugUseCase

    return CheckOrganizationSlugUseCase(organization_repository=_get_organization_repository())


@lru_cache(maxsize=1)
def _build_list_person_organizations_port() -> ListPersonOrganizationsPort:
    from modulith_core.organizations.domain.usecase.list_person_organizations_use_case import ListPersonOrganizationsUseCase

    return ListPersonOrganizationsUseCase(organization_repository=_get_organization_repository())


@app.post("/v1/organizations")
def create_organization() -> Response[str]:
    return create_organization_controller.handle(app.current_event.raw_event, _build_create_organization_port())


@app.get("/v1/organizations/slugs/<slug>")
def check_organization_slug(slug: str) -> Response[str]:
    return check_organization_slug_controller.handle(app.current_event.raw_event, _build_check_organization_slug_port())


@app.get("/v1/people/me/organizations")
def list_person_organizations() -> Response[str]:
    return list_person_organizations_controller.handle(app.current_event.raw_event, _build_list_person_organizations_port())


@logger.inject_lambda_context(correlation_id_path=correlation_paths.API_GATEWAY_HTTP)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    return app.resolve(event, context)
