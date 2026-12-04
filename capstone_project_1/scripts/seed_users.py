"""Create the two local demo accounts without changing existing users."""

import os
from contextlib import contextmanager

from fastapi import Request
from sqlalchemy import select

from app.db import database
from app.db.models import UserRow
from app.security import hash_password


DEMO_ACCOUNTS = (
    ("admin", "admin", "DEMO_ADMIN_PASSWORD"),
    ("viewer", "viewer", "DEMO_VIEWER_PASSWORD"),
)


def seed_users() -> tuple[int, int]:
    database.initialize_database()
    request = Request({"type": "http", "method": "POST"})
    with contextmanager(database.get_session)(request) as session:
        existing = set(session.scalars(select(UserRow.username).where(
            UserRow.username.in_([username for username, _, _ in DEMO_ACCOUNTS])
        )))
        missing = [(username, role, key) for username, role, key in DEMO_ACCOUNTS if username not in existing]
        for username, role, key in missing:
            password = os.environ.get(key, "")
            if not 12 <= len(password) <= 256 or not password.strip():
                raise ValueError(f"Set {key} locally to a password of 12 to 256 characters.")
            session.add(UserRow(username=username, role=role, hashed_password=hash_password(password)))
    return len(missing), len(existing)


def main() -> None:
    try:
        created, skipped = seed_users()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print(f"Created: {created}")
    print(f"Skipped existing: {skipped}")


if __name__ == "__main__":
    main()
