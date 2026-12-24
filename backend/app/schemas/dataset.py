import uuid
from datetime import datetime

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
