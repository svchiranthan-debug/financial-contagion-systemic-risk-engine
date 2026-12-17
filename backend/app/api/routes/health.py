from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health",
    tags=["Health"],
    summary="System Health Check",
    response_model=dict[str, str],
)
def get_health() -> dict[str, str]:
    """
    Return basic service health status.
    Used for uptime checks and container orchestrator probes.
    """
    return {"status": "healthy"}
