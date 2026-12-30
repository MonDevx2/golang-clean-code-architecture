from sqlalchemy import URL, Engine, create_engine


def create_postgres_engine(url: URL | str) -> Engine:
    return create_engine(url, pool_pre_ping=True)
