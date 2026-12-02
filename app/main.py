"""Application entry point."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.routes.devices import router as devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

app = FastAPI(title="NetPulse")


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
