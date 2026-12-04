# Hands-on 1 evidence

These checks ran against the original in-memory application at
[implementation commit `3431b62`](https://github.com/rohangupta2/NetPulse-Capstone/commit/3431b6242ccfc3a5961f5affc228f10f13d87ef5).

## Screenshots and results

1. [Six Swagger operations](01-swagger-endpoints.png) for device registration, inventory, device lookup, status updates, alerts and health.
2. [Device registration](02-device-registration.png) returns `201` for the new online router.
3. [Single offline alert](03-single-offline-alert.png) remains after two updates to `offline`.
   The [HTTP transcript](http-workflow.txt) records both updates and confirms there is one alert after each.
4. [Pytest screenshot](04-pytest.png) and [test output](pytest.txt) show seven passing tests.

The transcript also verifies that restarting the checkpoint clears devices and alerts.

## Layer responsibilities

- Routes accept HTTP requests and turn service results and domain errors into HTTP responses.
- The service applies rules such as unique device IDs and detects when an online device goes offline.
- The repository stores devices and alerts in memory for the running server process.
- The offline event handler builds a timestamped alert and passes it to the repository.
