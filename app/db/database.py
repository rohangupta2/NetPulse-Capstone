"""SQLite engine and transaction lifecycle."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


engine = create_engine(
    "sqlite:///./netpulse.db",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine)


@contextmanager
def session_scope(*, write: bool = False) -> Iterator[Session]:
    session = SessionLocal()
    try:
        if write:
            # Reserve the SQLite writer lock before reading device state.
            # A competing writer then sees the previous request's committed state.
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def get_session(request: Request) -> Iterator[Session]:
    with session_scope(write=request.method in {"POST", "PATCH"}) as session:
        yield session
