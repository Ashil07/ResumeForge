"""Request-ID + access-log middleware (pure ASGI, so it works with SSE streams).

One line per request with: method, route TEMPLATE (e.g. /api/v1/versions/{version_id}),
status and duration. Never: query strings, bodies, client IPs or emails. The
X-Request-ID header is accepted (if it looks safe) or generated, and returned
on the response so a user can quote it in a bug report.
"""

import logging
import re
import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import request_id_var

log = logging.getLogger("resumeforge.access")
_SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def route_template(scope: Scope) -> str:
    """'/api/v1/versions/3f2a…/files/pdf' -> '/api/v1/versions/{version_id}/files/{fmt}'.

    Included routers report their template without the prefix, so the prefix is
    taken from the real path: its leading segments, before the template's.
    """
    template = getattr(scope.get("route"), "path", None)
    if not template:
        return "<unmatched>"
    real = scope["path"].strip("/").split("/")
    tmpl = template.strip("/").split("/")
    prefix = real[: max(len(real) - len(tmpl), 0)]
    return "/" + "/".join([*prefix, *tmpl])


class RequestLogMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = dict(scope["headers"]).get(b"x-request-id", b"").decode("latin-1")
        rid = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex[:16]
        token = request_id_var.set(rid)
        start = time.perf_counter()
        status = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message.setdefault("headers", [])
                message["headers"] = [*message["headers"], (b"x-request-id", rid.encode())]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            path = route_template(scope)
            ms = round((time.perf_counter() - start) * 1000, 1)
            log.info(
                "%s %s %s %sms",
                scope["method"],
                path,
                status,
                ms,
                extra={
                    "http": {"method": scope["method"], "route": path, "status": status},
                    "duration_ms": ms,
                },
            )
            request_id_var.reset(token)
