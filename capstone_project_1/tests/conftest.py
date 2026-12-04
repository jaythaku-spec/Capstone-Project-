from secrets import token_urlsafe

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.models import UserRow
from app.main import app
from app.security import create_access_token, hash_password


@pytest.fixture
def anonymous_client(tmp_path, monkeypatch):
    path = tmp_path / "request-tests.db"
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    def override_get_session(request: Request):
        yield from database.get_session(request)

    app.dependency_overrides[database.get_session] = override_get_session
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture(scope="session")
def account_password():
    return token_urlsafe(24)


@pytest.fixture(scope="session")
def account_hash(account_password):
    return hash_password(account_password)


@pytest.fixture
def add_user(account_hash):
    def add(username, role, *, active=True, password_hash=None):
        with database.SessionLocal.begin() as session:
            user = UserRow(
                username=username,
                role=role,
                is_active=active,
                hashed_password=account_hash if password_hash is None else password_hash,
            )
            session.add(user)
            session.flush()
            return user.id

    return add


@pytest.fixture
def client(anonymous_client, add_user):
    user_id = add_user("test-admin", "admin")
    anonymous_client.headers["Authorization"] = f"Bearer {create_access_token(user_id)}"
    return anonymous_client
