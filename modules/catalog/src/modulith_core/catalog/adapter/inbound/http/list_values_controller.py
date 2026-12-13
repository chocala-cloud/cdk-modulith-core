import json
from collections.abc import Mapping, Sequence
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types

from modulith_core.catalog.domain.model.value import Value
from modulith_core.catalog.domain.port.inbound.list_values_port import ListValuesPort


def handle(port: ListValuesPort) -> Response[str]:
    values = port.handle()
    return _response(200, [_to_value_body(value) for value in values])


def _to_value_body(value: Value) -> dict[str, Any]:
    return {
        "code": value.code,
        "name": value.name,
        "description": value.description,
        "categories": list(value.categories),
        "kinds": list(value.kinds),
        "plans": list(value.plans),
    }


def _response(status_code: int, body: Sequence[Mapping[str, Any]]) -> Response[str]:
    return Response(status_code=status_code, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))
