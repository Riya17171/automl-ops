"""Alembic environment: runs migrations against the database in the app settings."""

from alembic import context
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base

target_metadata = Base.metadata

# Tests pass their own URL through Config.attributes.
database_url = context.config.attributes.get("database_url")
if database_url is None:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_format)
    database_url = settings.database_url


def run_migrations_offline() -> None:
    """Print the SQL instead of running it (``alembic upgrade head --sql``)."""
    context.configure(url=database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
