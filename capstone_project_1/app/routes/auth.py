"""Public login and the authenticated profile endpoint."""

from fastapi import APIRouter

from app.auth import CurrentUser, authenticate_user
from app.config import ACCESS_TOKEN_MINUTES
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token


router = APIRouter(prefix='/auth', tags=['Authentication'])


@router.post('/login', response_model=TokenResponse)
def login(credentials: LoginRequest) -> TokenResponse:
    user = authenticate_user(credentials.username, credentials.password.get_secret_value())
    return TokenResponse(access_token=create_access_token(user.id), expires_in=ACCESS_TOKEN_MINUTES * 60)


@router.get('/me', response_model=UserResponse)
def profile(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)
