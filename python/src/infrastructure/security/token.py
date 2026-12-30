from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from src.domain.entities.user import TokenClaims
from src.domain.errors import AuthenticationError

ALGORITHM = "HS256"
AUDIENCE = ["user", "admin"]
ACCESS = "access-token"
REFRESH = "refresh-token"


class JwtTokenService:
    def __init__(
        self, secret_key: str, issuer: str, access_expires: int, refresh_expires: int
    ) -> None:
        self._secret_key = secret_key
        self._issuer = issuer
        self._access_lifetime = timedelta(seconds=access_expires)
        self._refresh_lifetime = timedelta(seconds=refresh_expires)

    def issue_access(self, user_id: int) -> str:
        return self._sign(user_id, ACCESS, datetime.now(UTC) + self._access_lifetime)

    def issue_refresh(self, user_id: int, expires_at: datetime | None = None) -> str:
        return self._sign(
            user_id, REFRESH, expires_at or datetime.now(UTC) + self._refresh_lifetime
        )

    def parse_access(self, token: str) -> TokenClaims:
        return self._parse(token, ACCESS)

    def parse_refresh(self, token: str) -> TokenClaims:
        return self._parse(token, REFRESH)

    def _sign(self, user_id: int, subject: str, expires_at: datetime) -> str:
        now = datetime.now(UTC)
        payload = {
            "claims": {"id": user_id},
            "iss": self._issuer,
            "sub": subject,
            "aud": AUDIENCE,
            "exp": expires_at,
            "nbf": now,
            "iat": now,
            # Without this, two tokens issued within the same second are identical.
            "jti": uuid4().hex,
        }
        return jwt.encode(payload, self._secret_key, algorithm=ALGORITHM)

    def _parse(self, token: str, subject: str) -> TokenClaims:
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[ALGORITHM],
                audience=AUDIENCE,
                issuer=self._issuer,
                subject=subject,
                options={"require": ["exp", "sub"]},
            )
            return TokenClaims(
                user_id=int(payload["claims"]["id"]),
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
        except jwt.ExpiredSignatureError as error:
            raise AuthenticationError("token had expired") from error
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as error:
            raise AuthenticationError("token is invalid") from error
