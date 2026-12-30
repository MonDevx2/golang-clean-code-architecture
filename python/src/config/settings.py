from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Loaded from PYAPP_* environment variables, falling back to a local .env file."""

    model_config = SettingsConfigDict(env_prefix="PYAPP_", env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 3000
    name: str = "PYTHON FIRST API APP"
    version: str = "0.0.1"

    postgres_db_name: str
    postgres_db_user: str
    postgres_db_password: str
    postgres_db_host: str = "localhost"
    postgres_db_port: int = 5432

    # HS256 needs a key of at least 32 bytes (RFC 7518, section 3.2).
    secret_key: str = Field(min_length=32)
    jwt_access_expires: int = 86400
    jwt_refresh_expires: int = 172800

    @property
    def postgres_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_db_user,
            password=self.postgres_db_password,
            host=self.postgres_db_host,
            port=self.postgres_db_port,
            database=self.postgres_db_name,
        )
