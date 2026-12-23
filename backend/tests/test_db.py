"""Database tests. They need a PostgreSQL server and use a temporary database on it."""

import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, make_url, select, text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.config import Settings
from app.db.session import SessionDep, create_db_engine, create_session_factory
from app.main import create_app
from app.models import Dataset

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


@pytest.fixture
def database_url():
    """URL of an empty database that is dropped after the test."""
    # Same server as the app, honouring AUTOML_DATABASE_URL, but never the same database.
    server_url = make_url(Settings(_env_file=None).database_url)
    name = f"automl_test_{uuid.uuid4().hex}"
    admin = create_engine(server_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError as error:
        admin.dispose()
        pytest.skip(f"PostgreSQL is not available: {error.orig}")

    yield server_url.set(database=name).render_as_string(hide_password=False)

    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    admin.dispose()


@pytest.fixture
def alembic_config(database_url):
    config = Config(ALEMBIC_INI)
    config.attributes["database_url"] = database_url
    return config


@pytest.fixture
def engine(database_url, alembic_config):
    """Engine for a database with every migration applied."""
    command.upgrade(alembic_config, "head")
    engine = create_db_engine(database_url)
    yield engine
    engine.dispose()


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
