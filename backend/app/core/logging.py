"""PII-safe logging.

Resumes are personal data. These rules keep it out of the logs:
  1. Never log request/response bodies, query strings, resume or JD text, prompts
     or LLM outputs. Log IDs (user UUID, application UUID, evidence IDs) instead.
  2. Every formatted line, tracebacks included, passes through `redact()`. It masks
     emails, phone numbers, bearer tokens, JWTs, API keys and URLs with query strings
     as a safety net for mistakes.
  3. Third-party exceptions (LLM providers) may echo prompts. Log their type at
     WARNING and the (redacted) traceback only at DEBUG. Use `log_failure()`.

Output is JSON lines (LOG_FORMAT=json, for production log collectors) or text.
"""

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime

from app.core.config import get_settings

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Order matters: the most specific patterns run first.
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+"), "Bearer [REDACTED]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[JWT]"),
    (re.compile(r"\b(sk|pk|rk)[-_][A-Za-z0-9_-]{16,}\b"), "[API_KEY]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"), "[API_KEY]"),
    (re.compile(r"(?i)\b(api[_-]?key|password|secret|token)(\s*[=:]\s*)\S+"), r"\1\2[REDACTED]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[EMAIL]"),
    (re.compile(r"(?<![\w/-])\+?\d[\d\s().-]{8,}\d(?![\w/-])"), "[PHONE]"),
    (re.compile(r"(https?://[^\s?#]+)\?[^\s#]+"), r"\1?[QUERY]"),
]

MAX_LINE = 4000  # stop a pasted document from flooding a log line


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    if len(text) > MAX_LINE:
        text = text[:MAX_LINE] + f"… [truncated {len(text) - MAX_LINE} chars]"
    return text


class RedactingFormatter(logging.Formatter):
    """Formats normally, then redacts the whole result, traceback included."""

    def format(self, record: logging.LogRecord) -> str:
        record.request_id = request_id_var.get() or "-"
        return redact(super().format(record))


class JsonFormatter(RedactingFormatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        for key in ("http", "user_id", "duration_ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return redact(json.dumps(payload, default=str))


def configure_logging() -> None:
    s = get_settings()
    handler = logging.StreamHandler(sys.stdout)
    if s.log_format == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            RedactingFormatter("%(asctime)s %(levelname)-7s [%(request_id)s] %(name)s: %(message)s")
        )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(s.log_level.upper())
    # uvicorn installs its own handlers. Route them through ours so they are redacted too,
    # and silence its access log: ours (app/core/request_log.py) omits query strings and IPs.
    for name in ("uvicorn", "uvicorn.error"):
        logging.getLogger(name).handlers = []
        logging.getLogger(name).propagate = True
    access = logging.getLogger("uvicorn.access")
    access.handlers = []
    access.propagate = False
    # Third-party HTTP clients can log full URLs/headers at DEBUG.
    for noisy in ("httpx", "httpcore", "openai", "urllib3"):
        logging.getLogger(noisy).setLevel(max(logging.WARNING, root.level))


def log_failure(logger: logging.Logger, what: str, exc: BaseException) -> None:
    """Log a third-party failure without its message (it may contain prompt text)."""
    logger.warning("%s failed: %s", what, type(exc).__name__)
    logger.debug("%s traceback", what, exc_info=exc)
