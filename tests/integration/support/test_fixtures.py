from pathlib import Path

import pytest

from tests.support.fixtures import require_container_layer

pytestmark = pytest.mark.integration

_TESTS = Path(__file__).resolve().parents[2]


def test_require_container_layer_refuses_a_unit_test() -> None:
    unit_test = _TESTS / "unit" / "person" / "domain" / "usecase" / "test_create_person_use_case.py"

    with pytest.raises(RuntimeError, match=r"^test_create_person_use_case\.py: a unit test never uses a container$"):
        require_container_layer(unit_test)


def test_require_container_layer_accepts_an_integration_test() -> None:
    require_container_layer(Path(__file__))
