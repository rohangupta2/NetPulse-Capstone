"""Device route definitions."""

from fastapi import APIRouter, status

from app.models import (
	AlertResponse,
	DeviceCreate,
	DeviceProbeResponse,
	DeviceResponse,
	DeviceSummary,
	StatusUpdate,
)
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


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
	return device_service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
async def list_devices() -> list[DeviceResponse]:
	return device_service.list()


@router.get("/devices/summary", response_model=DeviceSummary)
async def get_device_summary() -> DeviceSummary:
	return device_service.get_device_summary()


@router.get(
	"/devices/{device_id}",
	response_model=DeviceResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
async def get_device(device_id: str) -> DeviceResponse:
	return device_service.get(device_id)


@router.get(
	"/devices/{device_id}/probe",
	response_model=DeviceProbeResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
async def probe_device(device_id: str) -> dict[str, str | bool]:
	device_service.get(device_id)
	return await simulate_device_probe(device_id)


@router.patch(
	"/devices/{device_id}/status",
	response_model=DeviceResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
async def update_device_status(device_id: str, update: StatusUpdate) -> DeviceResponse:
	return device_service.update_status(device_id, update)


@router.get("/alerts", response_model=list[AlertResponse])
async def list_alerts() -> list[AlertResponse]:
	return device_repository.list_alerts()


@router.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
	return {"status": "ok"}
