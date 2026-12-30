from typing import Protocol

from src.domain.entities.crud import DataListResult, DataResult, Schema


class CrudRepository(Protocol):
    def get_one_by_id(self, entity_id: str) -> DataResult | None: ...

    def get_list(self, page: int, page_size: int) -> DataListResult: ...

    def describe(self) -> Schema: ...


class CrudRepositoryProvider(Protocol):
    def get(self, slug: str) -> CrudRepository | None:
        """Finds the repository serving an entity, e.g. "user-tokens"."""
        ...
