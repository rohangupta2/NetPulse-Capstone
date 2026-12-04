# Hands-on 4 verification

The [request tracing walkthrough](../../README.md#hands-on-4-request-tracing)
explains how to reproduce these checks.

1. [Swagger screenshot](swagger-endpoints.png) shows all eight existing API operations.
2. [HTTP response](request-id-response.txt) returns `X-Request-ID: lab-trace-401`.
3. [JSON events](correlated-events.jsonl) link the status change, alert and completion to that ID.
4. [Alert check](offline-alert.txt) shows one saved alert and no duplicate after a repeated update.
5. [Redaction test evidence](redaction.jsonl) shows a masked synthetic token and an intact device ID.
6. [Pytest output](pytest.txt) shows the full suite passing.
7. [Live verification transcript](http-verification.txt) confirms rollback, restart persistence and test database isolation.
