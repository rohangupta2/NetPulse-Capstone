# NetPulse Capstone

NetPulse is a FastAPI device inventory with offline alerts, a summary and a
simulated async probe. Hands-on 3 stores devices and alerts in the local SQLite
file `netpulse.db`, so they survive server restarts.

## Run locally

Use Python 3.11 or newer. From the project folder on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Before the first authenticated run, [back up SQLite and seed the local accounts](#hands-on-9-netpulse-sign-in).
Open [Swagger UI](http://127.0.0.1:8001/docs), run `POST /auth/login` with a local
account, and paste the returned access token into **Authorize** to try protected requests.
Use the admin account for the write examples below.
[`/openapi.json`](http://127.0.0.1:8001/openapi.json) is the machine-readable
description Swagger uses to display the routes, request examples, and response
codes.

## Try the offline alert

1. Run `GET /health` and expect `{"status": "ok"}`.
2. Run `POST /devices` with its example request to register the online device
   `RTR-101`. Expect `201 Created`. Sending the same request again returns
   `409 Conflict`.
3. Use `GET /devices` to list devices and `GET /devices/{device_id}` to look up
   `RTR-101`. A missing ID returns `404 Not Found`.
4. Send `{"status": "offline"}` to `PATCH /devices/{device_id}/status` for
   `RTR-101`, then call `GET /alerts`. Expect one alert in a fresh database.
   Repeat the same status update and check that the alert count stays at one.
5. Restart Uvicorn from the same working directory. Both `GET /devices` and
   `GET /alerts` still return the saved records.

[Hands-on 1 screenshots and verification](docs/hands-on-1/README.md)

## Hands-on 2 walkthrough

1. Start with an empty lab database. Register the example router, then register a
   switch with `device_id` set to `SW-102`, `name` set to `Floor Switch`,
   `device_type` set to `switch`, and `ip_address` set to `192.168.10.2`.
2. Run `GET /devices/summary`. Expect two online devices and the sorted device
   types `["router", "switch"]`.
3. Set `RTR-101` to `offline`. The summary now shows one online and one
   offline device. Repeating the status update leaves exactly one alert.
4. Run `GET /devices/RTR-101/probe`. It returns
   `{"device_id":"RTR-101","reachable":true,"simulated":true}`.
   The probe waits for 0.2 seconds without contacting a device or changing its
   status or alerts. A missing device ID returns `404`. An invalid status
   update returns `422`.

Compare waiting for three simulated probes in sequence and concurrently:

```bash
python -m examples.async_probe_demo
```

The demo prints the same three results for both runs. Concurrent waiting is
typically faster because the three waits overlap.

The original Hands-on 1 and 2 checkpoints stored devices and alerts in memory.
Restarting either checkpoint clears those records. Hands-on 3 adds SQLite persistence.

[Hands-on 2 screenshots and verification](docs/hands-on-2/README.md)

## Hands-on 3 persistence and runtime

Uvicorn is the **ASGI server**. It accepts HTTP connections and passes requests
to FastAPI, the **ASGI application**. ASGI supports async endpoints such as
the simulated probe, while the older WSGI interface is synchronous. The device
routes and the probe's database lookup run in worker threads because they use
synchronous SQLAlchemy. The probe's simulated wait runs asynchronously.

The first startup creates the SQLite tables. Each database request uses one
session. Changes commit before the response is sent or roll back together on
failure. An online to offline update and its alert are saved in the same
transaction. The database file and its sidecar files are ignored by Git.

To use a separate lab database, start from the NetPulse project root and run:

```bash
project_dir="$(pwd)"
lab_dir="$(mktemp -d)"
cd "$lab_dir"
PYTHONPATH="$project_dir" "$project_dir/.venv/bin/python" -m scripts.seed_users
"$project_dir/.venv/bin/python" -m uvicorn app.main:app --app-dir "$project_dir" --port 8001
```

Register the example router and switch, then take the router offline twice.
Restart Uvicorn from the same lab directory. Before and after restarting,
expect two devices, one offline device in the summary and one alert. The
simulated probe leaves those results unchanged.

Run the standalone CRUD demo to see a Delete operation as well as Create,
Read and Update. It uses a temporary file and removes only its sample device.

```bash
python -m examples.sqlite_crud_demo
```

[Hands-on 3 screenshots and verification](docs/hands-on-3/)

## Hands-on 4 request tracing

Run the same Uvicorn command above. Register a fresh online device through
Swagger before running this example. Replace `RTR-401` if that ID already exists
in your database. Set `NETPULSE_ACCESS_TOKEN` to your local admin access token
with a hidden shell prompt before sending the request.

```bash
read -rs NETPULSE_ACCESS_TOKEN
printf 'Authorization: Bearer %s\n' "$NETPULSE_ACCESS_TOKEN" |
  curl -i -X PATCH http://127.0.0.1:8001/devices/RTR-401/status \
    -H @- \
    -H 'Content-Type: application/json' \
    -H 'X-Request-ID: lab-trace-401' \
    -d '{"status":"offline"}'
unset NETPULSE_ACCESS_TOKEN
```

The response echoes `X-Request-ID`. NetPulse accepts 1 to 64 ASCII letters,
digits, underscores or hyphens and generates an ID if the header is missing or
invalid. Use a different request ID for each new request so you can follow one
operation across its logs. The `device_id` identifies the saved device across
many requests.

Search the console for `lab-trace-401` to find `device_status_changed`,
`offline_alert_created` and `request_completed`. A completion record looks
like this:

```json
{"event":"request_completed","level":"info","timestamp":"2026-12-04T00:00:00Z","request_id":"lab-trace-401","method":"PATCH","path":"/devices/{device_id}/status","status_code":200,"duration_ms":2.31}
```

- **INFO** records business changes after the database commit and one completion
  per request. Repeating the offline update completes without creating an alert.
- **WARNING** records handled missing or duplicate device errors. **ERROR**
  records unexpected failures with the exception type and stack locations.
- Application logs use route templates when available and omit query strings,
  request bodies, credentials and raw exception text. The case-insensitive
  redactor masks top-level `password`, `token`, `api_key`, `authorization` and
  `secret` fields. Treat it as a last resort. Keep personal data, whole bodies
  and nested credentials out of event fields.

Uvicorn startup and access lines are plain text. You can use `--no-access-log`
to rely on the JSON completion records. Synchronous SQLAlchemy still runs in
worker threads, and the probe still waits asynchronously.

[Hands-on 4 screenshot and verification](docs/hands-on-4/)

## Hands-on 5 device dashboard

From the project root with the Python environment activated, complete the
[Hands-on 9 account setup](#hands-on-9-netpulse-sign-in) before seeding the device
inventory and starting the backend:

```bash
python scripts/seed_devices.py
python scripts/seed_devices.py
python -m uvicorn app.main:app --reload --port 8001
```

The seed script uses the 15 lab records and skips any IP already in the
database. An empty database gets 15 inserts on the first run and zero on the
second. It preserves existing records and their IDs. Offline devices seeded
directly do not produce alerts.

In a second terminal, from the project root:

```bash
cd frontend
npm ci
npm run build
npm run dev
```

Open the [React dashboard](http://127.0.0.1:5173/). Use Node 20.19 or newer
in the Node 20 release line, or Node 22.12 or newer. Vite proxies the
dashboard's authenticated requests to FastAPI on port 8001. The dashboard
derives its counts and table from the same response, so existing devices
are visible alongside the seeded records.

In Swagger, try `GET /devices` with `status`, `device_type`, a
case-insensitive `search` for the device name, `limit` or `offset`.
Results are sorted by device ID and returned as a JSON list. Without pagination
all matches are returned. An offset without a limit returns at most 10 matches.
`limit` accepts 1 through 100, and `offset` must be nonnegative.

[Hands-on 5 screenshots and verification](docs/hands-on-5/)

## Hands-on 6 device management

Use the same backend and frontend commands from Hands-on 5. In the dashboard,
select **Add Device** and enter a unique device ID, name, type and valid IPv4
address. The existing `POST /devices` endpoint saves the new device as online
when no status is supplied. Blank IDs and names return `422`. An ID already in
use returns `409`.

Use **Search**, **Status** and **Device Type** above the inventory table.
Search matches device names, and the controls work together through the
backend query parameters. **Clear Filters** restores the full table, and the
three summary cards always count all devices.

[Hands-on 6 screenshots and verification](docs/hands-on-6/)

## Hands-on 7 SQLite analytics

Start NetPulse as in Hands-on 5. Open [Swagger](http://127.0.0.1:8001/docs)
and run `GET /analytics/devices`, then open the React dashboard to see device
distribution, alert totals, devices with repeated alerts, and up to five recent
alerts. Add Device refreshes the analytics. Inventory filters only affect the
inventory table.

The queries use `devices.device_id` and `alerts.device_id` to join the
existing tables. `GROUP BY` counts devices by type and status. A left join
keeps devices with zero alerts. An inner join and `HAVING COUNT(alerts.id) > 1`
find devices with repeated alerts. The recent-alert subquery selects the five
newest rows by timestamp, then by ID if timestamps tie, before joining device
names. Total alerts includes any historical row whose device no longer exists.

To create or remove the four marked demo alerts, run the commands from the
project root:

```bash
python -m scripts.seed_demo_alerts
python -m scripts.seed_demo_alerts
python -m scripts.explain_analytics
```

The script verifies a SQLite backup in `.netpulse-backups/` before each seed
or cleanup run. The second seed run should insert zero alerts and report the
previous demo IDs. To remove the demo alerts, run
`python -m scripts.seed_demo_alerts --cleanup`. Cleanup matches the four exact
reserved demo messages; it preserves devices and other alert records. Backups
and the working database are local and ignored by Git.

The query-plan script runs `PRAGMA integrity_check` and `EXPLAIN QUERY PLAN` on
the actual SQLAlchemy queries. The lab run showed device primary-key lookups in
the joins, and scans and temporary sorting for the grouped counts and newest
alerts. The small dataset did not justify adding a permanent index.

[Hands-on 7 screenshots and verification](docs/hands-on-7/)

## Hands-on 8 Django device inventory

Open [`django-example/`](django-example/) for the standalone Django dashboard,
searchable inventory and Admin device management. Follow the [Django setup
instructions](django-example/README.md) from that folder to install its
dependencies, apply migrations and seed demo devices. Django serves the
dashboard on port `8085` and uses `django-example/db.sqlite3`.

[Hands-on 8 screenshots and verification](django-example/docs/hands-on-8/README.md)

## Hands-on 9 NetPulse sign-in

Run this from the FastAPI and React project root. With the backend stopped,
back up any existing `netpulse.db` before the first run. The optional backup
command below uses SQLite’s backup API and verifies the copy with `integrity_check`.

```bash
python -c "from pathlib import Path; from scripts.seed_demo_alerts import backup_database; print(backup_database(Path('netpulse.db'), Path('.netpulse-backups')))"
```

Copy `.env.example` to `.env` if `.env` is absent. In your local editor, set
`DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` to distinct passwords of at least
12 characters. `JWT_SECRET_KEY` may be empty for a fresh random key on each
server start, or you can set a strong random key of at least 32 bytes locally.
Install the root requirements before running these commands.

```bash
python -m scripts.seed_users
python -m scripts.seed_users
python -m uvicorn app.main:app --reload --port 8001
```

The first seed creates any missing `admin` and `viewer` accounts. The second
skips the existing accounts without changing their passwords or roles. Startup
adds the `users` table through SQLAlchemy and preserves the device and alert rows.

In another terminal, start the frontend from the project root:

```bash
cd frontend
npm ci
npm run dev
```

Open [NetPulse](http://127.0.0.1:5173/) and sign in with the local account.
Admin can add devices and change status. Viewer can read inventory, alerts and
analytics. FastAPI returns `401` for absent or invalid credentials and `403`
for Viewer writes. Health, login and local Swagger remain public. The probe
simulates a check without contacting a device or changing records.

Argon2 stores a one-way password hash. The server signs each 30-minute JWT
with HS256 and checks the account’s active status and current role on each
protected request. React holds the session in memory. Reloading or logging out
requires sign-in again.

[Security assessment](SECURITY_ASSESSMENT.md) · [Hands-on 9 screenshots and verification](docs/hands-on-9/README.md)

## How the layers fit together

- **Routes** receive HTTP requests. Central exception handlers map domain
  errors to `409 Conflict` or `404 Not Found`.
- **Models** validate request fields and define the response shapes.
- **Service** enforces unique device IDs and detects when a device goes offline.
- **Events** create and save a timestamped alert for each online to offline
  transition.
- **Repository** follows the `DeviceRepository` protocol. The running app uses
  SQLite, and the in-memory implementation supports service tests.

## Run the tests

```bash
python -m pytest -q
```

Database tests use isolated temporary files.
