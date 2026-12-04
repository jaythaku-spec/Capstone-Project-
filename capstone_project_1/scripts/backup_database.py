"""Make a consistent backup before using Hands-on 9 with a Hands-on 7 database."""

from pathlib import Path

from app.db import database
from scripts.seed_alerts import backup_database


def main() -> None:
    source = Path(database.engine.url.database or "netpulse.db").resolve()
    if not source.is_file():
        raise SystemExit("Place the Hands-on 7 database in the project directory before backing it up.")
    print(f"SQLite backup: {backup_database(source)}")


if __name__ == "__main__":
    main()
