"""FastAPI application entrypoint for DataShield."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging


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

    @app.get("/health", tags=["operational"])
    def health_check() -> dict[str, str]:
        """Operational health check endpoint."""
        return {"status": "ok", "service": settings.app_name, "env": settings.app_env}

    logger.info("DataShield FastAPI application initialized (env=%s)", settings.app_env)
    return app


app = create_app()
