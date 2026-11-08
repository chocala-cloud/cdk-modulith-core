import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

_TOKEN = re.compile(r"<[^<>]*>")
_PATH = re.compile(r"<\$\.([A-Za-z0-9_.]+)>")


@dataclass(frozen=True)
class SynthesizedPipe:
    filter_patterns: tuple[Mapping[str, Any], ...]
    input_template: str
    source: str
    detail_type: str


def render_pipe_detail(pipe: SynthesizedPipe, record: Mapping[str, Any]) -> dict[str, Any] | None:
    _require_supported_filters(pipe.filter_patterns)
    if not any(_matches(pattern, record) for pattern in pipe.filter_patterns):
        return None
    _require_supported_template(pipe.input_template)
    rendered = pipe.input_template
    for path in _PATH.findall(pipe.input_template):
        rendered = rendered.replace(f"<$.{path}>", _get_string(record, path))
    detail: dict[str, Any] = json.loads(rendered)
    return detail


def _require_supported_filters(patterns: tuple[Mapping[str, Any], ...]) -> None:
    for pattern in patterns:
        for allowed in pattern.values():
            _require_exact_values(pattern, allowed)


def _require_exact_values(pattern: Mapping[str, Any], allowed: object) -> None:
    if not isinstance(allowed, list) or any(isinstance(value, (dict, list)) for value in allowed):
        raise ValueError(f"unsupported filter pattern {pattern!r}: only top-level fields with a list of exact values")


def _matches(pattern: Mapping[str, Any], record: Mapping[str, Any]) -> bool:
    return all(record.get(field) in allowed for field, allowed in pattern.items())


def _require_supported_template(template: str) -> None:
    for token in _TOKEN.findall(template):
        if not _PATH.fullmatch(token):
            raise ValueError(f"unsupported template token {token}")


def _get_string(record: Mapping[str, Any], path: str) -> str:
    value: Any = record
    for key in path.split("."):
        if not isinstance(value, Mapping) or key not in value:
            raise ValueError(f"<$.{path}> is not in the record")
        value = value[key]
    return str(value)
