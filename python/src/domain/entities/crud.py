from dataclasses import dataclass
from typing import Any

Record = dict[str, Any]
Schema = dict[str, Any]


@dataclass(frozen=True)
class DataResult:
    data: Record
    data_schema: Schema


@dataclass(frozen=True)
class DataListResult:
    data: list[Record]
    page: int
    page_size: int
    total_page: int
    total_data: int
    data_schema: Schema
