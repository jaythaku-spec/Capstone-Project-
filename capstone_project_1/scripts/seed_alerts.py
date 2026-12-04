"""Back up SQLite before adding or removing the Hands-on 7 demo alerts."""

import argparse
import os
import sqlite3
import sys
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import mkstemp

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import Request
from sqlalchemy import case, inspect, select

from app.db import database
from app.db.models import AlertRow, DeviceRow
from app.devices import DeviceStatus


DEMO_ALERTS = (
    (0, 18, "[DEMO:Hands-on 7/01] Interface health check reported the device offline."),
    (0, 2, "[DEMO:Hands-on 7/02] The device remains offline after a follow-up check."),
    (1, 12, "[DEMO:Hands-on 7/03] A scheduled check received no device response."),
    (2, 7, "[DEMO:Hands-on 7/04] The device missed a scheduled health check."),
)
DEMO_MESSAGES = tuple(message for _, _, message in DEMO_ALERTS)


@dataclass(frozen=True)
class DemoRun:
    backup_path: Path
    inserted: int
    skipped: int
    removed: int
    alert_ids: list[int]


def backup_database(path: Path) -> Path:
    directory = path.parent / "backups"
    directory.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    descriptor, filename = mkstemp(prefix=f"netpulse-before-demo-{stamp}-", suffix=".db", dir=directory)
    os.close(descriptor)
    destination = Path(filename)
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(destination)) as target:
                source.backup(target)
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination


def run_demo(*, cleanup: bool = False) -> DemoRun:
    path = Path(database.engine.url.database or "netpulse.db").resolve()
    if not path.is_file():
        raise ValueError("The SQLite database does not exist. Start NetPulse from its project directory.")
    inspector = inspect(database.engine)
    if not inspector.has_table("alerts") or not inspector.has_table("devices"):
        raise ValueError("SQLite needs the existing devices and alerts tables before this demo can run.")

    request = Request({"type": "http", "method": "POST"})
    with contextmanager(database.get_session)(request) as session:
        demo_rows = select(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)).order_by(AlertRow.id)
        existing = session.scalars(demo_rows).all()

        # Reserve the write transaction while the separate read connection backs up the file.
        if cleanup:
            backup = backup_database(path)
            removed_ids = [alert.id for alert in existing]
            for alert in existing:
                session.delete(alert)
            return DemoRun(backup, 0, 0, len(removed_ids), removed_ids)

        devices = session.scalars(select(DeviceRow.device_id).order_by(
            case(
                (DeviceRow.device_id == "RTR-103", 0),
                (DeviceRow.status == DeviceStatus.OFFLINE, 1),
                else_=2,
            ),
            DeviceRow.device_id,
        )).all()
        if not devices:
            raise ValueError("Register at least one device before seeding demo alerts.")

        backup = backup_database(path)
        existing_messages = {alert.message for alert in existing}
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        inserted = 0
        for device_index, minutes_ago, message in DEMO_ALERTS:
            if message in existing_messages:
                continue
            session.add(AlertRow(
                device_id=devices[min(device_index, len(devices) - 1)],
                message=message,
                timestamp=now - timedelta(minutes=minutes_ago),
            ))
            inserted += 1

        alert_ids = [alert.id for alert in session.scalars(demo_rows)]
        return DemoRun(backup, inserted, len(DEMO_ALERTS) - inserted, 0, alert_ids)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cleanup", action="store_true", help="Remove only these four marked demo alerts.")
    args = parser.parse_args()
    try:
        result = run_demo(cleanup=args.cleanup)
    except ValueError as error:
        parser.exit(1, f"{error}\n")

    print(f"Backup: {os.path.relpath(result.backup_path)}")
    if args.cleanup:
        print(f"Removed: {result.removed}")
        print("Removed alert IDs:", ", ".join(map(str, result.alert_ids)) or "none")
    else:
        print(f"Inserted: {result.inserted}")
        print(f"Skipped: {result.skipped}")
        print("Demo alert IDs:", ", ".join(map(str, result.alert_ids)) or "none")


if __name__ == "__main__":
    main()
