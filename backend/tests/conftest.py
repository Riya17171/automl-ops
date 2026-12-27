import os
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.db.session import create_db_engine
from app.main import create_app

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


@pytest.fixture
def settings() -> Settings:
    # _env_file=None: tests never read a developer's local .env
    return Settings(_env_file=None, environment="test")


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))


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
        message = f"PostgreSQL is not available: {error.orig}"
        # CI sets this so a missing database fails the run instead of skipping half the tests.
        if os.environ.get("AUTOML_REQUIRE_DATABASE") == "1":
            pytest.fail(message)
        pytest.skip(message)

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
