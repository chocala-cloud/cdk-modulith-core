from pydantic import BaseModel, Field


class UserContext(BaseModel):
    identity_id: str = Field(alias="identityId", min_length=1)
    person_id: str | None = Field(default=None, alias="personId")
