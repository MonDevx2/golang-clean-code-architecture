import re
from dataclasses import dataclass, field
from datetime import datetime

EMAIL_PATTERN = re.compile(r"[\w.-]+@([\w-]+\.)+[\w-]{2,}", re.ASCII)


def is_email(value: str) -> bool:
    return EMAIL_PATTERN.fullmatch(value) is not None


@dataclass(frozen=True)
class User:
    id: int
    email: str
    first_name: str
    last_name: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class NewUser:
    email: str
    first_name: str
    last_name: str
    password_hash: str = field(repr=False)


@dataclass(frozen=True)
class UserCredentials:
    user: User
    password_hash: str = field(repr=False)


@dataclass(frozen=True)
class UserPermission:
    user_id: int
    permission: str


@dataclass(frozen=True)
class TokenPair:
    access: str = field(repr=False)
    refresh: str = field(repr=False)


@dataclass(frozen=True)
class UserSession:
    """A logged-in user together with the tokens currently valid for them."""

    user: User
    token: TokenPair


@dataclass(frozen=True)
class AuthenticatedUser:
    user: User
    permission: UserPermission | None


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    expires_at: datetime
