"""Demonstrate SQLAlchemy CRUD operations in a disposable SQLite database."""

from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.models import Base, DeviceRow
from app.devices import DeviceStatus, DeviceType


def main() -> None:
    print("SQLite CRUD demo using a temporary database")
    with TemporaryDirectory() as directory:
        database = Path(directory) / "crud-demo.db"
        engine = create_engine(f"sqlite:///{database}")
        try:
            Base.metadata.create_all(bind=engine)
            with Session(engine) as session, session.begin():
                device_id = "DEMO-101"
                device = DeviceRow(
                    device_id=device_id,
                    name="Demo Router",
                    device_type=DeviceType.ROUTER.value,
                    ip_address="192.168.10.100",
                    status=DeviceStatus.ONLINE.value,
                )
                session.add(device)
                session.flush()
                print(f"Create: inserted {device_id} with status {device.status}.")

                existing = session.scalars(
                    select(DeviceRow).where(DeviceRow.device_id == device_id)
                ).one()
                print(f"Read: looked up {existing.device_id} ({existing.name}).")

                existing.status = DeviceStatus.OFFLINE.value
                session.flush()
                print(f"Update: changed {device_id} to {existing.status}.")

                session.delete(existing)
                session.flush()
                if session.get(DeviceRow, device_id) is not None:
                    raise RuntimeError(f"Device {device_id} still exists after deletion.")
                print(f"Delete: removed {device_id} and confirmed it was absent.")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
