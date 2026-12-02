"""Show the four CRUD operations using a disposable SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow
from app.models import DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as directory:
        url = URL.create("sqlite", database=str(Path(directory) / "crud.db"))
        engine = create_engine(url)
        try:
            Base.metadata.create_all(engine)
            device = DeviceCreate(
                device_id="DEMO-1",
                name="Demo Router",
                device_type="router",
                ip_address="192.168.10.1",
            )

            with Session(engine) as session, session.begin():
                service = DeviceService(SQLAlchemyDeviceRepository(session))
                print(f"Create: registered {service.register(device).device_id}")

            with Session(engine) as session, session.begin():
                service = DeviceService(SQLAlchemyDeviceRepository(session))
                print(f"Read: found {service.get(device.device_id).name}")
                updated = service.update_status(
                    device.device_id, StatusUpdate(status="offline")
                )
                print(f"Update: {updated.device_id} is {updated.status}")

            with Session(engine) as session, session.begin():
                row = session.get(DeviceRow, device.device_id)
                assert row is not None
                session.delete(row)

            with Session(engine) as session:
                assert session.get(DeviceRow, device.device_id) is None
                print(f"Delete: confirmed {device.device_id} was removed from the demo database")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
