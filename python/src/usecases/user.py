from hmac import compare_digest

from src.domain.entities.user import (
    AuthenticatedUser,
    NewUser,
    TokenPair,
    User,
    UserSession,
    is_email,
)
from src.domain.errors import AuthenticationError, InvalidInputError
from src.domain.repositories.user import UserRepository
from src.domain.services.security import PasswordHasher, TokenService


class UserUsecase:
    def __init__(
        self, users: UserRepository, passwords: PasswordHasher, tokens: TokenService
    ) -> None:
        self._users = users
        self._passwords = passwords
        self._tokens = tokens

    def register(self, email: str, password: str, first_name: str, last_name: str) -> User:
        if not is_email(email):
            raise InvalidInputError("email pattern is invalid")
        if not password:
            raise InvalidInputError("password is required")
        return self._users.insert_user(
            NewUser(
                email=email,
                first_name=first_name,
                last_name=last_name,
                password_hash=self._passwords.hash(password),
            )
        )

    def login(self, email: str, password: str) -> UserSession:
        credentials = self._users.get_credentials_by_email(email)
        # One message for both cases, so a caller cannot probe which emails exist.
        if credentials is None or not self._passwords.verify(password, credentials.password_hash):
            raise AuthenticationError("email or password is invalid")

        user = credentials.user
        token = TokenPair(
            access=self._tokens.issue_access(user.id),
            refresh=self._tokens.issue_refresh(user.id),
        )
        self._users.save_session(user.id, token)
        return UserSession(user=user, token=token)

    def refresh(self, refresh_token: str) -> UserSession:
        claims = self._tokens.parse_refresh(refresh_token)
        session = self._require_refresh_session(claims.user_id, refresh_token)
        token = TokenPair(
            access=self._tokens.issue_access(claims.user_id),
            refresh=self._tokens.issue_refresh(claims.user_id, claims.expires_at),
        )
        self._users.save_session(claims.user_id, token)
        return UserSession(user=session.user, token=token)

    def logout(self, refresh_token: str) -> None:
        claims = self._tokens.parse_refresh(refresh_token)
        self._require_refresh_session(claims.user_id, refresh_token)
        self._users.delete_session(claims.user_id)

    def authenticate(self, access_token: str) -> AuthenticatedUser:
        claims = self._tokens.parse_access(access_token)
        session = self._users.get_session(claims.user_id)
        if session is None or not compare_digest(session.token.access, access_token):
            raise AuthenticationError("user token not found")
        return AuthenticatedUser(
            user=session.user, permission=self._users.get_permission(claims.user_id)
        )

    def _require_refresh_session(self, user_id: int, refresh_token: str) -> UserSession:
        session = self._users.get_session(user_id)
        if session is None or not compare_digest(session.token.refresh, refresh_token):
            raise AuthenticationError("user token not found")
        return session
