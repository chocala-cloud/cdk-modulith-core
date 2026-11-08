import json
import re
from collections.abc import Mapping
from typing import Any

from ulid import ULID

ULID_PLACEHOLDER = "<ulid>"
TIMESTAMP_PLACEHOLDER = "<timestamp>"
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")


def to_json_response(response: Mapping[str, Any]) -> dict[str, Any]:
    return {**response, "body": json.loads(response["body"])}


def assert_matches(actual: object, expected: object) -> None:
    _assert_matches(actual, expected, "$")


def _assert_matches(actual: object, expected: object, path: str) -> None:
    if isinstance(expected, dict) and isinstance(actual, dict):
        _assert_dicts_match(actual, expected, path)
        return
    if isinstance(expected, list) and isinstance(actual, list):
        _assert_lists_match(actual, expected, path)
        return
    if expected == ULID_PLACEHOLDER:
        assert _is_ulid(actual), f"{path}: {actual!r} is not a ULID"
        return
    if expected == TIMESTAMP_PLACEHOLDER:
        assert _is_timestamp(actual), f"{path}: {actual!r} is not a timestamp"
        return
    assert _is_same_value(actual, expected), f"{path}: expected {expected!r}, got {actual!r}"


def _assert_dicts_match(actual: dict[Any, Any], expected: dict[Any, Any], path: str) -> None:
    assert actual.keys() == expected.keys(), f"{path}: keys {sorted(actual)} != {sorted(expected)}"
    for key, value in expected.items():
        _assert_matches(actual[key], value, f"{path}.{key}")


def _assert_lists_match(actual: list[Any], expected: list[Any], path: str) -> None:
    assert len(actual) == len(expected), f"{path}: length {len(actual)} != {len(expected)}"
    for index, value in enumerate(expected):
        _assert_matches(actual[index], value, f"{path}[{index}]")


def _is_same_value(actual: object, expected: object) -> bool:
    # Python takes True == 1 and 1.0 == 1; JSON does not
    return type(actual) is type(expected) and actual == expected


def _is_timestamp(value: object) -> bool:
    return isinstance(value, str) and _TIMESTAMP.fullmatch(value) is not None


def _is_ulid(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return str(ULID.from_str(value)) == value
    except ValueError:
        return False
