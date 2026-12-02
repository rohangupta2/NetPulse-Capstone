"""Application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.db.database import engine
from app.db.models import create_schema
from app.routes.devices import router as devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    await run_in_threadpool(create_schema)
    try:
        yield
    finally:
        await run_in_threadpool(engine.dispose)


app = FastAPI(title="NetPulse", lifespan=lifespan)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_duplicate_device(
    _request: Request, exc: DeviceAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


@app.exception_handler(DeviceNotFoundError)
async def handle_missing_device(
    _request: Request, exc: DeviceNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


app.include_router(devices_router)
