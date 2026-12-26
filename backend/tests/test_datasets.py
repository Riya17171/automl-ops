"""List, get, delete and preview datasets. Uploads are covered in test_dataset_upload.py."""

import io
import uuid

import polars as pl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.models import Dataset

CSV = b"age,plan,score,joined\n42,basic,1.5,2024-01-02\n31,,NaN,2024-02-03\n27,pro,,2024-03-04\n"


def parquet_bytes(frame: pl.DataFrame) -> bytes:
    buffer = io.BytesIO()
    frame.write_parquet(buffer)
    return buffer.getvalue()


@pytest.fixture
def storage_dir(tmp_path):
    return tmp_path / "storage"


@pytest.fixture
def client(engine, database_url, storage_dir):
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=database_url,
        storage_dir=storage_dir,
    )
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
        yield client


def upload(client, filename="churn.csv", content=CSV, name=None) -> dict:
    data = {"name": name} if name else {}
    response = client.post("/datasets", files={"file": (filename, content)}, data=data)
    assert response.status_code == 201, response.text
    return response.json()


# --- list ---------------------------------------------------------------------


def test_list_is_empty_at_first(client):
    response = client.get("/datasets")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_list_is_newest_first_and_paginated(client):
    for name in ["first", "second", "third"]:
        upload(client, name=name)

    page1 = client.get("/datasets", params={"limit": 2}).json()
    page2 = client.get("/datasets", params={"limit": 2, "offset": 2}).json()

    assert [d["name"] for d in page1["items"]] == ["third", "second"]
    assert [d["name"] for d in page2["items"]] == ["first"]
    assert page1["total"] == page2["total"] == 3
    assert all("storage_path" not in d for d in page1["items"])


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_rejects_bad_paging(client, params):
    assert client.get("/datasets", params=params).status_code == 422


# --- get ----------------------------------------------------------------------


def test_get_returns_the_uploaded_dataset(client):
    uploaded = upload(client)

    response = client.get(f"/datasets/{uploaded['id']}")

    assert response.status_code == 200
    assert response.json() == uploaded


def test_get_unknown_dataset_is_404(client):
    response = client.get(f"/datasets/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Dataset not found."}


def test_malformed_id_is_422(client):
    assert client.get("/datasets/not-a-uuid").status_code == 422


# --- delete -------------------------------------------------------------------


def test_delete_removes_row_and_file(client, engine, storage_dir):
    uploaded = upload(client)
    other = upload(client, name="keep me")

    response = client.delete(f"/datasets/{uploaded['id']}")

    assert response.status_code == 204
    assert client.get(f"/datasets/{uploaded['id']}").status_code == 404
    with Session(engine) as session:
        remaining = session.scalars(select(Dataset)).all()
    assert [d.name for d in remaining] == ["keep me"]
    files = [p for p in storage_dir.rglob("*") if p.is_file()]
    assert [p.name for p in files] == [f"{other['id']}.csv"]


def test_delete_unknown_dataset_is_404(client):
    assert client.delete(f"/datasets/{uuid.uuid4()}").status_code == 404


def test_delete_still_works_if_the_file_is_already_gone(client, storage_dir):
    uploaded = upload(client)
    (storage_dir / "datasets" / f"{uploaded['id']}.csv").unlink()

    assert client.delete(f"/datasets/{uploaded['id']}").status_code == 204


# --- preview ------------------------------------------------------------------


def test_csv_preview_has_typed_columns_and_first_rows(client):
    uploaded = upload(client)

    response = client.get(f"/datasets/{uploaded['id']}/preview", params={"rows": 2})

    assert response.status_code == 200
    assert response.json() == {
        "columns": [
            {"name": "age", "dtype": "Int64"},
            {"name": "plan", "dtype": "String"},
            {"name": "score", "dtype": "Float64"},
            {"name": "joined", "dtype": "Date"},
        ],
        # empty cell and NaN both come back as null
        "rows": [[42, "basic", 1.5, "2024-01-02"], [31, None, None, "2024-02-03"]],
    }


def test_preview_defaults_to_20_rows(client):
    content = b"n\n" + b"".join(f"{i}\n".encode() for i in range(50))
    uploaded = upload(client, content=content)

    rows = client.get(f"/datasets/{uploaded['id']}/preview").json()["rows"]

    assert rows == [[i] for i in range(20)]


def test_parquet_preview(client):
    frame = pl.DataFrame(
        {"x": [1.0, float("nan"), None, float("inf")], "label": ["a", "b", None, "d"]}
    )
    uploaded = upload(client, "data.parquet", parquet_bytes(frame))

    response = client.get(f"/datasets/{uploaded['id']}/preview")

    assert response.status_code == 200
    assert response.json() == {
        "columns": [{"name": "x", "dtype": "Float64"}, {"name": "label", "dtype": "String"}],
        "rows": [[1.0, "a"], [None, "b"], [None, None], [None, "d"]],
    }


@pytest.mark.parametrize("rows", [0, 101])
def test_preview_rejects_bad_row_count(client, rows):
    uploaded = upload(client)

    assert (
        client.get(f"/datasets/{uploaded['id']}/preview", params={"rows": rows}).status_code == 422
    )


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("ragged.csv", b"a,b\n1,2,3\n4\n"),
        ("fake.parquet", b"PAR1" + b"\x00" * 16 + b"PAR1"),  # passes the upload check only
    ],
)
def test_unparseable_file_preview_is_422(client, filename, content):
    uploaded = upload(client, filename, content)

    response = client.get(f"/datasets/{uploaded['id']}/preview")

    assert response.status_code == 422
    assert response.json()["detail"].startswith("The file could not be read as")


def test_preview_of_unknown_dataset_is_404(client):
    assert client.get(f"/datasets/{uuid.uuid4()}/preview").status_code == 404


def test_preview_reports_missing_file(client, storage_dir):
    uploaded = upload(client)
    (storage_dir / "datasets" / f"{uploaded['id']}.csv").unlink()

    response = client.get(f"/datasets/{uploaded['id']}/preview")

    assert response.status_code == 500
    assert response.json() == {"detail": "The dataset's file is missing from storage."}
