"""Rate limiting: a sliding-window limiter kept in process memory.

Why: login and registration attract credential stuffing, and generation runs,
JD analysis and file parsing cost CPU and LLM tokens.

Limits are per key (IP, email or user id) over a time window. A request over
the limit gets 429 + Retry-After in the standard error envelope.

Limitation: the counters live in one process. With several API instances
behind a load balancer, move the store to Redis (same interface). That's
noted in docs/02-architecture.md.
"""

import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Request

from app.core.config import get_settings
from app.core.errors import AppError


@dataclass(frozen=True)
class Limit:
    max_hits: int
    window_s: int


# name -> limit. Tuned for a single user's normal use, with room to spare.
LIMITS: dict[str, Limit] = {
    "login_ip": Limit(20, 60),  # 20 attempts / minute / IP
    "login_email": Limit(10, 15 * 60),  # 10 attempts / 15 min / account
    "register_ip": Limit(5, 60 * 60),  # 5 sign-ups / hour / IP
    "generate": Limit(20, 60 * 60),  # 20 run starts or resumes / hour / user
    "analyze": Limit(30, 60 * 60),  # 30 JD analyses / hour / user
    "upload": Limit(30, 60 * 60),  # 30 resume/JD file parses / hour / user
    "export": Limit(60, 60 * 60),  # 60 PDF+DOCX renders / hour / user
}


class RateLimited(AppError):
    status_code = 429
    code = "RATE_LIMITED"

    def __init__(self, retry_after: int):
        super().__init__(
            f"Too many requests. Try again in {retry_after} seconds.",
            {"retry_after": retry_after},
        )
        self.headers = {"Retry-After": str(retry_after)}


class SlidingWindowLimiter:
    """Remembers hit timestamps per key and drops those older than the window.

    No await happens between reading and writing a key, so this is safe on
    a single asyncio event loop without a lock.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._calls = 0

    def hit(self, key: str, limit: Limit) -> None:
        """Record a hit, or raise RateLimited if the key is over its limit."""
        now = self.clock()
        q = self._hits.setdefault(key, deque())
        while q and q[0] <= now - limit.window_s:
            q.popleft()
        if len(q) >= limit.max_hits:
            retry = max(1, math.ceil(q[0] + limit.window_s - now))
            raise RateLimited(retry)
        q.append(now)
        self._calls += 1
        if self._calls % 1000 == 0:
            self._sweep(now)

    def _sweep(self, now: float) -> None:
        longest = max(limit.window_s for limit in LIMITS.values())
        stale = [k for k, q in self._hits.items() if not q or q[-1] <= now - longest]
        for k in stale:
            del self._hits[k]

    def reset(self) -> None:
        self._hits.clear()


limiter = SlidingWindowLimiter()


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def check(name: str, key: str) -> None:
    """Count a hit against LIMITS[name] for `key` (no-op when disabled)."""
    if get_settings().rate_limit_enabled:
        limiter.hit(f"{name}:{key}", LIMITS[name])
