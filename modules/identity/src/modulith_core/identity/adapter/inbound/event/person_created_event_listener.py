from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.parser.models import EventBridgeModel, SqsModel
from pydantic import BaseModel, Field

from modulith_core.identity.domain.model.identity import IdentityId, PersonId
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue, LinkPersonToIdentityPort

logger = Logger(child=True)


class PersonCreatedDetail(BaseModel):
    person_id: str = Field(alias="personId", min_length=1)
    identity_id: str = Field(alias="identityId", min_length=1)


def handle(event: dict[str, Any], port: LinkPersonToIdentityPort) -> dict[str, list[dict[str, str]]]:
    batch = SqsModel.model_validate(event)

    failures: list[dict[str, str]] = []
    for record in batch.Records:
        try:
            _link_person_to_identity(record.body, port)
        except Exception:
            logger.exception("person.created was not linked", extra={"messageId": record.messageId})
            failures.append({"itemIdentifier": record.messageId})
    return {"batchItemFailures": failures}


def _link_person_to_identity(body: object, port: LinkPersonToIdentityPort) -> None:
    # Parsed per record, not in the batch model: one bad message must not fail the good ones
    if not isinstance(body, str):
        raise TypeError(f"SQS record body is {type(body).__name__}, not the raw EventBridge event")
    detail = PersonCreatedDetail.model_validate(EventBridgeModel.model_validate_json(body).detail)

    identity = port.handle(LinkPersonToIdentityInputValue(identity_id=IdentityId(detail.identity_id), person_id=PersonId(detail.person_id)))
    logger.info("person linked to identity", extra={"identityId": identity.identity_id, "personId": identity.person_id})
