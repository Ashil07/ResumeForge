import os

# Must run before app modules read settings.
os.environ.setdefault("JWT_SECRET", "test-only-secret-that-is-long-enough-for-hs256")
os.environ.setdefault("ENVIRONMENT", "test")
