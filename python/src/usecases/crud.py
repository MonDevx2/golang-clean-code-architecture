from src.domain.entities.crud import DataListResult, DataResult, Schema
from src.domain.errors import NotFoundError
from src.domain.repositories.crud import CrudRepository, CrudRepositoryProvider

DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 1000


class CrudUsecase:
    def __init__(self, repositories: CrudRepositoryProvider) -> None:
        self._repositories = repositories

    def retrieve(self, slug: str, entity_id: str) -> DataResult:
        result = self._repository(slug).get_one_by_id(entity_id)
        if result is None:
            raise NotFoundError("record not found")
        return result

    def retrieve_list(self, slug: str, page: int, page_size: int) -> DataListResult:
        if page_size < 1:
            page_size = DEFAULT_PAGE_SIZE
        return self._repository(slug).get_list(max(page, 1), min(page_size, MAX_PAGE_SIZE))

    def describe(self, slug: str) -> Schema:
        return self._repository(slug).describe()

    def _repository(self, slug: str) -> CrudRepository:
        repository = self._repositories.get(slug)
        if repository is None:
            raise NotFoundError("entity model not found")
        return repository
