# NetPulse Capstone

NetPulse is a FastAPI device inventory with offline alerts. Hands-on 2 adds a
device summary and a simulated async probe. Devices and alerts live in memory
and are cleared when the server process restarts.

## Run locally

Use Python 3.11 or newer. From the project folder on Linux or macOS:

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

## Hands-on 2 walkthrough

1. Start with a fresh server. Register the example router, then register a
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

[Swagger screenshot showing the summary and probe endpoints](docs/hands-on-2/swagger-docs.png)

## How the layers fit together

- **Routes** receive HTTP requests. Central exception handlers map domain
  errors to `409 Conflict` or `404 Not Found`.
- **Models** validate request fields and define the response shapes.
- **Service** enforces unique device IDs and detects when a device goes offline.
- **Events** create and save a timestamped alert for each online to offline
  transition.
- **Repository** follows the `DeviceRepository` protocol. Its current
  implementation stores devices and alerts in memory for the running process.

## Run the service tests

```bash
python -m pytest -q
```
