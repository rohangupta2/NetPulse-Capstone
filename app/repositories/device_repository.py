"""In-memory implementation of the device repository contract."""

from typing import Any

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class InMemoryDeviceRepository:
	def __init__(self) -> None:
		self._devices: dict[str, dict[str, Any]] = {}
		self._alerts: list[dict[str, Any]] = []

	def add_device(self, device: DeviceCreate) -> DeviceResponse:
		record = device.model_dump()
		self._devices[device.device_id] = record
		return DeviceResponse.model_validate(record.copy())

	def list_devices(self) -> list[DeviceResponse]:
		return [
			DeviceResponse.model_validate(record.copy())
			for record in self._devices.values()
		]

	def get_device(self, device_id: str) -> DeviceResponse | None:
		record = self._devices.get(device_id)
		if record is None:
			return None
		return DeviceResponse.model_validate(record.copy())

	def update_status(
		self, device_id: str, update: StatusUpdate
	) -> DeviceResponse | None:
		record = self._devices.get(device_id)
		if record is None:
			return None

		record["status"] = update.status
		return DeviceResponse.model_validate(record.copy())

	def save_alert(self, alert: AlertResponse) -> AlertResponse:
		record = alert.model_dump()
		self._alerts.append(record)
		return AlertResponse.model_validate(record.copy())

	def list_alerts(self) -> list[AlertResponse]:
		return [
			AlertResponse.model_validate(record.copy()) for record in self._alerts
		]
