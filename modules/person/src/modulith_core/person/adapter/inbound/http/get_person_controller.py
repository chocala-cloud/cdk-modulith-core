import json
from collections.abc import Mapping
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model

from modulith_core.person.adapter.inbound.http.person_body import to_person_body
from modulith_core.person.adapter.inbound.http.user_context import UserContext
from modulith_core.person.domain.model.errors import PersonNotFoundError
from modulith_core.person.domain.model.person import IdentityId
from modulith_core.person.domain.port.inbound.get_person_port import GetPersonInputValue, GetPersonPort


def handle(event: dict[str, Any], port: GetPersonPort) -> Response[str]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)
    try:
        person = port.handle(GetPersonInputValue(identity_id=IdentityId(user_context.identity_id)))
    except PersonNotFoundError:
        # The web sends the user to the person step only on this code: a bare 404 is the API's own, for an unknown route
        return _response(404, {"code": "person_not_found", "message": "person not found"})

    return _response(200, to_person_body(person))


def _response(status_code: int, body: Mapping[str, Any]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
