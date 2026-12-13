import pytest

from modulith_core.catalog.lambdas import http_function
from tests.support.catalog.stubs import ListValuesPortStub
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-catalog-http-development")


def test_list_values_answers_200_with_each_value_and_where_it_can_be_assigned_as_a_bare_array(monkeypatch: pytest.MonkeyPatch) -> None:
    port = ListValuesPortStub()
    monkeypatch.setattr(http_function, "_build_list_values_port", lambda: port)

    response = http_function.handler(load_event("integration", "http_api_v2_list_values"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "list_values_200")
    assert port.calls == 1
