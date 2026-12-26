import logging
import uuid
from pathlib import PurePosixPath
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func, select

from app.db.session import SessionDep
from app.models import Dataset
from app.schemas.dataset import ColumnInfo, DatasetList, DatasetPreview, DatasetRead
from app.services.dataset_preview import UnreadableFileError, read_preview
from app.services.dataset_storage import (
    FORMATS,
    DatasetStorage,
    FileTooLargeError,
    InvalidFileError,
)

logger = logging.getLogger("app.datasets")

router = APIRouter(prefix="/datasets", tags=["datasets"])

MAX_NAME_LENGTH = 255
MAX_PAGE_SIZE = 100
MAX_PREVIEW_ROWS = 100


def get_storage(request: Request) -> DatasetStorage:
    return request.app.state.dataset_storage


StorageDep = Annotated[DatasetStorage, Depends(get_storage)]


def _clean_text(value: str, field: str) -> str:
    value = value.strip()
    if len(value) > MAX_NAME_LENGTH or not value.isprintable():
        raise HTTPException(
            422, f"The {field} must be at most {MAX_NAME_LENGTH} printable characters."
        )
    return value


# A plain `def`: FastAPI runs it in a worker thread, so disk and database calls
# do not block other requests.
@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=DatasetRead,
    responses={
        413: {"description": "File too large"},
        415: {"description": "Not a CSV or Parquet file"},
    },
)
def upload_dataset(
    file: UploadFile,
    session: SessionDep,
    storage: StorageDep,
    name: Annotated[str, Form(description="Defaults to the file name")] = "",
) -> Dataset:
    """Upload a CSV or Parquet file."""
    # Some clients send a full path; keep only the last part.
    filename = PurePosixPath((file.filename or "").replace("\\", "/")).name
    filename = _clean_text(filename, "file name")
    name = _clean_text(name, "name") or PurePosixPath(filename).stem

    file_format = FORMATS.get(PurePosixPath(filename).suffix.lower())
    if file_format is None:
        raise HTTPException(415, f"Unsupported file type. Use one of: {', '.join(FORMATS)}.")

    dataset_id = uuid.uuid4()
    try:
        storage_path, size = storage.save(file.file, dataset_id, file_format)
    except FileTooLargeError:
        raise HTTPException(
            413, f"The file is larger than the limit of {storage.max_bytes} bytes."
        ) from None
    except InvalidFileError as error:
        raise HTTPException(422, str(error)) from None

    dataset = Dataset(
        id=dataset_id,
        name=name,
        original_filename=filename,
        file_format=file_format,
        size_bytes=size,
        storage_path=storage_path,
    )
    try:
        session.add(dataset)
        session.commit()
    except Exception:
        storage.delete(storage_path)  # no row, so don't keep an orphaned file
        raise

    logger.info(
        "dataset uploaded",
        extra={"dataset_id": dataset.id, "file_format": file_format, "size_bytes": size},
    )
    return dataset


def _get_or_404(session: SessionDep, dataset_id: uuid.UUID) -> Dataset:
    dataset = session.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    return dataset


@router.get("", response_model=DatasetList)
def list_datasets(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict:
    """List datasets, newest first."""
    total = session.scalar(select(func.count()).select_from(Dataset))
    items = session.scalars(
        # id breaks ties so pages never overlap or skip rows
        select(Dataset)
        .order_by(Dataset.created_at.desc(), Dataset.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{dataset_id}", response_model=DatasetRead, responses={404: {}})
def get_dataset(dataset_id: uuid.UUID, session: SessionDep) -> Dataset:
    return _get_or_404(session, dataset_id)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {}})
def delete_dataset(dataset_id: uuid.UUID, session: SessionDep, storage: StorageDep) -> None:
    """Delete a dataset and its file."""
    dataset = _get_or_404(session, dataset_id)
    session.delete(dataset)
    session.commit()
    # Row first, then file: if the file delete fails we keep an unused file,
    # never a row that points at nothing.
    storage.delete(dataset.storage_path)
    logger.info("dataset deleted", extra={"dataset_id": dataset_id})


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreview,
    responses={404: {}, 422: {"description": "The file could not be parsed"}},
)
def preview_dataset(
    dataset_id: uuid.UUID,
    session: SessionDep,
    storage: StorageDep,
    rows: Annotated[int, Query(ge=1, le=MAX_PREVIEW_ROWS)] = 20,
) -> DatasetPreview:
    """The first rows of the dataset, with column names and types."""
    dataset = _get_or_404(session, dataset_id)
    path = storage.path(dataset.storage_path)
    if not path.is_file():
        logger.error("dataset file missing", extra={"dataset_id": dataset_id})
        raise HTTPException(500, "The dataset's file is missing from storage.")

    try:
        preview = read_preview(path, dataset.file_format, rows)
    except UnreadableFileError as error:
        raise HTTPException(422, str(error)) from None

    return DatasetPreview(
        columns=[ColumnInfo(name=name, dtype=dtype) for name, dtype in preview.columns],
        rows=preview.rows,
    )
