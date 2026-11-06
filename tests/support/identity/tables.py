from typing import TYPE_CHECKING

from aws_cdk import Environment

from infra.stacks.identity_data_stack import IdentityDataStack
from tests.support.cdk_app import create_app
from tests.support.dynamodb import create_table
from tests.support.factory.config import TEST_ACCOUNT, create_config

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

TEST_USER_POOL_ID = "eu-west-1_Test"


def create_identities_table(endpoint: str) -> Table:
    config = create_config()
    data_stack = IdentityDataStack(
        create_app(),
        "ModulithCoreIdentityData-development",
        environment_config=config,
        env=Environment(account=TEST_ACCOUNT, region=config.region),
    )
    return create_table(endpoint, data_stack)
