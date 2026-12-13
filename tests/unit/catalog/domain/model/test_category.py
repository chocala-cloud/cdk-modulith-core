import pytest

from modulith_core.catalog.domain.model.category import Kind, KindCode
from tests.support.factory.catalog import TEST_CATEGORY

pytestmark = pytest.mark.unit


def test_category_finds_its_kind_by_code() -> None:
    assert TEST_CATEGORY.find_kind("ESPORTS_TEAM") == Kind(code=KindCode.ESPORTS_TEAM, name="Esports team")


def test_category_finds_no_kind_of_another_category() -> None:
    assert TEST_CATEGORY.find_kind("COMPANY") is None
