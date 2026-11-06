import json
from pathlib import Path

import pytest
from aws_lambda_powertools.utilities.parser.models import APIGatewayProxyEventV2Model, SqsModel
from pydantic import BaseModel

from modulith_core.identity.adapter.inbound.invoke.create_identity_handler import CreateIdentityRequest

pytestmark = pytest.mark.unit

_TESTS = Path(__file__).resolve().parents[1]
_FIXTURES = sorted(_TESTS.glob("*/events/*.json"))
_MODELS: dict[str, type[BaseModel]] = {
    "http_api_v2": APIGatewayProxyEventV2Model,
    "sqs": SqsModel,
    "invoke_create_identity": CreateIdentityRequest,
}


def test_event_fixtures_exist() -> None:
    assert _FIXTURES, "no tests/*/events/*.json: the validation below would be vacuous"


@pytest.mark.parametrize("fixture", _FIXTURES, ids=lambda path: str(path.relative_to(_TESTS)))
def test_event_fixture_matches_its_model(fixture: Path) -> None:
    models = [model for prefix, model in _MODELS.items() if fixture.stem.startswith(prefix)]
    assert models, f"no model registered for {fixture.name}"

    models[0].model_validate(json.loads(fixture.read_text()))
