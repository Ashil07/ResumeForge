"""Application settings, loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ResumeForge API"
    environment: str = "dev"

    database_url: str = "postgresql+asyncpg://resumeforge:resumeforge@localhost:5432/resumeforge"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24

    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_mb: int = 5

    # Dimension of the sentence-transformers model planned for Phase 2
    # (all-MiniLM-L6-v2). The column exists now so Phase 2 needs no migration.
    embedding_dim: int = 384

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and settings.jwt_secret == "change-me":
        raise RuntimeError("JWT_SECRET must be set in production")
    return settings
