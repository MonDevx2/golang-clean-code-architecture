from datetime import datetime
from typing import Protocol

from src.domain.entities.user import TokenClaims


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, password_hash: str) -> bool: ...


class TokenService(Protocol):
    def issue_access(self, user_id: int) -> str: ...

    def issue_refresh(self, user_id: int, expires_at: datetime | None = None) -> str:
        """Pass expires_at to rotate a token without extending the login."""
        ...

    def parse_access(self, token: str) -> TokenClaims:
        """Raises AuthenticationError when the token is not a valid access token."""
        ...

    def parse_refresh(self, token: str) -> TokenClaims:
        """Raises AuthenticationError when the token is not a valid refresh token."""
        ...
