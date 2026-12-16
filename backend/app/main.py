"""FastAPI application entrypoint for DataShield."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1.audit import router as audit_router
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.classifications import router as classifications_router
from backend.app.api.v1.discovery import router as discovery_router
from backend.app.api.v1.policies import router as policies_router
from backend.app.api.v1.queries import router as queries_router
from backend.app.api.v1.sources import router as sources_router
from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging
from backend.app.db.metadata_engine import init_metadata_db


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    logger = configure_logging()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Role-aware dynamic data masking gateway for BFSI-01.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(auth_router)
    app.include_router(sources_router)
    app.include_router(discovery_router)
    app.include_router(classifications_router)
    app.include_router(policies_router)
    app.include_router(queries_router)
    app.include_router(audit_router)
    init_metadata_db()

    @app.get("/health", tags=["operational"])
    def health_check() -> dict[str, str]:
        """Operational health check endpoint."""
        return {"status": "ok", "service": settings.app_name, "env": settings.app_env}

    logger.info("DataShield FastAPI application initialized (env=%s)", settings.app_env)
    return app


app = create_app()
