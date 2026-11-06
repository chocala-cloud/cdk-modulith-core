import pytest

from modulith_core.identity.config.app_config import AppConfig, MissingConfigError

pytestmark = pytest.mark.unit

_ENV = {"IDENTITIES_TABLE_NAME": "identities", "USER_POOL_ID": "eu-west-1_Test"}


def test_load_reads_the_table_and_the_user_pool() -> None:
    assert AppConfig.load(_ENV) == AppConfig(identities_table_name="identities", user_pool_id="eu-west-1_Test")


def test_load_reads_the_local_endpoints() -> None:
    env = {**_ENV, "DYNAMODB_ENDPOINT_URL": "http://localhost:8000", "COGNITO_ENDPOINT_URL": "http://localhost:9229"}

    config = AppConfig.load(env)

    assert (config.dynamodb_endpoint_url, config.cognito_endpoint_url) == ("http://localhost:8000", "http://localhost:9229")


@pytest.mark.parametrize("missing", ["IDENTITIES_TABLE_NAME", "USER_POOL_ID"])
def test_load_without_a_required_variable_fails(missing: str) -> None:
    env = {name: value for name, value in _ENV.items() if name != missing}

    with pytest.raises(MissingConfigError, match=rf"^environment variable {missing} is not set$") as error:
        AppConfig.load(env)

    assert isinstance(error.value.__cause__, KeyError)
