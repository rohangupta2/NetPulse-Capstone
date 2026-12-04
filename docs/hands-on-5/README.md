# Hands-on 5 verification

The [project README](../../README.md#hands-on-5-device-dashboard) shows how to run the backend, seed the database and open the React dashboard.

1. [Passing pytest run](01-pytest.png) and [test output](pytest.txt).
2. [Both seed runs](02-seed-runs.png) and [command output](seed-runs.txt). The first run inserted 15 rows. The second inserted zero.
3. [Swagger device list](03-swagger-devices.png) and [offline filter](04-swagger-offline-filter.png), both returning HTTP 200.
4. [Populated React dashboard](05-react-dashboard.png). The demonstration database contained one pre-existing online device with a UUID, so the 15 seed records brought the dashboard to 16 total, 12 online and 4 offline.
5. [Successful production build](06-npm-build.png) and [build output](npm-build.txt).

The [browser verification transcript](browser-verification.txt) also confirms the live Vite proxy, refresh, loading, error, retry and empty states. The demo and tests used isolated SQLite files.
