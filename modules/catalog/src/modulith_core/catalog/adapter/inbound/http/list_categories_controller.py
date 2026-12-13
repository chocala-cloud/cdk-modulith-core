import json
from collections.abc import Mapping, Sequence
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types

from modulith_core.catalog.domain.model.category import Category
from modulith_core.catalog.domain.port.inbound.list_categories_port import ListCategoriesPort


def handle(port: ListCategoriesPort) -> Response[str]:
    categories = port.handle()
    return _response(200, [_to_category_body(category) for category in categories])


def _to_category_body(category: Category) -> dict[str, Any]:
    return {
        "code": category.code,
        "name": category.name,
        "kinds": [{"code": kind.code, "name": kind.name} for kind in category.kinds],
    }


def _response(status_code: int, body: Sequence[Mapping[str, Any]]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
