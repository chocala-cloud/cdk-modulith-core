import pytest

from modulith_core.catalog.lambdas import http_function
from tests.support.catalog.stubs import ListCategoriesPortStub, ListPlansPortStub, ListValuesPortStub
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-catalog-http-development")


def test_http_function_answers_404_to_a_route_it_does_not_serve(monkeypatch: pytest.MonkeyPatch) -> None:
    list_categories_port = ListCategoriesPortStub()
    list_values_port = ListValuesPortStub()
    list_plans_port = ListPlansPortStub()
    monkeypatch.setattr(http_function, "_build_list_categories_port", lambda: list_categories_port)
    monkeypatch.setattr(http_function, "_build_list_values_port", lambda: list_values_port)
    monkeypatch.setattr(http_function, "_build_list_plans_port", lambda: list_plans_port)

    response = http_function.handler(load_event("integration", "http_api_v2_unknown_catalog_route"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "catalog_route_404")
    assert (list_categories_port.calls, list_values_port.calls, list_plans_port.calls) == (0, 0, 0)
