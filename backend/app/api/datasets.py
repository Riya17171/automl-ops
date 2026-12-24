import logging
import uuid
from pathlib import PurePosixPath
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, status

from app.db.session import SessionDep
from app.models import Dataset
from app.schemas.dataset import DatasetRead
from app.services.dataset_storage import (
    FORMATS,
    DatasetStorage,
    FileTooLargeError,
    InvalidFileError,
)

logger = logging.getLogger("app.datasets")

router = APIRouter(prefix="/datasets", tags=["datasets"])

MAX_NAME_LENGTH = 255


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
