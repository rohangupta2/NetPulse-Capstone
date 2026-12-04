"""Device route definitions."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
import structlog

from app.auth import get_current_user, require_admin
from app.db.dependencies import DeviceServiceDependency, RepositoryDependency
from app.logging_config import safe_label
from app.models import (
	AlertResponse,
	DeviceCreate,
	DeviceListQuery,
	DeviceProbeResponse,
	DeviceResponse,
	DeviceSummary,
	StatusUpdate,
)
from app.services.probe import simulate_device_probe


router = APIRouter()
logger = structlog.get_logger("netpulse.routes.devices")

@router.post(
	"/devices",
	response_model=DeviceResponse,
	status_code=status.HTTP_201_CREATED,
	dependencies=[Depends(require_admin)],
	responses={status.HTTP_409_CONFLICT: {"description": "Device ID already registered"}},
)
def create_device(
	device: DeviceCreate, device_service: DeviceServiceDependency
) -> DeviceResponse:
	logger.info("device_registration_requested", device_id=safe_label(device.device_id))
	return device_service.register(device)


@router.get("/devices", response_model=list[DeviceResponse], dependencies=[Depends(get_current_user)])
def list_devices(
	query: Annotated[DeviceListQuery, Query()], device_service: DeviceServiceDependency
) -> list[DeviceResponse]:
	return device_service.find_devices(query)


@router.get("/devices/summary", response_model=DeviceSummary, dependencies=[Depends(get_current_user)])
def get_device_summary(device_service: DeviceServiceDependency) -> DeviceSummary:
	return device_service.get_device_summary()


@router.get(
	"/devices/{device_id}",
	response_model=DeviceResponse,
	dependencies=[Depends(get_current_user)],
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def get_device(
	device_id: str, device_service: DeviceServiceDependency
) -> DeviceResponse:
	return device_service.get(device_id)


def require_device(device_id: str, device_service: DeviceServiceDependency) -> None:
	device_service.get(device_id)


@router.get(
	"/devices/{device_id}/probe",
	response_model=DeviceProbeResponse,
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
	dependencies=[Depends(get_current_user), Depends(require_device)],
)
async def probe_device(device_id: str) -> dict[str, str | bool]:
	return await simulate_device_probe(device_id)


@router.patch(
	"/devices/{device_id}/status",
	response_model=DeviceResponse,
	dependencies=[Depends(require_admin)],
	responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def update_device_status(
	device_id: str, update: StatusUpdate, device_service: DeviceServiceDependency
) -> DeviceResponse:
	return device_service.update_status(device_id, update)


@router.get("/alerts", response_model=list[AlertResponse], dependencies=[Depends(get_current_user)])
def list_alerts(repository: RepositoryDependency) -> list[AlertResponse]:
	return repository.list_alerts()


@router.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
	return {"status": "ok"}
