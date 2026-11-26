import os

# Must run before app modules read settings.
os.environ.setdefault("JWT_SECRET", "test-only-secret-that-is-long-enough-for-hs256")
os.environ.setdefault("ENVIRONMENT", "test")
# No model downloads or LLM calls in tests (ADR 0006).
os.environ.setdefault("EMBEDDING_BACKEND", "hash")
os.environ.setdefault("LLM_PROVIDER", "none")
os.environ.setdefault("CHECKPOINTER", "memory")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")  # ratelimit tests enable it explicitly
