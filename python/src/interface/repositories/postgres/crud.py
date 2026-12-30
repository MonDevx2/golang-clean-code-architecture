import re
from collections.abc import Iterable
from datetime import datetime
from math import ceil

from sqlalchemy import Column, func, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.crud import DataListResult, DataResult, Record, Schema
from src.domain.repositories.crud import CrudRepository
from src.interface.repositories.postgres.models import Base

SCHEMA_TYPES = {int: "int", str: "string", bool: "boolean", float: "double", datetime: "datetime"}
MAX_ID = 2**31 - 1  # PostgreSQL INTEGER


class PostgresCrudRepository:
    """Read access to any mapped model that has an integer `id` primary key."""

    def __init__(self, session_factory: sessionmaker[Session], model: type[Base]) -> None:
        self._session_factory = session_factory
        self._model = model
        self._columns: list[Column] = [
            column for column in inspect(model).columns if not column.info.get("secret")
        ]
        self._id = model.__table__.c.id

    def get_one_by_id(self, entity_id: str) -> DataResult | None:
        if not re.fullmatch(r"[0-9]{1,10}", entity_id) or int(entity_id) > MAX_ID:
            return None
        with self._session_factory() as session:
            row = session.execute(select(*self._columns).where(self._id == int(entity_id))).first()
        if row is None:
            return None
        return DataResult(data=dict(row._mapping), data_schema=self.describe())

    def get_list(self, page: int, page_size: int) -> DataListResult:
        with self._session_factory() as session:
            total = session.scalar(select(func.count()).select_from(self._model)) or 0
            total_page = ceil(total / page_size)
            data: list[Record] = []
            if page <= total_page:
                rows = session.execute(
                    select(*self._columns)
                    .order_by(self._id)
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
                data = [dict(row._mapping) for row in rows]
        return DataListResult(
            data=data,
            page=page,
            page_size=page_size,
            total_page=total_page,
            total_data=total,
            data_schema=self.describe(),
        )

    def describe(self) -> Schema:
        return {
            "type": "record",
            "name": re.sub(r"(?<!^)(?=[A-Z])", "-", self._model.__name__).lower(),
            "fields": [
                {
                    "name": column.name,
                    "type": SCHEMA_TYPES.get(column.type.python_type, "unknown"),
                }
                for column in self._columns
            ],
        }


class PostgresCrudRepositoryProvider:
    def __init__(
        self, session_factory: sessionmaker[Session], models: Iterable[type[Base]]
    ) -> None:
        self._repositories: dict[str, CrudRepository] = {
            model.__tablename__.replace("_", "-"): PostgresCrudRepository(session_factory, model)
            for model in models
        }

    def get(self, slug: str) -> CrudRepository | None:
        return self._repositories.get(slug)
