"""AutoML Ops API entrypoint."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api import datasets, health
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging
from app.core.middleware import BodySizeLimitMiddleware, RequestContextMiddleware
from app.db.session import create_db_engine, create_session_factory
from app.services.dataset_storage import DatasetStorage

logger = logging.getLogger("app")

# Room for the multipart headers and form fields around an uploaded file.
MULTIPART_OVERHEAD_BYTES = 64 * 1024


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI app. Tests pass their own settings."""
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.log_format)

    # Creating the engine does not connect; the first query does.
    engine = create_db_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="Autonomous ML engineer: dataset + objective in, monitored model out.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.session_factory = create_session_factory(engine)
    app.state.dataset_storage = DatasetStorage(settings.storage_dir, settings.max_upload_bytes)

    app.add_middleware(
        BodySizeLimitMiddleware,
        max_bytes=settings.max_upload_bytes + MULTIPART_OVERHEAD_BYTES,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    # Added last so it runs first: every response, even a CORS rejection, gets an id.
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health.router)
    app.include_router(datasets.router)

    logger.info(
        "app configured",
        extra={"environment": settings.environment, "version": __version__},
    )
    return app


app = create_app()
