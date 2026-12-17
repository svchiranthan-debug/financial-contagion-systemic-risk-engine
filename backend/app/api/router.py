from fastapi import APIRouter

from app.api.routes import analytics, banks, exposures, health, overview, scenarios

api_router = APIRouter()

# Include health check router
api_router.include_router(health.router)

# Include overview dashboard router
api_router.include_router(overview.router)

# Include domain entity routers
api_router.include_router(banks.router)
api_router.include_router(exposures.router)

# Include scenario and stress testing router
api_router.include_router(scenarios.router)

# Include systemic risk analytics router
api_router.include_router(analytics.router)
