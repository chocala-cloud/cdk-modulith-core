import pytest

from modulith_core.person.config.app_config import AppConfig, MissingConfigError

pytestmark = pytest.mark.unit


def test_load_reads_the_table() -> None:
    assert AppConfig.load({"PERSONS_TABLE_NAME": "persons"}) == AppConfig(persons_table_name="persons")


def test_load_reads_the_local_endpoint() -> None:
    config = AppConfig.load({"PERSONS_TABLE_NAME": "persons", "DYNAMODB_ENDPOINT_URL": "http://localhost:8000"})

    assert config.dynamodb_endpoint_url == "http://localhost:8000"


def test_load_without_the_table_fails() -> None:
    with pytest.raises(MissingConfigError, match=r"^environment variable PERSONS_TABLE_NAME is not set$") as error:
        AppConfig.load({})

    assert isinstance(error.value.__cause__, KeyError)
