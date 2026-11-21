from pydantic import BaseModel, Field


class UserContext(BaseModel):
    identity_id: str = Field(alias="identityId", min_length=1)
