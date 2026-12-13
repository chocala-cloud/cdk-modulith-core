import json
import zoneinfo
from abc import abstractmethod
from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.utilities.parser import parse
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from pydantic.alias_generators import to_camel

from modulith_core.organizations.adapter.inbound.http.organization_body import to_organization_body
from modulith_core.organizations.adapter.inbound.http.user_context import UserContext
from modulith_core.organizations.domain.model.errors import (
    InvalidSlugError,
    OrganizationLimitReachedError,
    PersonNotFoundError,
    SlugReservedError,
    SlugTakenError,
)
from modulith_core.organizations.domain.model.organization import (
    Company,
    CompanySize,
    CompanyTeam,
    EsportsTeam,
    FriendsFamily,
    GroupKind,
    Other,
    SchoolClass,
    SportsTeam,
    Students,
    Volunteers,
)
from modulith_core.organizations.domain.model.person import IdentityId
from modulith_core.organizations.domain.port.inbound.create_organization_port import CreateOrganizationInputValue, CreateOrganizationPort


class _Body(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, str_strip_whitespace=True, extra="forbid")


class _KindDetailsBody(_Body):
    @abstractmethod
    def to_group_kind(self) -> GroupKind: ...


class CompanyDetailsBody(_KindDetailsBody):
    company: str | None = Field(default=None, min_length=1, max_length=100)
    size: CompanySize | None = None

    def to_group_kind(self) -> Company:
        return Company(company=self.company, size=self.size)


class CompanyTeamDetailsBody(_KindDetailsBody):
    company: str | None = Field(default=None, min_length=1, max_length=100)

    def to_group_kind(self) -> CompanyTeam:
        return CompanyTeam(company=self.company)


class SportsTeamDetailsBody(_KindDetailsBody):
    sport: str | None = Field(default=None, min_length=1, max_length=60)

    def to_group_kind(self) -> SportsTeam:
        return SportsTeam(sport=self.sport)


class EsportsTeamDetailsBody(_KindDetailsBody):
    game: str | None = Field(default=None, min_length=1, max_length=60)

    def to_group_kind(self) -> EsportsTeam:
        return EsportsTeam(game=self.game)


class StudentsDetailsBody(_KindDetailsBody):
    school: str | None = Field(default=None, min_length=1, max_length=100)

    def to_group_kind(self) -> Students:
        return Students(school=self.school)


class SchoolClassDetailsBody(_KindDetailsBody):
    course: str | None = Field(default=None, min_length=1, max_length=100)

    def to_group_kind(self) -> SchoolClass:
        return SchoolClass(course=self.course)


class VolunteersDetailsBody(_KindDetailsBody):
    cause: str | None = Field(default=None, min_length=1, max_length=100)

    def to_group_kind(self) -> Volunteers:
        return Volunteers(cause=self.cause)


class FriendsFamilyDetailsBody(_KindDetailsBody):
    def to_group_kind(self) -> FriendsFamily:
        return FriendsFamily()


class OtherDetailsBody(_KindDetailsBody):
    description: str | None = Field(default=None, min_length=1, max_length=200)

    def to_group_kind(self) -> Other:
        return Other(description=self.description)


_KIND_DETAILS_BODIES: Mapping[str, type[_KindDetailsBody]] = {
    Company.NAME: CompanyDetailsBody,
    CompanyTeam.NAME: CompanyTeamDetailsBody,
    SportsTeam.NAME: SportsTeamDetailsBody,
    EsportsTeam.NAME: EsportsTeamDetailsBody,
    Students.NAME: StudentsDetailsBody,
    SchoolClass.NAME: SchoolClassDetailsBody,
    Volunteers.NAME: VolunteersDetailsBody,
    FriendsFamily.NAME: FriendsFamilyDetailsBody,
    Other.NAME: OtherDetailsBody,
}


class CreateOrganizationBody(_Body):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)
    kind: str = Field(min_length=1, max_length=32)
    kind_details: dict[str, Any] = Field(default_factory=dict)
    time_zone: str = Field(min_length=1, max_length=64)

    @field_validator("time_zone")
    @classmethod
    def _to_known_time_zone(cls, time_zone: str) -> str:
        if time_zone not in _get_time_zones():
            raise ValueError(f"unknown time zone {time_zone!r}")
        return time_zone


@lru_cache(maxsize=1)
def _get_time_zones() -> frozenset[str]:
    return frozenset(zoneinfo.available_timezones())


def handle(event: dict[str, Any], port: CreateOrganizationPort) -> Response[str]:
    request = parse(event=event, model=APIGatewayProxyEventV2Model)
    authorizer = request.requestContext.authorizer
    user_context = UserContext.model_validate(authorizer.lambda_value if authorizer else None)
    try:
        body = CreateOrganizationBody.model_validate_json(request.body if isinstance(request.body, str) else "")
        kind = _KIND_DETAILS_BODIES[body.kind].model_validate(body.kind_details).to_group_kind()
    except ValidationError, KeyError:
        return _response(400, {"code": "invalid_request_body", "message": "invalid request body"})

    return _create_organization(port, _to_input_value(IdentityId(user_context.identity_id), body, kind, request.requestContext.requestId))


def _create_organization(port: CreateOrganizationPort, input_value: CreateOrganizationInputValue) -> Response[str]:
    try:
        organization = port.handle(input_value)
    except InvalidSlugError as error:
        return _response(400, {"code": "slug_invalid", "message": str(error)})
    except SlugReservedError as error:
        return _response(400, {"code": "slug_reserved", "message": str(error)})
    except PersonNotFoundError:
        return _response(403, {"code": "person_not_found", "message": "person not found"})
    except OrganizationLimitReachedError as error:
        return _response(403, {"code": "organization_limit_reached", "message": str(error)})
    except SlugTakenError as error:
        return _response(409, {"code": "slug_taken", "message": str(error), "suggestions": list(error.suggestions)})

    return _response(201, to_organization_body(organization))


def _to_input_value(identity_id: IdentityId, body: CreateOrganizationBody, kind: GroupKind, request_id: str) -> CreateOrganizationInputValue:
    return CreateOrganizationInputValue(
        identity_id=identity_id,
        name=body.name,
        slug=body.slug,
        kind=kind,
        time_zone=body.time_zone,
        correlation_id=request_id,
    )


def _response(status_code: int, body: Mapping[str, Any]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
