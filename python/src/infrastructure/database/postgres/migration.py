"""Creates missing tables: python -m src.infrastructure.database.postgres.migration

Existing tables are left as they are. Use Alembic once the schema starts to change.
"""

from src.config.settings import Settings
from src.infrastructure.database.postgres.connector import create_postgres_engine
from src.interface.repositories.postgres.models import Base


def main() -> None:
    engine = create_postgres_engine(Settings().postgres_url)
    Base.metadata.create_all(engine)
    engine.dispose()
    print("Migrated tables:", ", ".join(Base.metadata.tables))


if __name__ == "__main__":
    main()
