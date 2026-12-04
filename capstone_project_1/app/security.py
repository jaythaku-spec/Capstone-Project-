"""Argon2 password checks and expiring signed access tokens."""

from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from app.config import ACCESS_TOKEN_MINUTES, JWT_ALGORITHM, JWT_SECRET_KEY


password_hasher = PasswordHash.recommended()
DUMMY_HASH = password_hasher.hash(token_urlsafe(32))


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    try:
        verified = password_hasher.verify(password, stored_hash if stored_hash is not None else DUMMY_HASH)
    except (UnknownHashError, HashVerificationError, ValueError):
        password_hasher.verify(password, DUMMY_HASH)
        return False
    return stored_hash is not None and verified


def create_access_token(user_id: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {'sub': user_id, 'iat': now, 'exp': now + timedelta(minutes=ACCESS_TOKEN_MINUTES)},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


def access_token_subject(token: str) -> str:
    claims = jwt.decode(
        token,
        JWT_SECRET_KEY,
        algorithms=[JWT_ALGORITHM],
        options={'require': ['sub', 'iat', 'exp']},
    )
    try:
        return UUID(claims['sub']).hex
    except ValueError as error:
        raise jwt.InvalidTokenError('Invalid subject') from error
