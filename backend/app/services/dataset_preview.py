"""Reads the first rows of a stored dataset file."""

import math
from dataclasses import dataclass
from pathlib import Path

import polars as pl


class UnreadableFileError(Exception):
    """The file could not be parsed. The message is shown to the user."""


@dataclass
class Preview:
    columns: list[tuple[str, str]]  # (name, dtype)
    rows: list[list[object]]


def read_preview(path: Path, file_format: str, rows: int) -> Preview:
    """Return the first ``rows`` rows. Only that part of the file is read."""
    if file_format == "csv":
        frame = pl.scan_csv(path, encoding="utf8-lossy", try_parse_dates=True)
    elif file_format == "parquet":
        frame = pl.scan_parquet(path)
    else:
        raise ValueError(f"unknown file format: {file_format}")

    try:
        table = frame.head(rows).collect()
    except pl.exceptions.PolarsError as error:
        first_line = str(error).strip().splitlines()[0] if str(error).strip() else ""
        raise UnreadableFileError(
            f"The file could not be read as {file_format.upper()}: {first_line}"
        ) from error

    return Preview(
        columns=[(name, str(dtype)) for name, dtype in table.schema.items()],
        rows=[[_json_safe(value) for value in row] for row in table.rows()],
    )


def _json_safe(value: object) -> object:
    # JSON has no NaN or Infinity; show them as missing, like nulls.
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, bytes):
        return value.hex()
    return value
