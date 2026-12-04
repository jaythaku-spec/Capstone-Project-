"""Authenticate bearer requests and authorize with the current database role."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.db import database
from app.db.models import UserRow
from app.security import access_token_subject, verify_password


bearer = HTTPBearer(auto_error=False)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Invalid credentials',
        headers={'WWW-Authenticate': 'Bearer'},
    )


def authenticate_user(username: str, password: str) -> UserRow:
    with database.SessionLocal() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == username.strip().lower()))
    password_matches = verify_password(password, user.hashed_password if user is not None else None)
    if user is None or not password_matches or not user.is_active:
        raise unauthorized()
    return user


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UserRow:
    if credentials is None:
        raise unauthorized()
    try:
        user_id = access_token_subject(credentials.credentials)
    except jwt.InvalidTokenError:
        raise unauthorized() from None

    with database.SessionLocal() as session:
        user = session.get(UserRow, user_id)
    if user is None or not user.is_active:
        raise unauthorized()
    return user


CurrentUser = Annotated[UserRow, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> None:
    if user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Administrator access required')
