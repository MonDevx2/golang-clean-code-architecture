from datetime import UTC, datetime, timedelta

import pytest

from src.domain.entities.user import (
    NewUser,
    TokenPair,
    User,
    UserCredentials,
    UserPermission,
    UserSession,
)
from src.domain.errors import AuthenticationError, EmailAlreadyUsedError, InvalidInputError
from src.infrastructure.security.password import BcryptPasswordHasher
from src.infrastructure.security.token import JwtTokenService
from src.usecases.user import UserUsecase

SECRET = "unit-test-secret-key-of-enough-length"


class InMemoryUserRepository:
    def __init__(self) -> None:
        self.credentials: dict[str, UserCredentials] = {}
        self.tokens: dict[int, TokenPair] = {}

    def insert_user(self, new_user: NewUser) -> User:
        if new_user.email in self.credentials:
            raise EmailAlreadyUsedError
        now = datetime.now(UTC)
        user = User(
            len(self.credentials) + 1,
            new_user.email,
            new_user.first_name,
            new_user.last_name,
            now,
            now,
        )
        self.credentials[user.email] = UserCredentials(user, new_user.password_hash)
        return user

    def get_credentials_by_email(self, email: str) -> UserCredentials | None:
        return self.credentials.get(email)

    def get_permission(self, user_id: int) -> UserPermission | None:
        return None

    def get_session(self, user_id: int) -> UserSession | None:
        if user_id not in self.tokens:
            return None
        user = next(c.user for c in self.credentials.values() if c.user.id == user_id)
        return UserSession(user, self.tokens[user_id])

    def save_session(self, user_id: int, token: TokenPair) -> None:
        self.tokens[user_id] = token

    def delete_session(self, user_id: int) -> None:
        self.tokens.pop(user_id, None)


@pytest.fixture
def repository() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def tokens() -> JwtTokenService:
    return JwtTokenService(SECRET, "test", access_expires=60, refresh_expires=120)


@pytest.fixture
def usecase(repository: InMemoryUserRepository, tokens: JwtTokenService) -> UserUsecase:
    usecase = UserUsecase(repository, BcryptPasswordHasher(rounds=4), tokens)
    usecase.register("ada@example.com", "s3cret", "Ada", "Lovelace")
    return usecase


def test_register_stores_a_hash(usecase, repository) -> None:
    stored = repository.credentials["ada@example.com"].password_hash
    assert stored.startswith("$2b$")
    assert "s3cret" not in stored


@pytest.mark.parametrize(
    ("email", "password"),
    [("not-an-email", "x"), ("a@b", "x"), ("a@b.co\n", "x"), ("a@b.co", ""), ("a@b.co", "ก" * 25)],
)
def test_register_rejects_invalid_input(usecase, email, password) -> None:
    with pytest.raises(InvalidInputError):
        usecase.register(email, password, "", "")


def test_register_rejects_duplicate_email(usecase) -> None:
    with pytest.raises(EmailAlreadyUsedError):
        usecase.register("ada@example.com", "other", "", "")


def test_login_does_not_reveal_which_part_was_wrong(usecase) -> None:
    messages = []
    for email, password in [("ada@example.com", "wrong"), ("nobody@example.com", "s3cret")]:
        with pytest.raises(AuthenticationError) as error:
            usecase.login(email, password)
        messages.append(str(error.value))
    assert messages[0] == messages[1]


def test_authenticate_accepts_only_the_current_access_token(usecase) -> None:
    first = usecase.login("ada@example.com", "s3cret")
    second = usecase.login("ada@example.com", "s3cret")
    assert usecase.authenticate(second.token.access).user.email == "ada@example.com"
    for token in (first.token.access, second.token.refresh, "garbage", ""):
        with pytest.raises(AuthenticationError):
            usecase.authenticate(token)


def test_refresh_rotates_tokens_and_keeps_the_expiry(usecase, tokens) -> None:
    old = usecase.login("ada@example.com", "s3cret").token
    new = usecase.refresh(old.refresh).token
    assert new.access != old.access and new.refresh != old.refresh
    assert (
        tokens.parse_refresh(new.refresh).expires_at == tokens.parse_refresh(old.refresh).expires_at
    )
    for replayed in (old.refresh, new.access):
        with pytest.raises(AuthenticationError):
            usecase.refresh(replayed)


def test_logout_ends_the_session(usecase) -> None:
    token = usecase.login("ada@example.com", "s3cret").token
    usecase.logout(token.refresh)
    with pytest.raises(AuthenticationError):
        usecase.authenticate(token.access)
    with pytest.raises(AuthenticationError):
        usecase.refresh(token.refresh)


def test_expired_and_forged_tokens_are_rejected(tokens) -> None:
    expired = tokens.issue_refresh(1, datetime.now(UTC) - timedelta(seconds=1))
    with pytest.raises(AuthenticationError, match="expired"):
        tokens.parse_refresh(expired)
    forged = JwtTokenService("another-secret-key-of-enough-length!!", "test", 60, 120)
    with pytest.raises(AuthenticationError, match="invalid"):
        tokens.parse_access(forged.issue_access(1))


def test_refresh_token_uses_its_own_lifetime(tokens) -> None:
    access = tokens.parse_access(tokens.issue_access(1)).expires_at
    refresh = tokens.parse_refresh(tokens.issue_refresh(1)).expires_at
    assert refresh - access >= timedelta(seconds=59)
