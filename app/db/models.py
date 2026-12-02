"""SQLAlchemy mappings for persisted devices and alerts."""

from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base, engine


class DeviceRow(Base):
    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str]
    device_type: Mapped[str]
    ip_address: Mapped[str]
    status: Mapped[str]


class AlertRow(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[str]
    message: Mapped[str]
    timestamp: Mapped[datetime] = mapped_column(DateTime)


def create_schema() -> None:
    Base.metadata.create_all(bind=engine)
