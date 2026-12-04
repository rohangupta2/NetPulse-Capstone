"""FastAPI dependencies for authenticated requests and admin actions."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import UserRow
from app.schemas import UserResponse
from app.security import read_token_subject


_bearer = HTTPBearer(auto_error=False)


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _subject(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> str:
    if credentials is None or len(credentials.credentials) > 4096:
        raise unauthorized()
    subject = read_token_subject(credentials.credentials)
    if not subject:
        raise unauthorized()
    return subject


def get_current_user(
    subject: Annotated[str, Depends(_subject)],
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> UserResponse:
    user = session.get(UserRow, subject)
    if user is None or not user.is_active:
        raise unauthorized()
    return UserResponse.model_validate(user)


CurrentUser = Annotated[UserResponse, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> None:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin permission required")
