from dataclasses import dataclass
from typing import TYPE_CHECKING

from modulith_core.identity.domain.model.errors import UserNotFoundError
from modulith_core.identity.domain.port.outbound.user_directory import UserDirectory

if TYPE_CHECKING:
    from mypy_boto3_cognito_idp import CognitoIdentityProviderClient


@dataclass(frozen=True)
class CognitoUserDirectory(UserDirectory):
    client: CognitoIdentityProviderClient
    user_pool_id: str

    def get_email(self, username: str) -> str:
        try:
            response = self.client.admin_get_user(UserPoolId=self.user_pool_id, Username=username)
        except self.client.exceptions.UserNotFoundException as error:
            raise UserNotFoundError(f"user {username!r} not found in {self.user_pool_id}") from error

        for attribute in response.get("UserAttributes", []):
            if attribute["Name"] == "email" and "Value" in attribute:
                return attribute["Value"]
        raise UserNotFoundError(f"user {username!r} has no email")
