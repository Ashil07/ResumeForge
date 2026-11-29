# ResumeForge API: production image (Railway builds this from backend/).
#
#   docker build -t resumeforge-api backend
#   docker run -p 8000:8000 --env-file backend/.env resumeforge-api

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    # The embedding model is downloaded at build time into this folder, so a cold
    # start never re-downloads ~90 MB (ADR 0006).
    FASTEMBED_CACHE_PATH=/opt/fastembed

COPY --from=ghcr.io/astral-sh/uv:0.13.1 /uv /uvx /bin/

WORKDIR /app

# Dependencies first, so code changes don't reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
RUN uv sync --frozen --no-dev

# Bake the embedding model into the image.
RUN uv run --no-sync python -c "from app.core.config import get_settings; from app.rag.embeddings import FastEmbedEmbedder; FastEmbedEmbedder(get_settings().embedding_model).embed(['warm up'])"

# Run as an unprivileged user.
RUN useradd --create-home --uid 10001 app && chown -R app:app /app /opt/fastembed
USER app

ENV HOST=0.0.0.0 \
    PORT=8000 \
    ENVIRONMENT=production \
    LOG_FORMAT=json
EXPOSE 8000

# app.serve picks HOST/PORT from the environment (Railway injects PORT).
CMD ["uv", "run", "--no-sync", "python", "-m", "app.serve"]
