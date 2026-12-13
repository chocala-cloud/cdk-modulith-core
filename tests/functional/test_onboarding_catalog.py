from typing import Any

import pytest

from modulith_core.catalog.lambdas import http_function
from tests.support.expected import assert_matches, to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-catalog-http-development")


def _get(route: str) -> dict[str, Any]:
    return to_json_response(http_function.handler(load_event("functional", f"http_api_v2_{route}"), _CONTEXT))


def _find(items: list[dict[str, Any]], code: str) -> dict[str, Any]:
    return next(item for item in items if item["code"] == code)


def _is_offered(value: dict[str, Any], category: str, kind: str, plan: str) -> bool:
    is_offered_to_the_group = category in value["categories"] or kind in value["kinds"]
    return is_offered_to_the_group and plan in value["plans"]


def test_onboarding_catalog_serves_the_categories_values_and_plans_the_web_renders() -> None:
    categories = _get("list_categories")
    values = _get("list_values")
    plans = _get("list_plans")

    assert_matches(categories, load_response("functional", "list_categories_200"))
    assert_matches(values, load_response("functional", "list_values_200"))
    assert_matches(plans, load_response("functional", "list_plans_200"))


def test_onboarding_catalog_offers_a_company_on_the_free_plan_the_five_work_values() -> None:
    work = _find(_get("list_categories")["body"], "WORK")
    company = _find(work["kinds"], "COMPANY")
    free = _find(_get("list_plans")["body"], "FREE")

    values = _get("list_values")["body"]
    offered = [value["code"] for value in values if _is_offered(value, work["code"], company["code"], free["code"])]

    assert offered == ["OWNERSHIP", "CUSTOMER_FIRST", "TEAMWORK", "BOLD_IDEAS", "INTEGRITY"]
    assert len(offered) <= free["entitlements"]["maxValues"]
