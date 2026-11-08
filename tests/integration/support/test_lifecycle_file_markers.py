from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = [pytest.mark.integration, pytest.mark.dynamodb_items("identities", "ana.json")]


@pytest.mark.dynamodb_items("persons", "ana.json")
def test_file_and_test_markers_add_up(identities_table: Table, persons_table: Table) -> None:
    counts = (len(identities_table.scan()["Items"]), len(persons_table.scan()["Items"]))

    assert counts == (1, 1)
