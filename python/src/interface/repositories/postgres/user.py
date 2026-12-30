from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.user import (
    NewUser,
    TokenPair,
    User,
    UserCredentials,
    UserPermission,
    UserSession,
)
from src.domain.errors import EmailAlreadyUsedError
from src.interface.repositories.postgres.models import (
    UserModel,
    UserPermissionModel,
    UserTokenModel,
)


class PostgresUserRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def insert_user(self, new_user: NewUser) -> User:
        model = UserModel(
            email=new_user.email,
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            password=new_user.password_hash,
        )
        try:
            with self._session_factory.begin() as session:
                session.add(model)
                session.flush()
                return model.to_entity()
        except IntegrityError as error:
            # The email is the only unique value a caller supplies.
            raise EmailAlreadyUsedError from error

    def get_credentials_by_email(self, email: str) -> UserCredentials | None:
        with self._session_factory() as session:
            model = session.scalar(select(UserModel).where(UserModel.email == email))
            if model is None:
                return None
            return UserCredentials(user=model.to_entity(), password_hash=model.password)

    def get_permission(self, user_id: int) -> UserPermission | None:
        with self._session_factory() as session:
            model = session.scalar(
                select(UserPermissionModel)
                .where(UserPermissionModel.user_id == user_id)
                .order_by(UserPermissionModel.id)
                .limit(1)
            )
            if model is None:
                return None
            return UserPermission(user_id=model.user_id, permission=model.permission)

    def get_session(self, user_id: int) -> UserSession | None:
        with self._session_factory() as session:
            model = session.scalar(select(UserTokenModel).where(UserTokenModel.user_id == user_id))
            if model is None:
                return None
            return UserSession(
                user=model.user.to_entity(),
                token=TokenPair(access=model.access, refresh=model.refresh),
            )

    def save_session(self, user_id: int, token: TokenPair) -> None:
        values = {"access": token.access, "refresh": token.refresh}
        statement = (
            insert(UserTokenModel)
            .values(user_id=user_id, **values)
            .on_conflict_do_update(
                index_elements=[UserTokenModel.user_id],
                set_={**values, "updated_at": func.now()},
            )
        )
        with self._session_factory.begin() as session:
            session.execute(statement)

    def delete_session(self, user_id: int) -> None:
        with self._session_factory.begin() as session:
            session.execute(delete(UserTokenModel).where(UserTokenModel.user_id == user_id))
