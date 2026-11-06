from typing import TYPE_CHECKING

import pytest

from tests.support.dynamodb import dynamodb_endpoint
from tests.support.identity.tables import create_identities_table
from tests.support.person.tables import create_persons_table

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

__all__ = ["dynamodb_endpoint"]


@pytest.fixture
def identities_table(dynamodb_endpoint: str) -> Table:
    return create_identities_table(dynamodb_endpoint)


@pytest.fixture
def persons_table(dynamodb_endpoint: str) -> Table:
    return create_persons_table(dynamodb_endpoint)
