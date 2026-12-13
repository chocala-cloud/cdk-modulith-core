import json
from collections.abc import Mapping, Sequence
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types

from modulith_core.catalog.domain.model.plan import Plan
from modulith_core.catalog.domain.port.inbound.list_plans_port import ListPlansPort


def handle(port: ListPlansPort) -> Response[str]:
    plans = port.handle()
    return _response(200, [_to_plan_body(plan) for plan in plans])


def _to_plan_body(plan: Plan) -> dict[str, Any]:
    entitlements = plan.entitlements
    return {
        "code": plan.code,
        "name": plan.name,
        "entitlements": {
            "maxPeople": entitlements.max_people,
            "kudosCap": entitlements.kudos_cap,
            "maxValues": entitlements.max_values,
            "teamValues": entitlements.team_values,
            "maxTeams": entitlements.max_teams,
            "maxFreeOrganizations": entitlements.max_free_organizations,
        },
    }


def _response(status_code: int, body: Sequence[Mapping[str, Any]]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
