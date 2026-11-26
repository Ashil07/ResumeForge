import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient

from app.core import ratelimit
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.ratelimit import Limit, RateLimited, SlidingWindowLimiter


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_sliding_window_blocks_then_recovers():
    clock = FakeClock()
    lim = SlidingWindowLimiter(clock)
    rule = Limit(3, 60)
    for _ in range(3):
        lim.hit("k", rule)
    with pytest.raises(RateLimited) as exc:
        lim.hit("k", rule)
    assert exc.value.headers == {"Retry-After": "60"}
    assert exc.value.details["retry_after"] == 60

    clock.t += 30  # still inside the window
    with pytest.raises(RateLimited) as exc:
        lim.hit("k", rule)
    assert exc.value.details["retry_after"] == 30

    clock.t += 30  # the first hits have expired
    lim.hit("k", rule)


def test_keys_are_independent():
    lim = SlidingWindowLimiter(FakeClock())
    rule = Limit(1, 60)
    lim.hit("user:a", rule)
    lim.hit("user:b", rule)
    with pytest.raises(RateLimited):
        lim.hit("user:a", rule)


def test_sweep_drops_stale_keys():
    clock = FakeClock()
    lim = SlidingWindowLimiter(clock)
    lim.hit("old", Limit(5, 60))
    clock.t += 10 * 3600
    lim._sweep(clock.t)
    assert "old" not in lim._hits


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", True)
    ratelimit.limiter.reset()
    yield
    ratelimit.limiter.reset()


async def test_429_response_has_envelope_and_retry_after(enabled, monkeypatch):
    monkeypatch.setitem(ratelimit.LIMITS, "login_ip", Limit(2, 60))
    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)

    @app.post("/login")
    async def login(request: Request):
        ratelimit.check("login_ip", ratelimit.client_ip(request))
        return {"ok": True}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        assert (await c.post("/login")).status_code == 200
        assert (await c.post("/login")).status_code == 200
        res = await c.post("/login")
    assert res.status_code == 429
    assert res.headers["retry-after"] in ("59", "60")  # real clock
    assert res.json()["error"]["code"] == "RATE_LIMITED"


def test_disabled_is_a_noop(monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    for _ in range(100):
        ratelimit.check("register_ip", "1.2.3.4")


def test_forwarded_for_only_when_trusted(monkeypatch):
    scope = {
        "type": "http",
        "client": ("10.0.0.1", 1234),
        "headers": [(b"x-forwarded-for", b"203.0.113.7, 10.0.0.1")],
    }
    req = Request(scope)
    monkeypatch.setattr(get_settings(), "trust_proxy_headers", False)
    assert ratelimit.client_ip(req) == "10.0.0.1"  # can't be spoofed by a header
    monkeypatch.setattr(get_settings(), "trust_proxy_headers", True)
    assert ratelimit.client_ip(req) == "203.0.113.7"
