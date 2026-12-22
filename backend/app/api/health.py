from fastapi import APIRouter

from app import __version__

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness check used by load balancers, Docker and CI."""
    return {"status": "ok", "version": __version__}
