# Hands-on 3 evidence

The [implementation commit](https://github.com/rohangupta2/NetPulse-Capstone/commit/d2a7136921e314f10805086e3d16f200b669f37e) adds SQLite persistence to the existing FastAPI application. The [project README](../../README.md#hands-on-3-persistence-and-runtime) explains the runtime and how to reproduce the walkthrough.

1. [Swagger endpoints](01-swagger-endpoints.jpg) shows all eight routes from Hands-on 1 and 2.
2. [Persisted devices](02-persisted-devices.jpg) and [device summary](03-device-summary.jpg) show two saved devices, one online and one offline.
3. [Offline alert](04-one-offline-alert.jpg) shows the single alert left after repeated offline updates.
4. [Uvicorn restart](05-uvicorn-restart.jpg) shows the same records after a second process opened the SQLite file.
5. [Pytest results](06-pytest-results.jpg) shows 16 passing tests.
6. [Git commit](07-git-commit.jpg) records the implementation published to `main`.
