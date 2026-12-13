import pytest

from modulith_core.organizations.config.app_config import AppConfig, MissingConfigError

pytestmark = pytest.mark.unit

_TABLES = {
    "ORGANIZATIONS_TABLE_NAME": "organizations",
    "ORGANIZATION_SLUGS_TABLE_NAME": "organization-slugs",
    "MEMBERS_TABLE_NAME": "members",
    "SUBSCRIBER_COUNTERS_TABLE_NAME": "subscriber-counters",
}


def test_load_reads_the_tables() -> None:
    assert AppConfig.load(_TABLES) == AppConfig(
        organizations_table_name="organizations",
        organization_slugs_table_name="organization-slugs",
        members_table_name="members",
        subscriber_counters_table_name="subscriber-counters",
    )


def test_load_reads_the_local_endpoint() -> None:
    config = AppConfig.load({**_TABLES, "DYNAMODB_ENDPOINT_URL": "http://localhost:8000"})

    assert config.dynamodb_endpoint_url == "http://localhost:8000"


@pytest.mark.parametrize("missing", list(_TABLES))
def test_load_without_a_table_fails(missing: str) -> None:
    tables = {name: value for name, value in _TABLES.items() if name != missing}

    with pytest.raises(MissingConfigError, match=rf"^environment variable {missing} is not set$") as error:
        AppConfig.load(tables)

    assert isinstance(error.value.__cause__, KeyError)
