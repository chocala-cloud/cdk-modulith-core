import pytest

from modulith_core.catalog.lambdas import http_function
from tests.support.catalog.stubs import ListCategoriesPortStub
from tests.support.expected import to_json_response
from tests.support.fixtures import load_event, load_response
from tests.support.lambda_context import create_lambda_context

pytestmark = pytest.mark.integration

_CONTEXT = create_lambda_context("modulith-core-catalog-http-development")


def test_list_categories_answers_200_with_the_categories_and_their_kinds_as_a_bare_array(monkeypatch: pytest.MonkeyPatch) -> None:
    port = ListCategoriesPortStub()
    monkeypatch.setattr(http_function, "_build_list_categories_port", lambda: port)

    response = http_function.handler(load_event("integration", "http_api_v2_list_categories"), _CONTEXT)

    assert to_json_response(response) == load_response("integration", "list_categories_200")
    assert port.calls == 1
