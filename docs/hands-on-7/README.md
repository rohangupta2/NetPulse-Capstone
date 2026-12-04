# Hands-on 7 verification

The [project README](../../README.md#hands-on-7-sqlite-analytics) describes the queries, backup, demo seed and cleanup commands.

1. [Swagger analytics response](01-swagger-analytics.png), [Swagger alert results](07-swagger-latest-alerts.png) and the [complete response JSON](analytics-response.json).
2. [Dashboard](02-analytics-dashboard.png) shows 17 devices, 13 online and 4 offline, with 4 demo alerts. Branch-Router-02 is the single repeated-alert device in this demonstration.
3. [Passing backend tests](03-pytest.png) and [test output](pytest.txt).
4. [Verified backups and seed runs](04-backup-and-seed.png), the [seed transcript](seed-runs.txt) and [isolated cleanup proof](cleanup-verification.txt).
5. [Successful React build](05-npm-build.png) and [build output](npm-build.txt).
6. [SQLite query plans](06-query-plans.png) and [SQL statements with plan output](query-plans.txt).

`GROUP BY` builds the router, switch and server counts. A left join keeps 14 zero-alert devices in the example, and an inner join plus `HAVING` identifies the router with two alerts. The latest-alert subquery orders individual events by timestamp and ID before looking up their device names.

The [browser transcript](browser-verification.txt) covers Add Device refresh, search, retries and mobile layout. Dashboard evidence uses a separate synthetic database. The backup files and original SQLite data are kept locally.
