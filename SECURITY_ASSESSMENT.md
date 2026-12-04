# NetPulse security assessment

Hands-on 9 applies to the FastAPI, SQLite and React application from Hands-on 7.
The baseline run passed 40 backend tests and built the React application.

## Findings and changes

- **Authentication was missing.** FastAPI now verifies Argon2 password hashes
  and signs 30-minute HS256 access tokens. Missing, invalid and expired
  credentials return a generic `401` with a Bearer challenge. Login validation
  errors omit submitted values and profiles expose username, role and active status.
- **Role authorization was missing.** FastAPI checks the active account and its
  current database role on each request. Both roles can read. Admin can register
  devices and change status. Viewer writes return `403`. The simulated probe
  reads device existence and has no persistent side effects.
- **Input validation was already present.** Device IPs, types and status values
  are validated. The update adds length limits for login fields, device IDs,
  names and search, and returns field validation errors without rejected values.
- **SQL queries already bind user data.** Device lookups, analytics and the new
  account lookup use SQLAlchemy expressions. The new users table constrains
  the role and enforces unique usernames in SQLite.
- **React already escaped text.** Names, alerts, usernames and errors remain
  React text values. Session state lives in memory. Requests are restricted to
  relative paths served by the local API proxy, and logout aborts pending calls.
- **Unexpected errors and logging already had safeguards.** The API returns a
  generic `500` and correlates it with a request ID. Logs omit query strings and
  request bodies and redact credential-related fields. Security headers apply to
  API responses, including error responses. Authentication responses use `no-store`.
- **Secrets and CORS required configuration.** A random process-local signing key
  is used when no key is supplied. Optional local keys and demo passwords belong
  in the ignored `.env`. CORS permits the two loopback React origins on port 5173
  and the headers and methods used by the app.

## Local lab limits

The lab uses local HTTP. It has no MFA, refresh tokens, token revocation list,
password reset workflow or production login rate limiting. Client logout clears
the browser session. A previously issued token expires on its own, or stops
working if the account is disabled or removed. A deployment requires HTTPS,
managed signing secrets and protection against repeated login attempts.

[Hands-on 9 verification evidence](docs/hands-on-9/README.md)
