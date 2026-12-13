import json
from collections.abc import Mapping
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model

from modulith_core.organizations.adapter.inbound.http.organization_body import to_organization_body
from modulith_core.organizations.adapter.inbound.http.user_context import UserContext
from modulith_core.organizations.domain.model.person import PersonId
from modulith_core.organizations.domain.port.inbound.list_person_organizations_port import (
    ListPersonOrganizationsInputValue,
    ListPersonOrganizationsPort,
)


def handle(event: dict[str, Any], port: ListPersonOrganizationsPort) -> Response[str]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)
    if not user_context.person_id:
        return _response(200, {"organizations": []})

    organizations = port.handle(ListPersonOrganizationsInputValue(person_id=PersonId(user_context.person_id)))
    return _response(200, {"organizations": [to_organization_body(organization) for organization in organizations]})


def _response(status_code: int, body: Mapping[str, Any]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
