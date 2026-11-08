import json
from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest

from modulith_core.person.config.app_config import MissingConfigError
from modulith_core.person.lambdas import create_person_function
from tests.support.events import load_event
from tests.support.lambda_context import create_lambda_context

if TYPE_CHECKING:
    from mypy_boto3_dynamodb.service_resource import Table

pytestmark = pytest.mark.functional

_CONTEXT = create_lambda_context("modulith-core-person-create-person-development")


@pytest.fixture(autouse=True)
def fresh_wiring() -> Iterator[None]:
    # handler caches its port for the life of the process; each test wires from its own environment
    create_person_function._build_port.cache_clear()
    yield
    create_person_function._build_port.cache_clear()


@pytest.mark.usefixtures("person_environment")
def test_create_person_stores_the_person_under_the_derived_id(persons_table: Table) -> None:
    response = create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CONTEXT)

    body = json.loads(response["body"])
    item = persons_table.get_item(Key={"personId": "01JC5Z8Y6QXD2PHWEXH1FBKA6G"})["Item"]
    assert response["statusCode"] == 201
    assert (body["personId"], body["identityId"], body["firstName"], body["nationality"], body["email"]) == (
        "01JC5Z8Y6QXD2PHWEXH1FBKA6G",
        "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        "Ana",
        "ES",
        "ana@avila-labs.dev",
    )
    assert (item["identityId"], item["travelDocs"], item["phones"], item["addresses"]) == (
        "01JC5Z8Y6Q7K3M2N1P0R9S8T7V",
        body["travelDocs"],
        body["phones"],
        body["addresses"],
    )


@pytest.mark.usefixtures("person_environment")
def test_create_person_twice_answers_409_and_keeps_one_person(persons_table: Table) -> None:
    create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CONTEXT)

    response = create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CONTEXT)

    assert response["statusCode"] == 409
    assert len(persons_table.scan()["Items"]) == 1


@pytest.mark.usefixtures("person_environment")
def test_create_person_without_table_name_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PERSONS_TABLE_NAME")

    with pytest.raises(MissingConfigError, match=r"^environment variable PERSONS_TABLE_NAME is not set$"):
        create_person_function.handler(load_event("functional", "http_api_v2_create_person"), _CONTEXT)
