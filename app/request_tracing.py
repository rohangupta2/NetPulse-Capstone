"""Correlate HTTP responses and safe application logs."""

from pathlib import PurePath
from time import perf_counter
from traceback import extract_tb
from uuid import uuid4

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.logging_config import collect_workflow_events, safe_label


logger = structlog.get_logger("netpulse.http")
REQUEST_ID_HEADER = "X-Request-ID"
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cache-Control": "no-store",
}


class RequestTracingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        clear_contextvars()
        incoming = Headers(scope=scope).getlist(REQUEST_ID_HEADER)
        supplied = safe_label(incoming[0]) if len(incoming) == 1 else None
        request_id = supplied or uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        bind_contextvars(request_id=request_id)
        start = perf_counter()
        status_code = 500

        with collect_workflow_events() as events:
            async def send_with_request_id(message: Message) -> None:
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    headers = MutableHeaders(scope=message)
                    headers.update(SECURITY_HEADERS)
                    headers[REQUEST_ID_HEADER] = request_id
                    # Function-scoped DB dependencies have committed by this point.
                    if 200 <= status_code < 300:
                        for event_logger, event, fields in events:
                            event_logger.info(event, **fields)
                await send(message)

            try:
                await self.app(scope, receive, send_with_request_id)
            except Exception as exc:
                # Traceback lines and exception text can contain SQL or credentials.
                stack_trace = [
                    {
                        "file": PurePath(frame.filename).name,
                        "line": frame.lineno,
                        "function": frame.name,
                    }
                    for frame in extract_tb(exc.__traceback__)
                ]
                logger.error(
                    "request_failed", error_type=type(exc).__name__, stack_trace=stack_trace
                )
                raise
            finally:
                try:
                    route = scope.get("route")
                    logger.info(
                        "request_completed",
                        method=scope["method"],
                        path=getattr(route, "path", scope["path"]),
                        status_code=status_code,
                        duration_ms=round((perf_counter() - start) * 1000, 3),
                    )
                finally:
                    clear_contextvars()
