from typing import Protocol

from src.domain.entities.user import (
    NewUser,
    TokenPair,
    User,
    UserCredentials,
    UserPermission,
    UserSession,
)


class UserRepository(Protocol):
    def insert_user(self, new_user: NewUser) -> User:
        """Raises EmailAlreadyUsedError when the email is taken."""
        ...

    def get_credentials_by_email(self, email: str) -> UserCredentials | None: ...

    def get_permission(self, user_id: int) -> UserPermission | None: ...

    def get_session(self, user_id: int) -> UserSession | None: ...

    def save_session(self, user_id: int, token: TokenPair) -> None:
        """Creates the user's session, replacing any existing one."""
        ...

    def delete_session(self, user_id: int) -> None: ...
