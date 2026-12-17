from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.api.routes import health
from app.core.config import settings


def create_application() -> FastAPI:
    """Application factory for FastAPI instance configuration."""
    application = FastAPI(
        title=settings.PROJECT_NAME,
        description="Systemic Risk & Financial Contagion Modeling Engine Backend",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Middleware configuration
    cors_origins = [str(origin) for origin in settings.BACKEND_CORS_ORIGINS]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Direct top-level health endpoint (GET /health)
    application.include_router(health.router)

    # Versioned API routes (e.g., /api/v1/...)
    application.include_router(api_router, prefix=settings.API_V1_STR)

    return application


app = create_application()
