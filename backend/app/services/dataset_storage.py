"""Stores uploaded dataset files on local disk."""

import os
import uuid
from pathlib import Path
from typing import BinaryIO

CHUNK_SIZE = 1024 * 1024
PARQUET_MAGIC = b"PAR1"

# File extension -> Dataset.file_format
FORMATS = {".csv": "csv", ".parquet": "parquet"}


class FileTooLargeError(Exception):
    """The file is bigger than the configured limit."""


class InvalidFileError(Exception):
    """The content does not match the declared format. The message is shown to the user."""


class DatasetStorage:
    def __init__(self, root: Path, max_bytes: int) -> None:
        self.root = root
        self.max_bytes = max_bytes

    def path(self, storage_path: str) -> Path:
        return self.root / storage_path

    def save(self, source: BinaryIO, dataset_id: uuid.UUID, file_format: str) -> tuple[str, int]:
        """Copy the file into storage and return its storage path and size in bytes.

        The name comes from the dataset id, never from the user. The file only gets
        its final name once it is complete and valid.
        """
        storage_path = f"datasets/{dataset_id}.{file_format}"
        target = self.path(storage_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")

        try:
            size = self._copy(source, partial)
            _check_content(partial, file_format, size)
            os.replace(partial, target)
        except BaseException:
            partial.unlink(missing_ok=True)
            raise
        return storage_path, size

    def delete(self, storage_path: str) -> None:
        self.path(storage_path).unlink(missing_ok=True)

    def _copy(self, source: BinaryIO, target: Path) -> int:
        size = 0
        with target.open("wb") as output:
            while chunk := source.read(CHUNK_SIZE):
                size += len(chunk)
                if size > self.max_bytes:
                    raise FileTooLargeError
                output.write(chunk)
        return size


def _check_content(path: Path, file_format: str, size: int) -> None:
    """Cheap check that the content fits the extension. It does not parse the file."""
    if size == 0:
        raise InvalidFileError("The file is empty.")

    with path.open("rb") as file:
        head = file.read(8192)
        if file_format == "parquet":
            # Parquet files start and end with the same four bytes.
            file.seek(max(size - 4, 0))
            if size < 12 or head[:4] != PARQUET_MAGIC or file.read() != PARQUET_MAGIC:
                raise InvalidFileError("The file is not a valid Parquet file.")
        elif b"\x00" in head:
            raise InvalidFileError("The file is not a text CSV file.")
        elif not head.strip():
            raise InvalidFileError("The file is empty.")
