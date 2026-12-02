"""Device route definitions."""

from fastapi import APIRouter, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
	DeviceAlreadyExistsError,
	DeviceNotFoundError,
	DeviceService,
)


router = APIRouter()
device_repository = InMemoryDeviceRepository()
device_service = DeviceService(device_repository)

# These handlers only use memory. Keeping them on the event loop lets each
# status check, update and alert save run together without a thread interleaving.

@router.post(
	"/devices",
	response_model=DeviceResponse,
	status_code=status.HTTP_201_CREATED,
	responses={status.HTTP_409_CONFLICT: {"description": "Device ID already registered"}},
)
async def create_device(device: DeviceCreate) -> DeviceResponse:
	try:
		return device_service.register(device)
	except DeviceAlreadyExistsError as exc:
		raise HTTPException(
			status_code=status.HTTP_409_CONFLICT, detail=str(exc)
		) from exc


@router.get("/devices", response_model=list[DeviceResponse])
async def list_devices() -> list[DeviceResponse]:
	return device_service.list()


@router.get(
	"/devices/{device_id}",
	response_model=DeviceResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
async def get_device(device_id: str) -> DeviceResponse:
	try:
		return device_service.get(device_id)
	except DeviceNotFoundError as exc:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
		) from exc


@router.patch(
	"/devices/{device_id}/status",
	response_model=DeviceResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
async def update_device_status(device_id: str, update: StatusUpdate) -> DeviceResponse:
	try:
		return device_service.update_status(device_id, update)
	except DeviceNotFoundError as exc:
		raise HTTPException(
			status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
		) from exc


@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts() -> list[AlertResponse]:
	return device_repository.list_alerts()


@router.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
	return {"status": "ok"}
