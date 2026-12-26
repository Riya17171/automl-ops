import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class DatasetRead(BaseModel):
    """A dataset as returned by the API. The storage path stays internal."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    original_filename: str
    file_format: str
    size_bytes: int
    row_count: int | None
    column_count: int | None
    created_at: datetime
    updated_at: datetime


class DatasetList(BaseModel):
    """One page of datasets, newest first."""

    items: list[DatasetRead]
    total: int
    limit: int
    offset: int


class ColumnInfo(BaseModel):
    name: str
    dtype: str


class DatasetPreview(BaseModel):
    """The first rows of a dataset. Missing values, NaN included, are null."""

    columns: list[ColumnInfo]
    rows: list[list[Any]]
