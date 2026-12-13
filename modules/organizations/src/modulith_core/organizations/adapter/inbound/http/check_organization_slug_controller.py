import json
from collections.abc import Mapping
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model

from modulith_core.organizations.domain.model.errors import InvalidSlugError
from modulith_core.organizations.domain.model.slug import SlugStatus
from modulith_core.organizations.domain.port.inbound.check_organization_slug_port import CheckOrganizationSlugInputValue, CheckOrganizationSlugPort


def handle(event: dict[str, Any], port: CheckOrganizationSlugPort) -> Response[str]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    slug = (request.pathParameters or {}).get("slug", "")
    try:
        checked = port.handle(CheckOrganizationSlugInputValue(slug=slug))
    except InvalidSlugError as error:
        return _response(400, {"code": "slug_invalid", "message": str(error)})

    body: dict[str, Any] = {"slug": checked.slug, "status": checked.status.value}
    if checked.status is SlugStatus.TAKEN:
        body["suggestions"] = list(checked.suggestions)
    return _response(200, body)


def _response(status_code: int, body: Mapping[str, Any]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
