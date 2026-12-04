"""Read-only analytics for the NetPulse dashboard."""

from fastapi import APIRouter

from app.analytics_models import DeviceAnalytics
from app.db.dependencies import AnalyticsRepositoryDependency


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/devices", response_model=DeviceAnalytics)
def get_device_analytics(repository: AnalyticsRepositoryDependency) -> DeviceAnalytics:
    return repository.get_device_analytics()
