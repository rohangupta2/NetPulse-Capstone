"""Application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from app.config import CORS_ORIGINS
from app.db.database import engine
from app.db.models import create_schema
from app.logging_config import configure_logging, safe_label
from app.request_tracing import REQUEST_ID_HEADER, SECURITY_HEADERS, RequestTracingMiddleware
from app.routes.analytics import router as analytics_router
from app.routes.auth import router as auth_router
from app.routes.devices import router as devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


logger = structlog.get_logger("netpulse.errors")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    await run_in_threadpool(create_schema)
    try:
        yield
    finally:
        await run_in_threadpool(engine.dispose)


app = FastAPI(title="NetPulse", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type", REQUEST_ID_HEADER],
    expose_headers=[REQUEST_ID_HEADER, "WWW-Authenticate"],
)
app.add_middleware(RequestTracingMiddleware)


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, _exc: Exception) -> PlainTextResponse:
    # Starlette sends this response outside the request middleware on server errors.
    return PlainTextResponse(
        "Internal Server Error",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        headers=SECURITY_HEADERS | {REQUEST_ID_HEADER: request.state.request_id},
    )


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    if request.url.path == "/auth/login":
        detail = "Invalid login request"
    else:
        detail = [{key: issue[key] for key in ("loc", "msg", "type")} for issue in exc.errors()]
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": detail})


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_duplicate_device(
    _request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
    logger.warning(
        "device_already_exists",
        error_type=type(exc).__name__,
        device_id=safe_label(exc.device_id),
    )
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


@app.exception_handler(DeviceNotFoundError)
async def handle_missing_device(
    _request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
    logger.warning(
        "device_not_found",
        error_type=type(exc).__name__,
        device_id=safe_label(exc.device_id),
    )
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


app.include_router(devices_router)
app.include_router(analytics_router)
app.include_router(auth_router)
