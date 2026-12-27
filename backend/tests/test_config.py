import os

import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """These tests check parsing and defaults, so the machine's own AUTOML_* variables
    (CI sets several) must not leak in."""
    for name in list(os.environ):
        if name.startswith("AUTOML_"):
            monkeypatch.delenv(name)


def test_defaults():
    settings = Settings(_env_file=None)

    assert settings.environment == "local"
    assert settings.log_level == "INFO"
    assert settings.log_format == "json"
    assert settings.cors_origins == ["http://localhost:3000"]


def test_reads_prefixed_environment_variables(monkeypatch):
    monkeypatch.setenv("AUTOML_ENVIRONMENT", "production")
    monkeypatch.setenv("AUTOML_LOG_LEVEL", "debug")
    monkeypatch.setenv("AUTOML_CORS_ORIGINS", '["https://a.example", "https://b.example"]')

    settings = Settings(_env_file=None)

    assert settings.environment == "production"
    assert settings.log_level == "DEBUG"  # case-insensitive
    assert settings.cors_origins == ["https://a.example", "https://b.example"]


def test_reads_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("AUTOML_LOG_FORMAT=console\nAUTOML_APP_NAME=Test App\n")

    settings = Settings(_env_file=env_file)

    assert settings.log_format == "console"
    assert settings.app_name == "Test App"


@pytest.mark.parametrize(
    ("variable", "value"),
    [("AUTOML_ENVIRONMENT", "staging"), ("AUTOML_LOG_LEVEL", "loud"), ("AUTOML_LOG_FORMAT", "xml")],
)
def test_rejects_invalid_values(monkeypatch, variable, value):
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_repr_hides_database_url():
    settings = Settings(_env_file=None, database_url="postgresql+psycopg://u:hunter2@db/automl")

    assert "hunter2" not in repr(settings)
