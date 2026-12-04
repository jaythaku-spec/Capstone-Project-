"""Read a consistent device and alert snapshot using SQLite analytics queries."""

from datetime import timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.analytics import DeviceAlertCount, DeviceAnalytics, DeviceTypeCounts, LatestAlert
from app.db.models import AlertRow, DeviceRow
from app.devices import DeviceStatus, DeviceType


LATEST_ALERT_LIMIT = 5

GROUPED_DEVICES = (
    select(DeviceRow.device_type, DeviceRow.status, func.count(DeviceRow.device_id).label("device_count"))
    .where(and_(
        DeviceRow.device_type.in_([device_type.value for device_type in DeviceType]),
        or_(DeviceRow.status == DeviceStatus.ONLINE, DeviceRow.status == DeviceStatus.OFFLINE),
    ))
    .group_by(DeviceRow.device_type, DeviceRow.status)
)

TOTAL_ALERTS = select(func.count(AlertRow.id))

ALERT_COUNT = func.count(AlertRow.id).label("alert_count")
ALERT_COUNT_COLUMNS = select(
    DeviceRow.device_id, DeviceRow.name.label("device_name"), ALERT_COUNT,
).select_from(DeviceRow)
ALERT_DEVICE_MATCH = DeviceRow.device_id == AlertRow.device_id

ALERTS_BY_DEVICE = (
    ALERT_COUNT_COLUMNS.outerjoin(AlertRow, ALERT_DEVICE_MATCH)
    .group_by(DeviceRow.device_id, DeviceRow.name)
    .order_by(ALERT_COUNT.desc(), DeviceRow.device_id)
)

REPEATED_ALERT_DEVICES = (
    ALERT_COUNT_COLUMNS.join(AlertRow, ALERT_DEVICE_MATCH)
    .group_by(DeviceRow.device_id, DeviceRow.name)
    .having(ALERT_COUNT > 1)
    .order_by(ALERT_COUNT.desc(), DeviceRow.device_id)
)

LATEST_ALERT_IDS = (
    select(AlertRow.id)
    .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
    .limit(LATEST_ALERT_LIMIT)
    .subquery("latest_alert_ids")
)

LATEST_ALERTS = (
    select(
        AlertRow.id.label("alert_id"), AlertRow.device_id, DeviceRow.name.label("device_name"),
        AlertRow.message, AlertRow.timestamp,
    )
    .select_from(AlertRow)
    .join(LATEST_ALERT_IDS, AlertRow.id == LATEST_ALERT_IDS.c.id)
    .outerjoin(DeviceRow, ALERT_DEVICE_MATCH)
    .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
)


def get_device_analytics(session: Session) -> DeviceAnalytics:
    connection = session.connection()
    # A plain SELECT may not start a transaction with SQLite's legacy driver mode.
    # Keep all aggregate reads on the same SQLite snapshot.
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN")

    status_counts = {
        (row.device_type, row.status): row.device_count for row in session.execute(GROUPED_DEVICES)
    }
    devices_by_type = [
        DeviceTypeCounts(
            device_type=device_type,
            online_count=status_counts.get((device_type, DeviceStatus.ONLINE), 0),
            offline_count=status_counts.get((device_type, DeviceStatus.OFFLINE), 0),
        )
        for device_type in DeviceType
    ]
    online_count = sum(group.online_count for group in devices_by_type)
    offline_count = sum(group.offline_count for group in devices_by_type)

    return DeviceAnalytics(
        total_devices=online_count + offline_count,
        online_count=online_count,
        offline_count=offline_count,
        devices_by_type=devices_by_type,
        total_alerts=session.scalar(TOTAL_ALERTS) or 0,
        alerts_by_device=[DeviceAlertCount(**row) for row in session.execute(ALERTS_BY_DEVICE).mappings()],
        repeated_alert_devices=[
            DeviceAlertCount(**row) for row in session.execute(REPEATED_ALERT_DEVICES).mappings()
        ],
        latest_alerts=[
            LatestAlert(**{**row, "timestamp": row["timestamp"].replace(tzinfo=timezone.utc)})
            for row in session.execute(LATEST_ALERTS).mappings()
        ],
    )
