# Hands-on 2 evidence

The evidence uses the original in-memory application at
[implementation commit `0fb006f`](https://github.com/rohangupta2/NetPulse-Capstone/commit/0fb006f0e048e95d32d97398cc2834e5d20e058f).

## Screenshots and results

1. [Swagger endpoints](swagger-docs.png) show the summary and simulated probe routes alongside the original operations.
2. [Two registered devices](02-swagger-devices.png) shows the router and switch in inventory.
3. [Single offline alert](03-single-offline-alert.png) verifies the alert after two offline updates.
4. [Simulated probe](04-swagger-probe.png) returns `reachable: true` and `simulated: true`.
   The [HTTP transcript](http-workflow.txt) confirms the probe leaves the status and alert unchanged, and records the summary counts and validation responses.
5. [Async demo screenshot](05-async-probe-demo.png) and [command output](async-probe-demo.txt) show the same results for three sequential and concurrent probes.
6. [Pytest screenshot](06-pytest.png) and [test output](pytest.txt) show ten passing tests.

Restarting Uvicorn at this checkpoint clears devices and alerts because the
repository stores them in process memory. The HTTP transcript shows the empty lists after restart.
