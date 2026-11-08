from typing import TYPE_CHECKING

import httpx
import pytest
from botocore.exceptions import ClientError

from tests.support.aws import create_cognito_client
from tests.support.containers import DynamoDbLocal, WireMock
from tests.support.fixtures import build_fixture_path, load_json

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.integration


@pytest.mark.dynamodb_items("identities", "ana.json")
def test_dynamodb_items_are_in_the_table_when_the_test_starts(identities_table: Table) -> None:
    items = identities_table.scan()["Items"]

    assert items == load_json("integration", "dynamodb", "identities", "ana.json")


def test_reset_empties_every_table(dynamodb: DynamoDbLocal) -> None:
    dynamodb.load_items("identities", build_fixture_path("integration", "dynamodb", "identities", "ana.json"))
    dynamodb.load_items("persons", build_fixture_path("integration", "dynamodb", "persons", "ana.json"))

    dynamodb.reset()

    assert (dynamodb.table("identities").scan()["Items"], dynamodb.table("persons").scan()["Items"]) == ([], [])


@pytest.mark.dynamodb_items("persons", "ana.json")
def test_open_stream_reads_only_what_is_written_after_it_opens(dynamodb: DynamoDbLocal) -> None:
    stream = dynamodb.open_stream("persons")

    dynamodb.load_items("persons", build_fixture_path("integration", "dynamodb", "persons", "ana_minimal.json"))

    assert [record["eventName"] for record in stream.read_records()] == ["MODIFY"]


def test_load_items_of_a_missing_file_fails_with_its_path(dynamodb: DynamoDbLocal) -> None:
    missing = build_fixture_path("integration", "dynamodb", "identities", "nobody.json")

    with pytest.raises(FileNotFoundError, match=r"identities/nobody\.json"):
        dynamodb.load_items("identities", missing)


def test_load_items_of_an_invalid_item_fails_with_its_path(dynamodb: DynamoDbLocal) -> None:
    invalid = build_fixture_path("integration", "dynamodb", "identities", "without_key.json")

    with pytest.raises(ClientError, match=r"identities/without_key\.json"):
        dynamodb.load_items("identities", invalid)


def test_load_stubs_of_a_rejected_mapping_fails_with_its_path(wiremock: WireMock) -> None:
    rejected = build_fixture_path("integration", "wiremock", "rejected_mapping.json")

    with pytest.raises(httpx.HTTPStatusError, match=r"wiremock/rejected_mapping\.json"):
        wiremock.load_stubs(rejected)


@pytest.mark.wiremock_stubs("cognito/admin_get_user_ana.json")
def test_wiremock_stubs_answer_when_the_test_starts(wiremock: WireMock) -> None:
    client = create_cognito_client(wiremock.endpoint)

    user = client.admin_get_user(UserPoolId="eu-west-1_Test", Username="ana")

    assert user["Username"] == "ana"


def test_wiremock_reset_removes_every_mapping(wiremock: WireMock) -> None:
    wiremock.load_stubs(build_fixture_path("integration", "wiremock", "cognito", "admin_get_user_ana.json"))

    wiremock.reset()

    assert httpx.get(f"{wiremock.endpoint}/__admin/mappings").json()["mappings"] == []
