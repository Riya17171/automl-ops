import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.models import Dataset

CSV = b"age,churned\n42,0\n31,1\n"
PARQUET = b"PAR1" + b"\x00" * 16 + b"PAR1"  # enough for the upload check, not a real table
MAX_BYTES = 1000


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
        max_upload_bytes=MAX_BYTES,
    )
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
        yield client


def upload(client, filename="churn.csv", content=CSV, **data):
    return client.post("/datasets", files={"file": (filename, content)}, data=data)


def stored_files(storage_dir):
    return [path for path in storage_dir.rglob("*") if path.is_file()]


@pytest.mark.parametrize(
    ("filename", "content", "file_format"),
    [("churn.csv", CSV, "csv"), ("CHURN.CSV", CSV, "csv"), ("c.parquet", PARQUET, "parquet")],
)
def test_upload_stores_file_and_metadata(
    client, engine, storage_dir, filename, content, file_format
):
    response = upload(client, filename, content, name="  Customer churn ")

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Customer churn"
    assert body["original_filename"] == filename
    assert body["file_format"] == file_format
    assert body["size_bytes"] == len(content)
    assert "storage_path" not in body

    with Session(engine) as session:
        dataset = session.scalars(select(Dataset)).one()
    assert dataset.id == uuid.UUID(body["id"])
    assert (storage_dir / dataset.storage_path).read_bytes() == content
    assert len(stored_files(storage_dir)) == 1


def test_name_defaults_to_file_name(client):
    assert upload(client, "q4.sales.csv").json()["name"] == "q4.sales"


@pytest.mark.parametrize("filename", ["../../evil.csv", "C:\\data\\evil.csv"])
def test_path_in_file_name_is_ignored(client, storage_dir, filename):
    response = upload(client, filename)

    assert response.status_code == 201
    assert response.json()["original_filename"] == "evil.csv"
    assert [path.parent for path in stored_files(storage_dir)] == [storage_dir / "datasets"]


@pytest.mark.parametrize(
    ("filename", "content", "status"),
    [
        ("notes.xlsx", CSV, 415),
        ("no_extension", CSV, 415),
        ("empty.csv", b"", 422),
        ("blank.csv", b"\n \n", 422),
        ("binary.csv", b"a,b\n\x00\x01", 422),
        ("fake.parquet", CSV, 422),
        ("cut_off.parquet", PARQUET[:-1], 422),
        ("x" * 300 + ".csv", CSV, 422),
        ("big.csv", b"a" * (MAX_BYTES + 1), 413),
    ],
)
def test_rejected_upload_leaves_nothing_behind(
    client, engine, storage_dir, filename, content, status
):
    response = upload(client, filename, content)

    assert response.status_code == status
    assert response.json()["detail"]
    assert stored_files(storage_dir) == []
    with Session(engine) as session:
        assert session.scalars(select(Dataset)).all() == []


def test_file_of_exactly_the_limit_is_accepted(client):
    assert upload(client, content=b"a" * MAX_BYTES).status_code == 201


def test_file_is_removed_when_the_database_fails(client, engine, storage_dir):
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE datasets"))

    assert upload(client).status_code == 500
    assert stored_files(storage_dir) == []


@pytest.mark.parametrize("chunked", [False, True])
def test_oversized_body_is_rejected_before_the_endpoint(client, chunked):
    boundary = "x"
    body = (
        b'--x\r\nContent-Disposition: form-data; name="file"; filename="a.csv"\r\n\r\n'
        + b"a" * 200_000
        + b"\r\n--x--\r\n"
    )
    content = (body[i : i + 8192] for i in range(0, len(body), 8192)) if chunked else body

    response = client.post(
        "/datasets",
        content=content,
        headers={"content-type": f"multipart/form-data; boundary={boundary}"},
    )

    assert response.status_code == 413
    assert response.json() == {"detail": "The request body is too large."}
