"""Show the SQLite plans for the actual NetPulse analytics queries."""

from contextlib import closing
from pathlib import Path
import sqlite3

from app.db.database import engine
from app.repositories.sqlalchemy_analytics_repository import (
    DEVICE_ALERT_COUNTS, DEVICE_GROUPS, LATEST_ALERTS, REPEATED_ALERT_DEVICES,
)


def main() -> None:
    path = Path(engine.url.database or "").resolve()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
        integrity = connection.execute("PRAGMA integrity_check").fetchall()
        print(f"SQLite integrity_check: {integrity[0][0]}")
        if integrity != [("ok",)]:
            raise SystemExit(1)

        for title, query in (
            ("Device counts (AND/OR + GROUP BY)", DEVICE_GROUPS),
            ("Alert counts for all devices (LEFT OUTER JOIN)", DEVICE_ALERT_COUNTS),
            ("Repeated alerts (INNER JOIN + HAVING)", REPEATED_ALERT_DEVICES),
            ("Latest alerts (ORDER BY + limited subquery)", LATEST_ALERTS),
        ):
            sql = str(query.compile(dialect=engine.dialect, compile_kwargs={"literal_binds": True}))
            formatted = "\n".join(line.rstrip() for line in sql.splitlines())
            print(f"\n{title}\n{formatted}")
            for _, _, _, detail in connection.execute("EXPLAIN QUERY PLAN " + sql):
                print(f"  {detail}")


if __name__ == "__main__":
    main()
