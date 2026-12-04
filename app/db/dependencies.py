"""Build a repository and service around the same request session."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.database import get_analytics_session, get_session
from app.repositories.contracts import DeviceRepository
from app.repositories.sqlalchemy_analytics_repository import SQLAlchemyAnalyticsRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def get_repository(
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> DeviceRepository:
    return SQLAlchemyDeviceRepository(session)


RepositoryDependency = Annotated[DeviceRepository, Depends(get_repository)]


def get_device_service(repository: RepositoryDependency) -> DeviceService:
    return DeviceService(repository)


DeviceServiceDependency = Annotated[DeviceService, Depends(get_device_service)]


def get_analytics_repository(
    session: Annotated[Session, Depends(get_analytics_session, scope="function")],
) -> SQLAlchemyAnalyticsRepository:
    return SQLAlchemyAnalyticsRepository(session)


AnalyticsRepositoryDependency = Annotated[
    SQLAlchemyAnalyticsRepository, Depends(get_analytics_repository)
]
