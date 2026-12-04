"""Device application service."""

from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.logging_config import log_after_commit, safe_label
from app.models import (
	DeviceCreate,
	DeviceListQuery,
	DeviceResponse,
	DeviceStatus,
	DeviceSummary,
	StatusUpdate,
)
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger("netpulse.services.devices")
DEFAULT_PAGE_SIZE = 10


class DeviceAlreadyExistsError(Exception):
	"""Raised when registering a device ID that is already in use."""

	def __init__(self, device_id: str) -> None:
		self.device_id = device_id
		super().__init__(f"Device '{device_id}' is already registered")


class DeviceNotFoundError(Exception):
	"""Raised when a requested device does not exist."""

	def __init__(self, device_id: str) -> None:
		self.device_id = device_id
		super().__init__(f"Device '{device_id}' was not found")


class DeviceService:
	def __init__(self, repository: DeviceRepository) -> None:
		self._repository = repository

	def register(self, device: DeviceCreate) -> DeviceResponse:
		if self._repository.get_device(device.device_id) is not None:
			raise DeviceAlreadyExistsError(device.device_id)
		registered = self._repository.add_device(device)
		log_after_commit(logger, "device_registered", device_id=safe_label(device.device_id))
		return registered

	def list(self) -> list[DeviceResponse]:
		return self._repository.list_devices()

	def find_devices(self, query: DeviceListQuery) -> list[DeviceResponse]:
		search = (query.search or "").strip().casefold()
		matches = sorted(
			(
				device for device in self.list()
				if (query.status is None or device.status == query.status)
				and (query.device_type is None or device.device_type == query.device_type)
				and search in device.name.casefold()
			),
			key=lambda device: device.device_id,
		)
		if query.limit is None and query.offset is None:
			return matches

		start = query.offset or 0
		size = query.limit if query.limit is not None else DEFAULT_PAGE_SIZE
		return matches[start : start + size]

	def get_device_summary(self) -> DeviceSummary:
		devices = self._repository.list_devices()
		counts: dict[DeviceStatus, int] = {"online": 0, "offline": 0}
		for device in devices:
			counts[device.status] += 1

		return DeviceSummary(
			total_devices=len(devices),
			online_count=counts["online"],
			offline_count=counts["offline"],
			device_types=sorted({device.device_type for device in devices}),
		)

	def get(self, device_id: str) -> DeviceResponse:
		device = self._repository.get_device(device_id)
		if device is None:
			raise DeviceNotFoundError(device_id)
		return device

	def update_status(
		self, device_id: str, update: StatusUpdate
	) -> DeviceResponse:
		device = self._repository.get_device(device_id)
		if device is None:
			raise DeviceNotFoundError(device_id)

		updated_device = self._repository.update_status(device_id, update)
		if updated_device is None:
			raise DeviceNotFoundError(device_id)

		if device.status != updated_device.status:
			log_after_commit(
				logger, "device_status_changed", device_id=safe_label(device_id),
				previous_status=device.status, status=updated_device.status,
			)

		if device.status == "online" and update.status == "offline":
			create_offline_alert(self._repository, device_id)
			log_after_commit(logger, "offline_alert_created", device_id=safe_label(device_id))

		return updated_device
