"""SQLAlchemy queries for the read-only analytics endpoint."""

from datetime import timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.analytics_models import (
    DeviceAlertCount, DeviceAnalytics, DeviceStatusCounts, DeviceTypeCounts, LatestAlert,
)
from app.db.models import AlertRow, DeviceRow
from app.models import DeviceStatus, DeviceType


DEVICE_TYPES: tuple[DeviceType, ...] = ("router", "switch", "server")
LATEST_ALERT_LIMIT = 5

DEVICE_GROUPS = (
    select(DeviceRow.device_type, DeviceRow.status, func.count().label("total"))
    .where(and_(
        DeviceRow.device_type.in_(DEVICE_TYPES),
        or_(DeviceRow.status == "online", DeviceRow.status == "offline"),
    ))
    .group_by(DeviceRow.device_type, DeviceRow.status)
    .order_by(DeviceRow.device_type, DeviceRow.status)
)


def _alerts_grouped_by_device(*, include_zero: bool):
    # COUNT(alerts.id) gives zero for a device on the unmatched side of the join.
    alert_count = func.count(AlertRow.id).label("alert_count")
    grouped = (
        select(DeviceRow.device_id, DeviceRow.name.label("device_name"), DeviceRow.device_type, alert_count)
        .join(AlertRow, AlertRow.device_id == DeviceRow.device_id, isouter=include_zero)
        .group_by(DeviceRow.device_id, DeviceRow.name, DeviceRow.device_type)
        .order_by(alert_count.desc(), DeviceRow.device_id)
    )
    return grouped if include_zero else grouped.having(alert_count > 1)


DEVICE_ALERT_COUNTS = _alerts_grouped_by_device(include_zero=True)
REPEATED_ALERT_DEVICES = _alerts_grouped_by_device(include_zero=False)

# Select the most recent events before looking up names. ID breaks timestamp ties.
recent_alerts = (
    select(AlertRow.id.label("alert_id"), AlertRow.device_id, AlertRow.message, AlertRow.timestamp)
    .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
    .limit(LATEST_ALERT_LIMIT)
    .subquery("recent_alerts")
)
LATEST_ALERTS = (
    select(recent_alerts, DeviceRow.name.label("device_name"))
    .outerjoin(DeviceRow, DeviceRow.device_id == recent_alerts.c.device_id)
    .order_by(recent_alerts.c.timestamp.desc(), recent_alerts.c.alert_id.desc())
)


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        grouped: dict[DeviceType, dict[DeviceStatus, int]] = {
            device_type: {"online": 0, "offline": 0} for device_type in DEVICE_TYPES
        }
        for device_type, status, count in self._session.execute(DEVICE_GROUPS):
            grouped[device_type][status] = count

        counts_by_type = [
            DeviceTypeCounts(device_type=kind, total=sum(counts.values()), **counts)
            for kind, counts in grouped.items()
        ]
        counts_by_status = DeviceStatusCounts(
            online=sum(row.online for row in counts_by_type),
            offline=sum(row.offline for row in counts_by_type),
        )

        return DeviceAnalytics(
            total_devices=counts_by_status.online + counts_by_status.offline,
            online_count=counts_by_status.online,
            offline_count=counts_by_status.offline,
            counts_by_type=counts_by_type,
            counts_by_status=counts_by_status,
            total_alerts=self._session.scalar(select(func.count(AlertRow.id))) or 0,
            alert_counts_by_device=[
                DeviceAlertCount.model_validate(row)
                for row in self._session.execute(DEVICE_ALERT_COUNTS).mappings()
            ],
            repeated_alert_devices=[
                DeviceAlertCount.model_validate(row)
                for row in self._session.execute(REPEATED_ALERT_DEVICES).mappings()
            ],
            latest_alerts=[
                LatestAlert.model_validate({**row, "timestamp": row.timestamp.replace(tzinfo=timezone.utc)})
                for row in self._session.execute(LATEST_ALERTS).mappings()
            ],
        )
