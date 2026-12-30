"""Composition root: the only place that knows every concrete class.

Run with: python -m src.infrastructure.fastapi.main
"""

import uvicorn
from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from src.config.settings import Settings
from src.domain.entities.monitor import Monitor
from src.infrastructure.database.postgres.connector import create_postgres_engine
from src.infrastructure.fastapi.server import create_server
from src.infrastructure.security.password import BcryptPasswordHasher
from src.infrastructure.security.token import JwtTokenService
from src.interface.repositories.postgres.crud import PostgresCrudRepositoryProvider
from src.interface.repositories.postgres.models import CRUD_MODELS
from src.interface.repositories.postgres.user import PostgresUserRepository
from src.usecases.crud import CrudUsecase
from src.usecases.user import UserUsecase


def create_app(settings: Settings) -> FastAPI:
    session_factory = sessionmaker(create_postgres_engine(settings.postgres_url))
    users = UserUsecase(
        users=PostgresUserRepository(session_factory),
        passwords=BcryptPasswordHasher(),
        tokens=JwtTokenService(
            secret_key=settings.secret_key,
            issuer=settings.name.lower().replace(" ", "-"),
            access_expires=settings.jwt_access_expires,
            refresh_expires=settings.jwt_refresh_expires,
        ),
    )
    crud = CrudUsecase(PostgresCrudRepositoryProvider(session_factory, CRUD_MODELS))
    return create_server(Monitor(settings.name, settings.version), users, crud)


def main() -> None:
    settings = Settings()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
