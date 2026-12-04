"""Print integrity and query-plan information from the existing database."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import engine
from app.repositories.sqlite_analytics import (
    ALERTS_BY_DEVICE, GROUPED_DEVICES, LATEST_ALERTS, REPEATED_ALERT_DEVICES, TOTAL_ALERTS,
)


def main() -> None:
    path = Path(engine.url.database or "netpulse.db").resolve()
    if not path.is_file():
        raise SystemExit("Start NetPulse from the database directory before inspecting SQLite.")

    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as connection:
        print(f"SQLite {sqlite3.sqlite_version} | {path.name}")
        integrity = connection.execute("PRAGMA integrity_check").fetchall()
        print("PRAGMA integrity_check:", ", ".join(row[0] for row in integrity))
        if integrity != [("ok",)]:
            raise SystemExit("SQLite integrity check failed.")
        for table in ("devices", "alerts"):
            indexes = connection.execute(f"PRAGMA index_list('{table}')").fetchall()
            print(f"{table} indexes: {', '.join(row[1] for row in indexes) or 'none'}")

        for title, statement in (
            ("Device type and status groups", GROUPED_DEVICES),
            ("Total alerts", TOTAL_ALERTS),
            ("Alerts per device", ALERTS_BY_DEVICE),
            ("Repeated-alert devices", REPEATED_ALERT_DEVICES),
            ("Latest alert events", LATEST_ALERTS),
        ):
            compiled = statement.compile(dialect=engine.dialect, compile_kwargs={"literal_binds": True})
            sql = "\n".join(line.rstrip() for line in str(compiled).splitlines())
            print(f"\n{title}\n{sql}")
            for _, _, _, step in connection.execute(f"EXPLAIN QUERY PLAN {sql}"):
                print(f"  {step}")


if __name__ == "__main__":
    main()
