import json
from pathlib import Path

import pytest
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model, SqsModel
from pydantic import BaseModel, ValidationError

from modulith_core.identity.adapter.inbound.invoke.create_identity_handler import CreateIdentityRequest

pytestmark = pytest.mark.integration

_TESTS = Path(__file__).resolve().parents[1]
_MODELS: dict[str, type[BaseModel]] = {
    "http_api_v2": APIGatewayProxyEventV2Model,
    "sqs": SqsModel,
    "invoke_create_identity": CreateIdentityRequest,
}
_INVALID_ON_PURPOSE = {"invoke_create_identity_without_username.json": r"username"}
_FIXTURES = sorted(path for path in _TESTS.glob("*/fixtures/events/*.json") if not path.name.endswith("_bodies.json"))
_VALID = [path for path in _FIXTURES if path.name not in _INVALID_ON_PURPOSE]
_INVALID = [path for path in _FIXTURES if path.name in _INVALID_ON_PURPOSE]


def _to_id(path: Path) -> str:
    return str(path.relative_to(_TESTS))


def _get_model(fixture: Path) -> type[BaseModel]:
    models = [model for prefix, model in _MODELS.items() if fixture.stem.startswith(prefix)]
    assert models, f"no model registered for {fixture.name}"
    return models[0]


def test_event_fixtures_exist() -> None:
    assert _VALID, "no tests/*/fixtures/events/*.json: the validation below would be vacuous"
    assert {path.name for path in _INVALID} == set(_INVALID_ON_PURPOSE), "an invalid-on-purpose fixture is missing"


@pytest.mark.parametrize("fixture", _VALID, ids=_to_id)
def test_event_fixture_matches_its_model(fixture: Path) -> None:
    _get_model(fixture).model_validate(json.loads(fixture.read_text()))


@pytest.mark.parametrize("fixture", _INVALID, ids=_to_id)
def test_invalid_event_fixture_fails_its_model(fixture: Path) -> None:
    with pytest.raises(ValidationError, match=_INVALID_ON_PURPOSE[fixture.name]):
        _get_model(fixture).model_validate(json.loads(fixture.read_text()))
