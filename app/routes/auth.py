"""Issue access tokens and return the current user's public profile."""

from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser, unauthorized
from app.db.database import session_scope
from app.db.models import UserRow
from app.schemas import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest) -> TokenResponse:
    with session_scope() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == credentials.username))
        account = (user.id, user.hashed_password) if user is not None and user.is_active else None

    valid = verify_password(credentials.password.get_secret_value(), account[1] if account else None)
    if account is None or not valid:
        raise unauthorized()
    return TokenResponse(access_token=create_access_token(account[0]))


@router.get("/me", response_model=UserResponse)
def profile(user: CurrentUser) -> UserResponse:
    return user
