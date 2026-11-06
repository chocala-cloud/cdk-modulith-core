import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Self


class MissingConfigError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AppConfig:
    persons_table_name: str
    dynamodb_endpoint_url: str | None = None

    @classmethod
    def load(cls, env: Mapping[str, str] = os.environ) -> Self:
        try:
            return cls(persons_table_name=env["PERSONS_TABLE_NAME"], dynamodb_endpoint_url=env.get("DYNAMODB_ENDPOINT_URL"))
        except KeyError as exc:
            raise MissingConfigError(f"environment variable {exc.args[0]} is not set") from exc
