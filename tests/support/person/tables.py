from typing import TYPE_CHECKING

from aws_cdk import Environment

from infra.stacks.person_data_stack import PersonDataStack
from tests.support.cdk_app import create_app
from tests.support.dynamodb import create_table
from tests.support.factory.config import TEST_ACCOUNT, create_config

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table


def create_persons_table(endpoint: str) -> Table:
    config = create_config()
    data_stack = PersonDataStack(
        create_app(),
        "ModulithCorePersonData-development",
        environment_config=config,
        env=Environment(account=TEST_ACCOUNT, region=config.region),
    )
    return create_table(endpoint, data_stack)
