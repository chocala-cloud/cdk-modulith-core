from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from modulith_core.organizations.domain.model.organization import Organization


def to_organization_body(organization: Organization) -> dict[str, Any]:
    return {
        "orgId": organization.id,
        "slug": organization.slug,
        "name": organization.name,
        "category": organization.kind.CATEGORY.value,
        "kind": organization.kind.NAME,
        "kindDetails": {name: str(value) for name, value in asdict(organization.kind).items() if value is not None},
        "timeZone": organization.time_zone,
        "createdByPersonId": organization.created_by_person_id,
        "createdAt": _to_timestamp(organization.created_at),
    }


def _to_timestamp(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
