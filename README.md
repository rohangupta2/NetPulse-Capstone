# NetPulse Capstone

Hands-on 1 implements a FastAPI device inventory and offline alerts. Devices and
alerts live in memory and are cleared when the server process restarts.

## Run locally

Use Python 3.12. From the project folder on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the requests.
[`/openapi.json`](http://127.0.0.1:8000/openapi.json) is the machine-readable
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
   `RTR-101`, then call `GET /alerts`. Expect one alert on a fresh server.
   Repeat the same status update and check that the alert count stays at one.
5. Restart Uvicorn. Both `GET /devices` and `GET /alerts` return empty lists.

## How the layers fit together

- **Routes** receive HTTP requests and turn service errors into HTTP responses.
- **Models** validate request fields and define the response shapes.
- **Service** enforces unique device IDs and detects when a device goes offline.
- **Events** create and save a timestamped alert for each online to offline
  transition.
- **Repository** stores devices and alerts in memory for the running process.

## Run the service tests

```bash
python -m pytest -q
```
