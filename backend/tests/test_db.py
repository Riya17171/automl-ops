"""Database tests. They need a PostgreSQL server and use a temporary database on it."""

import uuid

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.db.session import SessionDep, create_session_factory
from app.main import create_app
from app.models import Dataset


def make_dataset(**overrides) -> Dataset:
    values = {
        "name": "Churn",
        "original_filename": "churn.csv",
        "file_format": "csv",
        "size_bytes": 1024,
        "storage_path": f"datasets/{uuid.uuid4()}.csv",
    }
    return Dataset(**values | overrides)


def test_migrations_match_models(engine, alembic_config):
    command.check(alembic_config)  # raises if a model change has no migration


def test_migrations_can_be_reverted(engine, alembic_config):
    assert inspect(engine).has_table("datasets")

    command.downgrade(alembic_config, "base")

    assert not inspect(engine).has_table("datasets")


def test_dataset_round_trip(engine):
    sessions = create_session_factory(engine)
    with sessions() as session:
        dataset = make_dataset()
        session.add(dataset)
        session.commit()

    with sessions() as session:
        saved = session.scalars(select(Dataset)).one()

    assert saved.id == dataset.id
    assert saved.name == "Churn"
    assert saved.row_count is None
    assert saved.created_at.tzinfo is not None


@pytest.mark.parametrize("overrides", [{"file_format": "xlsx"}, {"size_bytes": -1}])
def test_database_rejects_invalid_datasets(engine, overrides):
    with create_session_factory(engine)() as session:
        session.add(make_dataset(**overrides))
        with pytest.raises(IntegrityError):
            session.commit()


def test_request_session_discards_uncommitted_changes(engine, database_url):
    app = create_app(Settings(_env_file=None, environment="test", database_url=database_url))

    @app.post("/datasets-test")
    def add(session: SessionDep, commit: bool) -> None:
        session.add(make_dataset())
        session.flush()
        if commit:
            session.commit()

    @app.get("/datasets-test")
    def count(session: SessionDep) -> int:
        return len(session.scalars(select(Dataset)).all())

    with TestClient(app) as client:
        assert client.post("/datasets-test?commit=false").status_code == 200
        assert client.get("/datasets-test").json() == 0
        assert client.post("/datasets-test?commit=true").status_code == 200
        assert client.get("/datasets-test").json() == 1
