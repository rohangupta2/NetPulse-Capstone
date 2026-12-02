"""Storage operations used by the device service and alert handling."""

from typing import Protocol

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceCreate) -> DeviceResponse: ...

    def list_devices(self) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(
        self, device_id: str, update: StatusUpdate
    ) -> DeviceResponse | None: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...
