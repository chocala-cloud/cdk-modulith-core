import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self


class MissingConfigError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AppConfig:
    organizations_table_name: str
    organization_slugs_table_name: str
    members_table_name: str
    subscriber_counters_table_name: str
    dynamodb_endpoint_url: str | None = None

    @classmethod
    def load(cls, env: Mapping[str, str] = os.environ) -> Self:
        try:
            return cls(
                organizations_table_name=env["ORGANIZATIONS_TABLE_NAME"],
                organization_slugs_table_name=env["ORGANIZATION_SLUGS_TABLE_NAME"],
                members_table_name=env["MEMBERS_TABLE_NAME"],
                subscriber_counters_table_name=env["SUBSCRIBER_COUNTERS_TABLE_NAME"],
                dynamodb_endpoint_url=env.get("DYNAMODB_ENDPOINT_URL"),
            )
        except KeyError as exc:
            raise MissingConfigError(f"environment variable {exc.args[0]} is not set") from exc
