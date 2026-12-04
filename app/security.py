"""Password verification and signed access tokens."""

from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app import config


_password_hash = PasswordHash.recommended()
_dummy_hash = _password_hash.hash(token_urlsafe(32))


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, stored_hash: str | None) -> bool:
    try:
        valid = _password_hash.verify(password, stored_hash or _dummy_hash)
    except (UnknownHashError, ValueError):
        _password_hash.verify(password, _dummy_hash)
        return False
    return stored_hash is not None and valid


def create_access_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": user_id, "iat": now, "exp": now + timedelta(minutes=config.ACCESS_TOKEN_MINUTES)},
        config.JWT_SECRET_KEY,
        algorithm=config.JWT_ALGORITHM,
    )


def read_token_subject(token: str) -> str | None:
    try:
        claims = jwt.decode(
            token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
    except (InvalidTokenError, TypeError, ValueError, OverflowError):
        return None
    return claims["sub"]
