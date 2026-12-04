"""Request and public response schemas for authentication."""

from datetime import UTC, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, SecretStr, field_validator


Role = Literal['admin', 'viewer']


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', hide_input_in_errors=True)
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=256)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    username: str
    role: Role
    is_active: bool
    created_at: AwareDatetime

    @field_validator('created_at', mode='before')
    @classmethod
    def restore_utc(cls, value: object) -> object:
        # SQLite returns naive timestamps. Every UserRow timestamp is stored in UTC.
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal['bearer'] = 'bearer'
    expires_in: int
