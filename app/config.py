"""Configuration shared by the API and local setup commands."""

import os
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import urlsplit

from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or token_urlsafe(48)
if len(JWT_SECRET_KEY.encode()) < 32 or not JWT_SECRET_KEY.strip():
    raise ValueError("JWT_SECRET_KEY must be empty or contain a strong random key of at least 32 bytes.")

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


def _cors_origins() -> list[str]:
    origins = [part.strip() for part in os.getenv("NETPULSE_CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")]
    for origin in origins:
        url = urlsplit(origin)
        if (url.scheme not in {"http", "https"} or not url.hostname or url.username
                or url.geturl() != f"{url.scheme}://{url.netloc}" or "*" in origin):
            raise ValueError("NETPULSE_CORS_ORIGINS must list exact HTTP or HTTPS origins.")
    return origins


CORS_ORIGINS = _cors_origins()
