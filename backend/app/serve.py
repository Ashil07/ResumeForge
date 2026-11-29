"""Start the API:  uv run python -m app.serve [--reload] [--port 8000] [--host 127.0.0.1]

Why a launcher instead of plain `uvicorn app.main:app`: on Windows uvicorn picks
asyncio's ProactorEventLoop, which psycopg (used by the LangGraph Postgres
checkpointer) can't run on, so the app fails at startup. This always uses a
SelectorEventLoop, which works on every OS.

In a container the HOST and PORT environment variables set the defaults (Railway
injects PORT; the Dockerfile sets HOST=0.0.0.0).
"""

import argparse
import asyncio
import os


def selector_loop() -> asyncio.AbstractEventLoop:
    """Loop factory for uvicorn's `--loop app.serve:selector_loop`."""
    return asyncio.SelectorEventLoop()


def main() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(description="Run the ResumeForge API")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    parser.add_argument("--reload", action="store_true", help="restart on code changes")
    args = parser.parse_args()
    behind_proxy = os.environ.get("TRUST_PROXY_HEADERS", "").lower() in ("1", "true", "yes")
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        loop="app.serve:selector_loop",
        # Behind Railway's proxy: trust X-Forwarded-Proto/For so the app sees https
        # and real client IPs. Never enabled by default.
        proxy_headers=behind_proxy,
        forwarded_allow_ips="*" if behind_proxy else "127.0.0.1",
        # SSE streams (Resume Studio) can be quiet while an AI call runs.
        timeout_keep_alive=75,
    )


if __name__ == "__main__":
    main()
