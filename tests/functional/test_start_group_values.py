from typing import Any

import pytest

from modulith_core.catalog.adapter.inbound.internal.catalog_internal_client import EntitlementsResponse
from modulith_core.catalog.config.catalog_internal_client_config import build_catalog_internal_client
from modulith_core.catalog.lambdas import http_function
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-catalog-http-development")


def _get(route: str) -> dict[str, Any]:
    return to_json_response(http_function.handler(load_event("functional", f"http_api_v2_{route}"), _CONTEXT))


def _is_offered(value: dict[str, Any], category: str, kind: str, plan: str) -> bool:
    is_offered_to_the_group = category in value["categories"] or kind in value["kinds"]
    return is_offered_to_the_group and plan in value["plans"]


def test_start_group_values_gives_each_kind_the_values_the_onboarding_offered_it() -> None:
    categories = _get("list_categories")["body"]
    values = _get("list_values")["body"]
    client = build_catalog_internal_client()

    offered: dict[str, list[str]] = {}
    started: dict[str, list[str]] = {}
    for category in categories:
        for kind in category["kinds"]:
            offered[kind["code"]] = [value["code"] for value in values if _is_offered(value, category["code"], kind["code"], "FREE")]
            started[kind["code"]] = [value.code for value in client.list_assignable_values(category["code"], kind["code"], "FREE")]

    assert len(started) == 9
    assert started == offered


def test_start_group_values_reads_the_entitlements_of_the_plan_the_onboarding_shows() -> None:
    plan = _get("list_plans")["body"][0]

    entitlements = build_catalog_internal_client().get_entitlements(plan["code"])

    assert entitlements == EntitlementsResponse(max_people=5, kudos_cap=10, max_values=5, team_values=False, max_teams=1, max_free_organizations=1)
