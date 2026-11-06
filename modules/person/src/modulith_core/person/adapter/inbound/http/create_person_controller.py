import json
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError

from modulith_core.person.domain.model.errors import PersonAlreadyExistsError
from modulith_core.person.domain.model.person import IdentityId, Person
from modulith_core.person.domain.port.inbound.create_person_port import CreatePersonInputValue, CreatePersonPort


class UserContext(BaseModel):
    identity_id: str = Field(alias="identityId", min_length=1)


class CreatePersonBody(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr


def handle(event: dict[str, Any], port: CreatePersonPort) -> dict[str, Any]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)
    try:
        body = CreatePersonBody.model_validate_json(request.body if isinstance(request.body, str) else "")
    except ValidationError:
        return _response(400, {"message": "invalid request body"})

    try:
        person = port.handle(CreatePersonInputValue(identity_id=IdentityId(user_context.identity_id), name=body.name, email=body.email))
    except PersonAlreadyExistsError:
        return _response(409, {"message": "person already exists"})
    return _response(201, _to_body(person))


def _to_body(person: Person) -> dict[str, str]:
    return {
        "personId": person.person_id,
        "identityId": person.identity_id,
        "name": person.name,
        "email": person.email,
        "status": person.status.value,
        "createdAt": _to_timestamp(person.created_at),
        "updatedAt": _to_timestamp(person.updated_at),
    }


def _response(status_code: int, body: Mapping[str, Any]) -> dict[str, Any]:
    return {"statusCode": status_code, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def _to_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
