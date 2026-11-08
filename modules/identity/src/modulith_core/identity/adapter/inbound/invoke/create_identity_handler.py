from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from modulith_core.identity.domain.model.identity import UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue, CreateIdentityPort


class CreateIdentityRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    user_id: str = Field(alias="userId", min_length=1)
    username: str = Field(min_length=1)


def handle(event: dict[str, Any], port: CreateIdentityPort) -> dict[str, str | None]:
    request = CreateIdentityRequest.model_validate(event)

    identity = port.handle(CreateIdentityInputValue(user_id=UserId(request.user_id), username=request.username))
    return {
        "identityId": identity.identity_id,
        "userId": identity.user_id,
        "username": identity.username,
        "status": identity.status.value,
        "personId": identity.person_id,
        "createdAt": _to_timestamp(identity.created_at),
        "updatedAt": _to_timestamp(identity.updated_at),
    }


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
