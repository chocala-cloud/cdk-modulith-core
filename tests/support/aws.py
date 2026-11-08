from typing import TYPE_CHECKING

import boto3

if TYPE_CHECKING:
    from mypy_boto3_cognito_idp import CognitoIdentityProviderClient
    from mypy_boto3_dynamodb import DynamoDBClient, DynamoDBServiceResource
    from mypy_boto3_dynamodbstreams import DynamoDBStreamsClient

TEST_REGION = "eu-west-1"
_KEY_ID = "test"
_SECRET = "test"  # noqa: S105 - fake credential for local emulators


def create_dynamodb_client(endpoint: str) -> DynamoDBClient:
    return boto3.client("dynamodb", endpoint_url=endpoint, region_name=TEST_REGION, aws_access_key_id=_KEY_ID, aws_secret_access_key=_SECRET)


def create_dynamodb_resource(endpoint: str) -> DynamoDBServiceResource:
    return boto3.resource("dynamodb", endpoint_url=endpoint, region_name=TEST_REGION, aws_access_key_id=_KEY_ID, aws_secret_access_key=_SECRET)


def create_dynamodb_streams_client(endpoint: str) -> DynamoDBStreamsClient:
    return boto3.client("dynamodbstreams", endpoint_url=endpoint, region_name=TEST_REGION, aws_access_key_id=_KEY_ID, aws_secret_access_key=_SECRET)


def create_cognito_client(endpoint: str) -> CognitoIdentityProviderClient:
    return boto3.client("cognito-idp", endpoint_url=endpoint, region_name=TEST_REGION, aws_access_key_id=_KEY_ID, aws_secret_access_key=_SECRET)
