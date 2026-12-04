# NetPulse Capstone Project 1

This is the combined NetPulse application for Hands-on 1–7 and 9. FastAPI manages devices and alerts in SQLite, and the React dashboard shows inventory and analytics. Admins can register devices and update their status. Viewers can browse the dashboard and use the simulated probe.

[Interface gallery](INTERFACES.md) · [Milestone evidence and combined verification](result/README.md) · [Security assessment](SECURITY_ASSESSMENT.md) · [Standalone Hands-on 8 Django project](../capstone_project_8/README.md)

## Run locally

Use Python 3.11 or later and Node.js 20.19+ on the 20.x line or 22.12 or later, with npm. Start from `capstone_project_1`.

Create and activate the Python environment on macOS or Linux.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Use these commands in Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the backend requirements.

```sh
python -m pip install -r requirements.txt
```

SQLite opens `netpulse.db` in the backend process's working directory. The existing workspace sample was carried forward with 17 devices and 4 alerts. A fresh checkout creates its own database on startup or during seeding. If you bring over an existing SQLite database, use a consistent copy and run `python -m scripts.backup_database` in this directory before initializing the app.

Copy `.env.example` to `.env` and set `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` to passwords of 12 to 256 characters. Use a random `JWT_SECRET_KEY` of at least 32 bytes to keep tokens valid across local restarts. Leaving it blank generates a key for the backend process. Git ignores `.env`, the database, and SQLite backups.

Seed the demo accounts and start the backend from `capstone_project_1`.

```sh
python -m scripts.seed_users
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

In a second terminal, start Vite from `capstone_project_1/frontend`.

```sh
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Sign in as `admin` or `viewer` using the password you set for the account. Vite forwards `/api/` requests to FastAPI on port 8001. Set `NETPULSE_API_URL` in the Vite process environment to use another backend URL. `NETPULSE_CORS_ORIGINS` configures the backend's browser origins. [Local React dashboard](http://127.0.0.1:5173/) · [Swagger UI](http://127.0.0.1:8001/docs) · [OpenAPI JSON](http://127.0.0.1:8001/openapi.json) · [Health](http://127.0.0.1:8001/health)

## API and roles

| Operation | Access | Successful response |
| --- | --- | --- |
| `GET /health`, `/docs`, and `/openapi.json` | Public | Health, Swagger, or OpenAPI schema |
| `POST /auth/login` | Public with credentials | Bearer access token and expiry |
| `GET /auth/me` | Admin or Viewer | Username, role, account state, and creation time |
| `GET /devices` | Admin or Viewer | Inventory with search, status, type, and pagination options |
| `GET /devices/summary`, `GET /devices/{device_id}` | Admin or Viewer | Fleet counts or one device |
| `GET /devices/{device_id}/probe` | Admin or Viewer | Asynchronous simulated probe result |
| `GET /alerts`, `GET /analytics/devices` | Admin or Viewer | Saved alerts or fleet and alert analytics |
| `POST /devices` | Admin | Registered device, HTTP 201 |
| `PATCH /devices/{device_id}/status` | Admin | Updated device, HTTP 200 |

In Swagger, call `POST /auth/login` with your username and password. Use **Authorize** to enter the returned `access_token`. Switch a test device from online to offline twice and check `GET /alerts`. The first transition adds one UTC alert and the repeated update leaves that count unchanged. A device registered offline begins with no transition alert.

FastAPI generates `/openapi.json` from route declarations, response status codes, and Pydantic request and response models. Swagger UI uses that schema to show the API operations, examples, and errors.

Duplicate IDs return 409, unknown devices return 404, and invalid inputs return 422. NetPulse accepts `router`, `switch`, and `server` types with IPv4 addresses and `online` or `offline` status. Missing or invalid credentials return 401 with a Bearer challenge. Viewer writes return 403.

Argon2id hashes passwords and HS256 signs 30-minute access tokens. FastAPI checks the current role and account state with each protected request. React holds the session in memory, so refreshing the page requires signing in again. The capstone uses local HTTP. Production HTTPS, secret management, rate limiting, MFA, refresh tokens, revocation, and password resets are future work.

## Architecture and persistence

| Layer | Responsibility |
| --- | --- |
| FastAPI routes | Define the HTTP contract, validation, and authorization, then call the service or analytics query. |
| Device service and event | Apply registration and status rules. Record a UTC alert through the repository on an online-to-offline transition. |
| Repository contract | Lets the service use either the in-memory test repository or the SQLAlchemy repository. |
| SQLite and analytics | Persist records and use joins, grouping, and aggregate filters to report device health and recent or repeated alerts. |
| React dashboard | Presents inventory, search, filters, registration, role controls, and analytics through one frontend. |

The backend ships as one modular monolith. The service, repository, and events live in the same FastAPI process. Each device operation uses one request-scoped database session. Authentication uses a separate short-lived account lookup. Registration and status updates reserve the SQLite write transaction before reading the device. A successful operation commits once, and an error rolls back. A status transition and its alert are stored in the same transaction.

### Python runtime

Hands-on 2 used an in-memory repository, so stopping Uvicorn reset its devices and alerts. The combined application uses SQLite and restores records on restart from the same working directory. The in-memory repository still runs in the service tests.

WSGI uses a synchronous request-response interface. ASGI also supports asynchronous request handling. Uvicorn serves the FastAPI application through ASGI, so the simulated probe can yield while it waits. FastAPI runs synchronous SQLite work in worker threads. Run the two included demonstrations from the project root.

```sh
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The probe demo compares sequential and concurrent simulated checks. The CRUD demo uses a temporary SQLite database to create, read, update, and delete a device.

### Read the logs

Provide an `X-Request-ID` of 1–64 ASCII letters, digits, hyphens, or underscores, or use the ID generated by NetPulse. A request ID correlates the response with events for one request. A device ID identifies the same saved device across requests.

- **INFO** covers completed requests, registrations, committed status changes, and offline alerts.
- **WARNING** covers duplicate and missing devices.
- **ERROR** reports unexpected failures with an exception type and sanitized stack frames.

Each JSON event includes `request_id`, `event`, `level`, and a UTC `timestamp`. Request completions include the method, route, status code, and duration. The middleware omits query strings and the logging formatter masks credential fields. Keep credentials and request bodies out of log events. For application events with startup messages, add `--no-access-log` to the Uvicorn command.

## Seed and clean up demo alerts

After the schema exists, these optional commands add 15 demo devices and four tagged alerts on a fresh database. Repeat runs skip existing demo records. The alert seed and cleanup tools create a SQLite backup before writing.

```sh
python -m scripts.seed_devices
python -m scripts.seed_alerts
python -m scripts.inspect_sqlite
```

The inspect command reports SQLite integrity and query plans for the analytics statements. The queries count devices by type and status, keep devices with zero matching alerts through a left join, find repeated alerts using `HAVING`, and sort the latest alert events by timestamp and alert ID. To clean up the four tagged demo alerts, run `python -m scripts.seed_alerts --cleanup`.

## Verify and review the submission

```sh
python -m pytest -q
cd frontend
npm run build
```

Tests cover the service, simulated probe, SQLite transactions and analytics, request tracing, inventory, device registration, sign-in, role permissions, and repeatable seeding. [Results, screenshots, and assessment evidence](result/README.md)

### Hands-on 7 source checkpoint

The historical Hands-on 7 source is available from Git tag `netpulse-hands-on-07`. Run this command from the repository root to recreate its source snapshot outside the consolidated source tree.

```sh
git archive --format=zip --output=../NetPulse_HandsOn07_Source.zip netpulse-hands-on-07 capstone_project_7
```
