"""
GET /health — Liveness probe for the Monte Carlo service.
"""

from fastapi import APIRouter
from src.schemas.responses import HealthResponse
from src.config import settings

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Returns service health status. Used by Docker health checks and orchestrators.",
)
def health() -> HealthResponse:
    return HealthResponse(
        status="UP",
        service="gs-monte-carlo",
        version=settings.api_version,
    )
