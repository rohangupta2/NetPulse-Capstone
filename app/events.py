"""Application event definitions and handling."""

from app.repositories.device_repository import InMemoryDeviceRepository


def create_offline_alert(
	repository: InMemoryDeviceRepository, device_id: str
) -> None:
	# TODO: Create and store an alert for the device going offline.
	pass