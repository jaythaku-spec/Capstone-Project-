# NetPulse Hands-on 7

NetPulse tracks devices and offline alerts in SQLite. Hands-on 7 adds a read-only analytics API and two panels to the existing React dashboard. The panels show device health by type, total and repeated alerts, and the latest alert events.

## Run NetPulse

In `capstone_project_7`, start FastAPI with Python 3.11 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

NetPulse opens `netpulse.db` in the current directory. To reuse an existing Hands-on 6 database, run Uvicorn from `capstone_project_6` with `--app-dir ../capstone_project_7`. This uses the existing SQLite tables and records. [Swagger UI](http://127.0.0.1:8000/docs) · [Analytics JSON](http://127.0.0.1:8000/analytics/devices)

From a second terminal, use Node.js 20.19+ on the 20.x line, or 22.12 or later, with npm.

```sh
cd frontend
npm ci
npm run build
npm run dev
```

The Vite proxy forwards `/devices` and `/analytics` to `http://127.0.0.1:8000`. Set `NETPULSE_API_URL` when starting Vite if the backend uses a different port. Add Device refreshes the inventory, summary, and analytics after registration. Inventory search and filters remain available alongside the full-inventory analytics. [Dashboard](http://localhost:5173/)

## SQLite queries

The application stores devices in `devices(device_id, name, device_type, ip_address, status)` and alerts in `alerts(id, device_id, message, timestamp)`. The queries join the logical `device_id` relationship and read one SQLite snapshot per analytics request.

| SQL operation | Analytics result |
| --- | --- |
| `WHERE` with `AND` and `OR`, `COUNT`, `GROUP BY` | Counts registered routers, switches, and servers by online or offline status. |
| `LEFT OUTER JOIN` and `COUNT(alerts.id)` | Keeps every registered device in the count list, with zero for a device without alerts. |
| `INNER JOIN`, `GROUP BY`, and `HAVING COUNT(alerts.id) > 1` | Returns registered devices with at least two alerts, most alerts first. |
| Latest-alert subquery and `ORDER BY` | Selects up to five recent alert events by timestamp, using alert ID to break ties. The join adds each available device name. |

Total alerts counts all saved alert rows. If an older alert refers to a missing device, it still contributes to the total and can appear in the latest events with its device ID. Counts per registered device and repeated-alert rows use the current inventory.

Run `python scripts/inspect_sqlite.py` from the directory with the database to print `PRAGMA integrity_check` and the SQLAlchemy statements’ `EXPLAIN QUERY PLAN` output. In the saved run, SQLite scanned the small grouping inputs, used the device primary-key index for name lookups, and used an automatic covering index for the left join. Temporary B-trees handled grouping and ordering, so the project keeps the existing index configuration for this dataset. [SQLite query plan documentation](https://www.sqlite.org/eqp.html) · [SQLAlchemy grouping and HAVING](https://docs.sqlalchemy.org/en/20/tutorial/data_select.html#aggregate-functions-with-group-by-having)

## Seed and clean up demo alerts

After at least one device exists, run these commands from the directory that contains `netpulse.db`. Use the project’s `scripts` path if the database lives in an earlier capstone folder.

```sh
python scripts/seed_alerts.py
python scripts/seed_alerts.py
```

The first run inserts four tagged `[DEMO:Hands-on 7/…]` alerts and reports their IDs. It assigns two events to the same device and uses separate devices for the other events when available. The second run skips the four existing markers. Each run creates and prints a database backup under `backups/` before writing. [SQLite online backup](https://www.sqlite.org/backup.html)

To remove the demonstration alerts, run `python scripts/seed_alerts.py --cleanup`. Cleanup also creates a backup. It matches the four exact demo messages, which preserves normal alerts and all device rows. The database and backups are ignored by Git.

## Tests and submission

Run `python -m pytest -q` from `capstone_project_7`. Tests use isolated SQLite files for grouped totals, joins, latest events, and seed and cleanup behavior.

The saved walkthrough used a disposable database. It captured Swagger, the dashboard, backup and repeat-seed evidence, SQLite query plans, the pytest and production build outputs, and the Git checkpoint. The `NetPulse_HandsOn07_Source.zip` archive is built from the tagged source. [Verification results](result/README.md)
