"""SQLite engine and request-scoped transaction management."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


engine = create_engine("sqlite:///./netpulse.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def initialize_database() -> None:
    from app.db import models  # Register the ORM tables before creating the schema.

    Base.metadata.create_all(bind=engine)


def get_session(request: Request) -> Iterator[Session]:
    session = SessionLocal()
    try:
        if request.method in {"POST", "PATCH"}:
            # Acquire the write lock before the service checks the current device state.
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


DatabaseSession = Annotated[Session, Depends(get_session, scope="function")]
