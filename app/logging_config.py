"""Configure safe JSON logs for the NetPulse logger namespace."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
import logging
import re
import sys

import structlog
from structlog.typing import EventDict, WrappedLogger


_SENSITIVE_FIELDS = {
    "password", "hashed_password", "token", "access_token", "api_key", "authorization",
    "secret", "jwt_secret_key", "demo_admin_password", "demo_viewer_password",
}
_SAFE_LABEL = re.compile(r"[A-Za-z0-9_-]{1,64}")
_WorkflowEvent = tuple[structlog.stdlib.BoundLogger, str, dict[str, object]]
_workflow_events: ContextVar[list[_WorkflowEvent] | None] = ContextVar(
    "netpulse_workflow_events", default=None
)


def safe_label(value: str | None) -> str | None:
    return value if value is not None and _SAFE_LABEL.fullmatch(value) else None


def redact_sensitive_fields(
    _logger: WrappedLogger, _method: str, event: EventDict
) -> EventDict:
    for key in event:
        if key.lower() in _SENSITIVE_FIELDS:
            event[key] = "***"
    return event


def _hide_raw_uvicorn_errors(record: logging.LogRecord) -> bool:
    if record.exc_info and record.msg == "Exception in ASGI application\n":
        # The middleware has already recorded a traceback without exception text.
        record.exc_info = None
        record.exc_text = None
    return True


def _strip_uvicorn_query(record: logging.LogRecord) -> bool:
    args = record.args
    if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
        client, method, path, http_version, status = args
        record.args = (client, method, path.partition("?")[0], http_version, status)
    return True


@lru_cache(maxsize=1)
def configure_logging() -> None:
    handler = logging.StreamHandler(sys.__stderr__)
    handler.setFormatter(logging.Formatter("%(message)s"))

    logger = logging.getLogger("netpulse")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logging.getLogger("uvicorn.error").addFilter(_hide_raw_uvicorn_errors)
    logging.getLogger("uvicorn.access").addFilter(_strip_uvicorn_query)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive_fields,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


@contextmanager
def collect_workflow_events() -> Iterator[list[_WorkflowEvent]]:
    events: list[_WorkflowEvent] = []
    token = _workflow_events.set(events)
    try:
        yield events
    finally:
        _workflow_events.reset(token)


def log_after_commit(
    logger: structlog.stdlib.BoundLogger, event: str, **fields: object
) -> None:
    pending = _workflow_events.get()
    if pending is None:
        logger.info(event, **fields)
    else:
        # FastAPI copies the context to sync workers. They share this request's queue.
        pending.append((logger, event, fields))
