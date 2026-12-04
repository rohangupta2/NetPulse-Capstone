"""Back up SQLite, then seed or clean up only the reserved Hands-on 7 alerts."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys
from tempfile import NamedTemporaryFile

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import database
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = (
    ("[NetPulse H7 DEMO 01] Device did not respond to a simulated check", 0),
    ("[NetPulse H7 DEMO 02] Simulated follow-up check also timed out", 0),
    ("[NetPulse H7 DEMO 03] Simulated monitoring alert", 1),
    ("[NetPulse H7 DEMO 04] Simulated network interruption", 2),
)
DEMO_MESSAGES = tuple(message for message, _ in DEMO_ALERTS)


def backup_database(source: Path, directory: Path) -> Path:
    if not source.is_file():
        raise ValueError("No local NetPulse database found. Run this from the project root.")

    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
        for table, required in (
            ("devices", {"device_id", "status", "device_type"}),
            ("alerts", {"id", "device_id", "message", "timestamp"}),
        ):
            columns = {row[1] for row in original.execute(f"PRAGMA table_info({table})")}
            if not required <= columns:
                raise ValueError(f"The existing SQLite schema is missing required {table} columns.")

        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        with NamedTemporaryFile(
            dir=directory, prefix=f"netpulse-before-demo-{stamp}-", suffix=".sqlite3", delete=False
        ) as file:
            backup = Path(file.name)
        try:
            with closing(sqlite3.connect(backup)) as destination:
                original.backup(destination)
                if destination.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise sqlite3.DatabaseError("Backup did not pass integrity_check.")
        except BaseException:
            backup.unlink(missing_ok=True)
            raise

    return directory / backup.name


def _demo_rows(session: Session) -> list[AlertRow]:
    return list(session.scalars(
        select(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)).order_by(AlertRow.id)
    ))


def seed_demo_alerts(session: Session) -> tuple[list[int], list[int]]:
    already_seeded = _demo_rows(session)
    messages = {alert.message for alert in already_seeded}
    candidates = list(session.scalars(
        select(DeviceRow.device_id)
        .order_by((DeviceRow.status == "offline").desc(),
                  (DeviceRow.device_type == "router").desc(), DeviceRow.device_id)
        .limit(3)
    ))
    if not candidates:
        raise ValueError("No existing devices. Register a device or run the Hands-on 5 seed first.")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    inserted = [
        AlertRow(
            device_id=candidates[slot % len(candidates)],
            message=message,
            timestamp=now - timedelta(minutes=len(DEMO_ALERTS) - position - 1),
        )
        for position, (message, slot) in enumerate(DEMO_ALERTS)
        if message not in messages
    ]
    session.add_all(inserted)
    session.flush()
    return [alert.id for alert in inserted], [alert.id for alert in already_seeded]


def cleanup_demo_alerts(session: Session) -> list[int]:
    rows = _demo_rows(session)
    for row in rows:
        session.delete(row)
    return [row.id for row in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cleanup", action="store_true", help="Remove only the exact Hands-on 7 demo messages.")
    args = parser.parse_args()

    source = Path(database.engine.url.database or "")
    try:
        backup = backup_database(source, Path(".netpulse-backups"))
        print(f"SQLite backup verified: {backup}", flush=True)
        with database.session_scope(write=True) as session:
            if args.cleanup:
                removed = cleanup_demo_alerts(session)
            else:
                inserted, skipped = seed_demo_alerts(session)
    except (ValueError, sqlite3.Error) as error:
        parser.exit(1, f"{error}\n")

    if args.cleanup:
        print(f"Removed demo alerts: {len(removed)} | IDs: {removed}")
    else:
        print(f"Inserted demo alerts: {len(inserted)} | IDs: {inserted}")
        print(f"Skipped existing demo alerts: {len(skipped)} | IDs: {skipped}")


if __name__ == "__main__":
    main()
