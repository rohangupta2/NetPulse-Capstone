"""Persist NetPulse domain objects with a caller-owned SQLAlchemy session."""

from datetime import timezone

from sqlalchemy import literal_column, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, device: DeviceCreate) -> DeviceResponse:
        row = DeviceRow(**device.model_dump())
        self._session.add(row)
        return DeviceResponse.model_validate(row, from_attributes=True)

    def list_devices(self) -> list[DeviceResponse]:
        # Preserve registration order, which the in-memory dictionary provided.
        rows = self._session.scalars(
            select(DeviceRow).order_by(literal_column("devices.rowid"))
        )
        return [DeviceResponse.model_validate(row, from_attributes=True) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._find_device(device_id)
        if row is None:
            return None
        return DeviceResponse.model_validate(row, from_attributes=True)

    def update_status(
        self, device_id: str, update: StatusUpdate
    ) -> DeviceResponse | None:
        row = self._find_device(device_id)
        if row is None:
            return None
        row.status = update.status
        return DeviceResponse.model_validate(row, from_attributes=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        timestamp = alert.timestamp
        if timestamp.tzinfo is not None:
            timestamp = timestamp.astimezone(timezone.utc).replace(tzinfo=None)
        row = AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=timestamp,
        )
        self._session.add(row)
        return self._to_alert(row)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id))
        return [self._to_alert(row) for row in rows]

    def _find_device(self, device_id: str) -> DeviceRow | None:
        return self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> AlertResponse:
        # SQLite stores the UTC timestamp without a time zone.
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=row.timestamp.replace(tzinfo=timezone.utc),
        )
