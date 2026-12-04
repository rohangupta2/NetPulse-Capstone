"""Read-only analytics for the NetPulse dashboard."""

from fastapi import APIRouter, Depends

from app.analytics_models import DeviceAnalytics
from app.auth import get_current_user
from app.db.dependencies import AnalyticsRepositoryDependency


router = APIRouter(prefix="/analytics", tags=["Analytics"], dependencies=[Depends(get_current_user)])


@router.get("/devices", response_model=DeviceAnalytics)
def get_device_analytics(repository: AnalyticsRepositoryDependency) -> DeviceAnalytics:
    return repository.get_device_analytics()
