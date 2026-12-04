"""Create the local NetPulse admin and viewer accounts from .env."""

import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import session_scope
from app.db.models import UserRow, create_schema
from app.security import hash_password


DEMO_ACCOUNTS = {"admin": "DEMO_ADMIN_PASSWORD", "viewer": "DEMO_VIEWER_PASSWORD"}


def seed_users(session: Session) -> tuple[list[str], list[str]]:
    existing = set(session.scalars(select(UserRow.username).where(UserRow.username.in_(DEMO_ACCOUNTS))))
    passwords = {}
    for username, setting in DEMO_ACCOUNTS.items():
        if username in existing:
            continue
        password = os.getenv(setting, "")
        if not 12 <= len(password) <= 256 or not password.strip():
            raise ValueError(f"Set {setting} in your local .env to a password of 12 to 256 characters.")
        passwords[username] = password

    if len(set(passwords.values())) != len(passwords):
        raise ValueError("Use different passwords for the admin and viewer accounts.")

    for username, password in passwords.items():
        session.add(UserRow(username=username, role=username, hashed_password=hash_password(password)))
    return list(passwords), sorted(existing)


def main() -> int:
    try:
        create_schema()
        with session_scope(write=True) as session:
            created, skipped = seed_users(session)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    print(f"Created users: {len(created)} ({', '.join(created) or 'none'})")
    print(f"Skipped existing users: {len(skipped)} ({', '.join(skipped) or 'none'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
