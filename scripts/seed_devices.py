"""Insert the Hands-on 5 demo devices into the existing SQLite database."""

from pathlib import Path
import sys

# Support the lab's direct invocation from the project root.
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import session_scope
from app.db.models import create_schema
from app.models import DeviceCreate, DeviceStatus, DeviceType
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


DEMO_ROWS: tuple[tuple[str, DeviceType, str, DeviceStatus], ...] = (
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices() -> tuple[int, int]:
    create_schema()
    with session_scope(write=True) as session:
        repository = SQLAlchemyDeviceRepository(session)
        devices = repository.list_devices()
        existing_ips = {device.ip_address for device in devices}
        existing_ids = {device.device_id for device in devices}
        inserted = 0

        for name, device_type, ip_address, status in DEMO_ROWS:
            if ip_address in existing_ips:
                continue

            base = f"DEMO-{ip_address.replace('.', '-')}"
            device_id = base
            suffix = 2
            while device_id in existing_ids:
                device_id = f"{base}-{suffix}"
                suffix += 1

            repository.add_device(DeviceCreate(
                device_id=device_id, name=name, device_type=device_type,
                ip_address=ip_address, status=status,
            ))
            existing_ips.add(ip_address)
            existing_ids.add(device_id)
            inserted += 1

    return inserted, len(DEMO_ROWS) - inserted


if __name__ == "__main__":
    inserted, skipped = seed_devices()
    print(f"Inserted: {inserted} | Skipped: {skipped}")
