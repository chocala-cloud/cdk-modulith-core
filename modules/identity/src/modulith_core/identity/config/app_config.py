import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self


class MissingConfigError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AppConfig:
    identities_table_name: str
    user_pool_id: str
    dynamodb_endpoint_url: str | None = None
    cognito_endpoint_url: str | None = None

    @classmethod
    def load(cls, env: Mapping[str, str] = os.environ) -> Self:
        try:
            return cls(
                identities_table_name=env["IDENTITIES_TABLE_NAME"],
                user_pool_id=env["USER_POOL_ID"],
                dynamodb_endpoint_url=env.get("DYNAMODB_ENDPOINT_URL"),
                cognito_endpoint_url=env.get("COGNITO_ENDPOINT_URL"),
            )
        except KeyError as exc:
            raise MissingConfigError(f"environment variable {exc.args[0]} is not set") from exc
