"""Device application service."""

from app.events import create_offline_alert
from app.models import (
	DeviceCreate,
	DeviceResponse,
	DeviceStatus,
	DeviceSummary,
	StatusUpdate,
)
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
	"""Raised when registering a device ID that is already in use."""


class DeviceNotFoundError(Exception):
	"""Raised when a requested device does not exist."""


class DeviceService:
	def __init__(self, repository: DeviceRepository) -> None:
		self._repository = repository

	def register(self, device: DeviceCreate) -> DeviceResponse:
		if self._repository.get_device(device.device_id) is not None:
			raise DeviceAlreadyExistsError(
				f"Device '{device.device_id}' is already registered"
			)
		return self._repository.add_device(device)

	def list(self) -> list[DeviceResponse]:
		return self._repository.list_devices()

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
			raise DeviceNotFoundError(f"Device '{device_id}' was not found")
		return device

	def update_status(
		self, device_id: str, update: StatusUpdate
	) -> DeviceResponse:
		device = self._repository.get_device(device_id)
		if device is None:
			raise DeviceNotFoundError(f"Device '{device_id}' was not found")

		updated_device = self._repository.update_status(device_id, update)
		if updated_device is None:
			raise DeviceNotFoundError(f"Device '{device_id}' was not found")

		if device.status == "online" and update.status == "offline":
			create_offline_alert(self._repository, device_id)

		return updated_device
