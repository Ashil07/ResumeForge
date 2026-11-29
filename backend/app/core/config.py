"""Application settings, loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "ResumeForge API"
    environment: str = "dev"

    database_url: str = "postgresql+asyncpg://resumeforge:resumeforge@localhost:5433/resumeforge"
    # Connection pool. Supabase's session pooler caps clients per project, so keep it small;
    # the LangGraph checkpointer holds one more connection of its own.
    db_pool_size: int = 5
    db_max_overflow: int = 5

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60 * 24

    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_mb: int = 5

    # --- Logging (app/core/logging.py): always PII-redacted ---
    log_level: str = "INFO"
    log_format: str = "text"  # text | json

    # --- Rate limiting (app/core/ratelimit.py) ---
    rate_limit_enabled: bool = True
    # Only behind a proxy you control: read the client IP from X-Forwarded-For.
    trust_proxy_headers: bool = False

    # --- RAG (ADR 0006) ---
    # "fastembed" (real model, ONNX) or "hash" (tests/offline; no semantics).
    embedding_backend: str = "fastembed"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"  # 384-dim

    # --- LangGraph checkpoints: "postgres" (durable, default) or "memory" (tests/dev) ---
    checkpointer: str = "postgres"

    # --- LLMs (optional). With no key, JD analysis uses the rule-based extractor. ---
    llm_provider: str = "auto"  # auto | gemini | mistral | openrouter | none
    gemini_api_key: str | None = None
    # 2.5-flash is closed to new keys (404); 3.5-flash tested at ~5 s with structured output.
    gemini_model: str = "gemini-3.5-flash"
    mistral_api_key: str | None = None
    mistral_model: str = "mistral-small-latest"
    openrouter_api_key: str | None = None
    openrouter_model: str = "mistralai/mistral-small-3.2-24b-instruct"
    # Per-request LLM timeout: past this, nodes fall back to their rule-based path.
    llm_timeout_s: float = 45.0

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.is_production and settings.jwt_secret == "change-me":
        raise RuntimeError("JWT_SECRET must be set in production")
    return settings
