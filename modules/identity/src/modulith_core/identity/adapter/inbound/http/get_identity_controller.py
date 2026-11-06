import json
from collections.abc import Mapping
from typing import Any

from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from pydantic import BaseModel, Field

from modulith_core.identity.domain.model.errors import IdentityNotFoundError, UserNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityPort


class UserContext(BaseModel):
    identity_id: str = Field(alias="identityId", min_length=1)


def handle(event: dict[str, Any], port: GetIdentityPort) -> dict[str, Any]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)

    try:
        profile = port.handle(IdentityId(user_context.identity_id))
    except IdentityNotFoundError:
        return _response(404, {"message": "identity not found"})
    except UserNotFoundError:
        return _response(404, {"message": "user not found"})
    return _response(200, {"identityId": profile.identity_id, "personId": profile.person_id, "email": profile.email})


def _response(status_code: int, body: Mapping[str, Any]) -> dict[str, Any]:
    return {"statusCode": status_code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}
