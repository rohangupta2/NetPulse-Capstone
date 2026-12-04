# Hands-on 9 evidence

![NetPulse sign-in screen](01-login.png)

## Browser screenshots

- [Admin dashboard](02-admin-dashboard.png) shows Add Device and status controls.
- [Viewer dashboard](03-viewer-dashboard.png) shows read-only inventory and analytics.
- [Admin status update](08-admin-write.png) shows a newly registered demo switch moved offline.

The browser and live API checks used a disposable database. The extra devices
and alerts shown in the screenshots came from those write checks.

## API, SQLite and build checks

- [Permission responses](04-api-permissions.png) show `401` without valid credentials,
  `403` for Viewer writes, and successful Admin registration and status update.
  [Response transcript](api-permissions.txt)
- [Account seeding](05-user-seed.png) shows two users created on the first run,
  zero on the second, and verified preservation of the existing 15 devices and
  4 alerts. [Seed and SQLite transcript](seed-and-preservation.txt)
- [Backend test run](06-pytest.png) shows 69 passing tests. [pytest output](pytest.txt)
- [Frontend build](07-frontend-build.png) shows the TypeScript and Vite build.
  [Build output](frontend-build.txt)
- [Chrome verification](browser-verification.txt) records sign-in, role controls,
  sign-out, refresh, invalid session handling and mobile layout.
