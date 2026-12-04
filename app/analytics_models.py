"""Response models for the device and alert analytics API."""

from datetime import datetime

from pydantic import BaseModel

from app.models import DeviceType


class DeviceStatusCounts(BaseModel):
    online: int = 0
    offline: int = 0


class DeviceTypeCounts(DeviceStatusCounts):
    device_type: DeviceType
    total: int


class DeviceAlertCount(BaseModel):
    device_id: str
    device_name: str
    device_type: DeviceType
    alert_count: int


class LatestAlert(BaseModel):
    alert_id: int
    device_id: str
    device_name: str | None
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    counts_by_status: DeviceStatusCounts
    counts_by_type: list[DeviceTypeCounts]
    total_alerts: int
    alert_counts_by_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]
