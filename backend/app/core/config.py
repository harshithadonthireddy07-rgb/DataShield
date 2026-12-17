"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for DataShield backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "DataShield"
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    metadata_database_url: str = "sqlite:///./datashield_metadata.db"
    target_database_url: str = "sqlite:///./data/saffron_bank.db"
    postgres_target_database_url: str | None = None

    jwt_secret_key: str = Field(default="dev-only-change-before-production-secret-key")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30
    hmac_secret_key: str = Field(default="dev-only-change-before-production-hmac-key")

    cors_origins: str = "http://localhost:8501,http://127.0.0.1:8501"
    max_query_rows: int = 500
    query_timeout_seconds: int = 10
    allow_raw_sql: bool = False

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
