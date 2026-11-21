from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.integration, pytest.mark.dynamodb_items("persons", "ana.json")]


@pytest.mark.dynamodb_items("persons", "luis.json")
def test_file_and_test_markers_add_up(persons_table: Table) -> None:
    items = persons_table.scan()["Items"]

    assert len(items) == 2
