"""AutoML Ops API entrypoint."""

from fastapi import FastAPI

from app import __version__

app = FastAPI(
    title="AutoML Ops",
    version=__version__,
    description="Autonomous ML engineer: dataset + objective in, monitored model out.",
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Liveness check used by load balancers, Docker and CI."""
    return {"status": "ok", "version": __version__}
