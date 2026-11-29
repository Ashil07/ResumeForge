"""Start the API:  uv run python -m app.serve [--reload] [--port 8000] [--host 127.0.0.1]

Why a launcher instead of plain `uvicorn app.main:app`: on Windows uvicorn picks
asyncio's ProactorEventLoop, which psycopg (used by the LangGraph Postgres
checkpointer) can't run on, so the app fails at startup. This always uses a
SelectorEventLoop, which works on every OS.
"""

import argparse
import asyncio


def selector_loop() -> asyncio.AbstractEventLoop:
    """Loop factory for uvicorn's `--loop app.serve:selector_loop`."""
    return asyncio.SelectorEventLoop()


def main() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(description="Run the ResumeForge API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true", help="restart on code changes")
    args = parser.parse_args()
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        loop="app.serve:selector_loop",
    )


if __name__ == "__main__":
    main()
