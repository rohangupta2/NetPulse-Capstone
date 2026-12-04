# Hands-on 6 verification

The [project README](../../README.md#hands-on-6-device-management) explains how to run the dashboard and reproduce the registration and filter checks.

1. [Passing backend tests](01-pytest.png) and [test output](pytest.txt).
2. [Swagger registration](02-swagger-registration-201.png) shows the existing POST endpoint returning HTTP 201 and a request ID. A repeat request returned 409.
3. [Add Device form](03-add-device-form.png) and [successful registration](04-registration-success.png) show the new online device and refreshed inventory.
4. [Name search](05-name-search.png), [offline filter](06-offline-filter.png), [router type filter](07-device-type-filter.png), and [combined filters](08-combined-filters.png) show results returned by the backend. Cards still count the full inventory.
5. [Final dashboard after clearing filters](09-clear-filters-final-dashboard.png) shows all 17 demo records, including 13 online and 4 offline.
6. [Successful production build](10-npm-build.png) and [build output](npm-build.txt).

The [browser verification transcript](browser-verification.txt) also records validation, duplicate and network errors, mobile and keyboard checks, and persistence after browser refresh and Uvicorn restart. The demo used a copy of SQLite data.
