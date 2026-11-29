import json
import logging

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.logging import JsonFormatter, RedactingFormatter, log_failure, redact
from app.main import app


@pytest.mark.parametrize(
    ("raw", "must_not_contain", "expect"),
    [
        ("login failed for priya.sharma@example.com", "priya", "[EMAIL]"),
        ("call +91 98765 43210 now", "98765", "[PHONE]"),
        ("Authorization: Bearer abc.def-ghi_123", "abc.def", "Bearer [REDACTED]"),
        (
            "token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.c2lnbmF0dXJlLXNpZw",
            "eyJhbGci",
            "[JWT]",
        ),
        ("key sk-or-v1-0123456789abcdef0123", "0123456789abcdef", "[API_KEY]"),
        ("GEMINI key AIzaSyA1234567890abcdefghijklmnopqrstuv", "AIzaSy", "[API_KEY]"),
        ("password=hunter2 api_key: xyz", "hunter2", "password=[REDACTED]"),
        ("GET https://x.dev/cb?code=secret&state=1", "secret", "?[QUERY]"),
    ],
)
def test_redact(raw, must_not_contain, expect):
    out = redact(raw)
    assert must_not_contain not in out and expect in out


def test_redact_keeps_ids_and_dates():
    text = "run 3f2a9c1e-77aa-4b1e-9a0e-1c2d3e4f5a6b proj_7f3a91c2.b04d1 2025-06 took 12.5ms"
    assert redact(text) == text


def test_redact_truncates_huge_lines():
    assert len(redact("x" * 10_000)) < 4100


def _record(msg, *args, exc_info=None):
    return logging.LogRecord("t", logging.WARNING, __file__, 1, msg, args, exc_info)


def test_formatter_redacts_tracebacks():
    try:
        raise ValueError("provider echoed: contact priya@example.com")
    except ValueError:
        import sys

        rec = _record("boom", exc_info=sys.exc_info())
    out = RedactingFormatter("%(message)s").format(rec)
    assert "priya@example.com" not in out and "[EMAIL]" in out and "ValueError" in out


def test_json_formatter_is_valid_json_and_redacted():
    line = JsonFormatter().format(_record("user %s logged in", "a@b.co"))
    payload = json.loads(line)
    assert payload["msg"] == "user [EMAIL] logged in" and payload["level"] == "WARNING"


def test_log_failure_hides_message_at_warning(caplog):
    logger = logging.getLogger("test.llm")
    with caplog.at_level(logging.WARNING, logger="test.llm"):
        log_failure(logger, "LLM writer", RuntimeError("prompt: Priya built a RAG app"))
    assert caplog.records[0].getMessage() == "LLM writer failed: RuntimeError"
    assert "Priya" not in caplog.text


async def test_access_log_has_route_template_and_request_id(caplog):
    with caplog.at_level(logging.INFO, logger="resumeforge.access"):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
            res = await c.get(
                "/api/v1/health?email=priya@example.com", headers={"X-Request-ID": "req-12345678"}
            )
    assert res.headers["x-request-id"] == "req-12345678"
    (rec,) = [r for r in caplog.records if r.name == "resumeforge.access"]
    assert rec.getMessage().startswith("GET /api/v1/health 200")
    assert "priya" not in caplog.text and "email=" not in caplog.text  # no query strings


async def test_unsafe_request_id_is_replaced():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        res = await c.get("/api/v1/health", headers={"X-Request-ID": "bad id\nInjected: 1"})
    rid = res.headers["x-request-id"]
    assert rid != "bad id\nInjected: 1" and len(rid) == 16


def test_route_template_keeps_prefix_and_hides_ids():
    from app.core.request_log import route_template

    class R:
        path = "/versions/{version_id}/files/{fmt}"

    scope = {"route": R(), "path": "/api/v1/versions/3f2a9c1e-77aa-4b1e/files/pdf"}
    assert route_template(scope) == "/api/v1/versions/{version_id}/files/{fmt}"
    assert route_template({"path": "/nope"}) == "<unmatched>"


def test_timestamps_and_dates_are_not_mistaken_for_phones():
    assert redact("2026-11-29 18:19:39,980 INFO started") == "2026-11-29 18:19:39,980 INFO started"
    assert redact("between 2025-06-01 and 2026-01-01") == "between 2025-06-01 and 2026-01-01"
    assert redact("call +91 98765 43210") == "call [PHONE]"


def test_text_formatter_keeps_timestamp_prefix():
    fmt = RedactingFormatter("%(asctime)s %(levelname)s %(message)s")
    line = fmt.format(_record("user %s", "a@b.co"))
    assert "[PHONE]" not in line and line.endswith("WARNING user [EMAIL]")
    assert line[:4].isdigit()  # the timestamp survived


def test_selector_loop_factory_returns_a_selector_loop():
    import asyncio

    from app.serve import selector_loop

    loop = selector_loop()
    try:
        assert isinstance(loop, asyncio.SelectorEventLoop)
    finally:
        loop.close()
