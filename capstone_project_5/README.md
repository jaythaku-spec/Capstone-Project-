# NetPulse Hands-on 5

NetPulse tracks devices and offline alerts in SQLite. Hands-on 5 adds searchable and paginated FastAPI device listings, a repeatable demo seed, and a React dashboard that reads the live inventory.

## Start the backend

Run from `capstone_project_5` with Python 3.11 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/seed_devices.py
python -m uvicorn app.main:app --reload
```

Uvicorn opens `netpulse.db` in the current directory and creates the tables on first startup. Stopping and restarting from the same directory retains the records. Git ignores the database, its sidecar files, and `.env` files. [Swagger UI](http://127.0.0.1:8000/docs) · [Device JSON](http://127.0.0.1:8000/devices)

The seed uses the existing registration service and one SQLite transaction. It skips an IP address that is already present and selects a free ID if its preferred ID is taken. A fresh database gets 15 demo devices, 11 online and 4 offline. With one pre-existing online device, the totals are 16, 12, and 4. A second run reports `Inserted: 0` and `Skipped: 15` once every demo IP is present.

To use a database from Hands-on 4, run the seed and Uvicorn from the directory containing that database, using the Hands-on 5 source paths.

```sh
python ../capstone_project_5/scripts/seed_devices.py
python -m uvicorn app.main:app --app-dir ../capstone_project_5 --reload --reload-dir ../capstone_project_5
```

## Start the dashboard

Open a second terminal in `capstone_project_5`. Use Node.js 20.19+ on the 20.x line, or 22.12 or later, with npm.

```sh
cd frontend
npm ci
npm run build
npm run dev
```

The dashboard fetches `/devices` on load and after a browser reload. Vite proxies the request to `http://127.0.0.1:8000`. If the backend uses a different port, set `NETPULSE_API_URL` when starting Vite. The local frontend shows a loading state, an empty state, or a retry action on failure. [Dashboard](http://localhost:5173/) · [Vite proxy documentation](https://vite.dev/config/server-options.html#server-proxy)

## Device list queries

`GET /devices` returns a JSON list. Use the query options in Swagger or add them to the address.

| Query | Example | Behavior |
| --- | --- | --- |
| `status` | `/devices?status=offline` | Matches `online` or `offline`. |
| `device_type` | `/devices?device_type=router` | Matches `router`, `switch`, or `server`. |
| `search` | `/devices?search=Cisco` | Matches a case-insensitive substring of a name, ID, or IP address. |
| `limit` and `offset` | `/devices?limit=5&offset=5` | Sorts matching devices by `device_id` and returns up to five starting at index five. |

Filters combine with one another. Omitting `limit` and `offset` returns all matches in registration order. Supplying only `offset` uses a page size of 10. `limit` accepts integers from 1 to 100 and `offset` accepts integers from 0 upward. Invalid values return HTTP `422`.

The other routes still support registration, lookup, status updates, summaries, alerts, health, and the simulated probe. Requests retain `X-Request-ID` and structured logging. An online-to-offline update saves the status and alert in one transaction. Devices initially registered offline start without an alert.

## Verification

Run `python -m pytest -q` from `capstone_project_5`. Tests use temporary SQLite databases for the seed, list queries, request tracing, and transaction behavior.

The results include both seed runs, the browser and Swagger responses, the dashboard screenshot, and the pytest and npm build outputs. The browser check used a disposable SQLite file with a synthetic UUID-style device created through the Hands-on 4 backend. [Verified results](result/README.md)
