from typing import Protocol


class UserDirectory(Protocol):
    def get_email(self, username: str) -> str:
        """Raises UserNotFoundError when the user pool has no such user or the user has no email."""
        ...
