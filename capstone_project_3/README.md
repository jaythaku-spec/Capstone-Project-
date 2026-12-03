# NetPulse Hands-on 3

NetPulse is a FastAPI capstone project for registering routers, switches, and servers, recording their status, and reviewing offline alerts. Hands-on 3 stores devices and alerts in SQLite using SQLAlchemy and keeps the fleet summary and asynchronous probe from Hands-on 2.

**Persistent data.** The application creates `netpulse.db` and its two tables on startup in the current working directory. Restart Uvicorn from the same project directory to reopen that file and keep the saved data. Git ignores the database and its SQLite sidecar files.

## Start locally

Run these commands from `capstone_project_3` with Python 3.11 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Try the endpoints in Swagger UI or inspect the contract as OpenAPI JSON. [Swagger UI](http://127.0.0.1:8000/docs) · [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)

## API endpoints

| Method and path | Success | Result |
| --- | --- | --- |
| `POST /devices` | `201` | Registers and returns a device. A duplicate ID returns `409`. |
| `GET /devices` | `200` | Lists registered devices. |
| `GET /devices/summary` | `200` | Returns `total_devices`, `online_count`, `offline_count`, and alphabetically sorted, unique `device_types`. |
| `GET /devices/{device_id}` | `200` | Returns one device. An unknown ID returns `404`. |
| `PATCH /devices/{device_id}/status` | `200` | Updates the device status. An unknown ID returns `404`. |
| `GET /devices/{device_id}/probe` | `200` | Returns a simulated probe result for a registered device. An unknown ID returns `404`. |
| `GET /alerts` | `200` | Lists alerts in the order they were recorded. |
| `GET /health` | `200` | Returns `{"status":"ok"}`. |

The API accepts `router`, `switch`, and `server` device types and valid IPv4 addresses. Status is `online` or `offline`, with `online` as the registration default. Invalid request bodies return `422`.

## Swagger walkthrough

1. Use a database with no registered devices to reproduce the counts below. In `POST /devices`, select **Try it out**, enter this body, and select **Execute**. The response is `201`.

   ```json
   {
     "device_id": "RTR-101",
     "name": "Branch Router",
     "device_type": "router",
     "ip_address": "192.168.10.1",
     "status": "online"
   }
   ```

2. Register the switch with a second `POST /devices` request.

   ```json
   {
     "device_id": "SW-102",
     "name": "Floor Switch",
     "device_type": "switch",
     "ip_address": "192.168.10.2",
     "status": "online"
   }
   ```

3. Execute `GET /devices` and `GET /devices/{device_id}` for `RTR-101`. Then execute `GET /devices/summary`. Expect two devices, both online, with `device_types` equal to `["router", "switch"]`.
4. In `PATCH /devices/{device_id}/status`, use `RTR-101` and submit `{"status":"offline"}`. The summary now reports one online and one offline device.
5. Execute `GET /alerts`, repeat the same PATCH, and execute `GET /alerts` again. Both reads return the same single alert for `RTR-101`.
6. Execute `GET /devices/{device_id}/probe` for `RTR-101`. The response is `{"device_id":"RTR-101","reachable":true,"simulated":true}`. Reading the device and alerts again shows the router is still offline and the alert list still contains the same entry.
7. Repeat the router registration for `409`, look up an unknown device ID for `404`, and submit `{"status":"unknown"}` to the status endpoint for `422`.
8. Stop and restart Uvicorn from the same directory. `GET /devices`, `GET /alerts`, and `GET /devices/summary` still return the saved data.

A device registered as `offline` starts with no alerts. If it comes online and then goes offline, the service records a new alert.

## SQLite CRUD demo

```sh
python -m examples.sqlite_crud_demo
```

The script uses a temporary SQLite file to insert, read, update, and delete a sample device. The API handles create, read, and status update. The demo performs delete through `Session.delete()` in its temporary database.

## Async probe demo

```sh
python -m examples.async_probe_demo
```

The command runs the same three simulated probes sequentially and then with `asyncio.gather`. Each probe waits for 0.2 seconds. Both runs return the same three results, with elapsed times typically near 0.6 and 0.2 seconds, respectively. The demo runs on its own and uses sample device IDs.

## Tests

```sh
python -m pytest -q
```

The Hands-on 2 service and probe tests still run. Each SQLite test uses a fresh database file under pytest's temporary directory. SQLite tests cover persistence across sessions, duplicate and missing IDs, summaries, repeat and concurrent status updates, and rollback after both a status change and an alert have been staged.

## Architecture

| Layer | Responsibility |
| --- | --- |
| Routes and exception handlers (`app/main.py`) | Wire a service to each database session and map domain exceptions to `404` and `409`. FastAPI returns `422` for invalid inputs. |
| Service (`DeviceService` in `app/devices.py`) | Applies registration, lookup, and status rules and computes the summary from the repository's device list. |
| Contract (`app/repositories/contracts.py`) | Defines the `DeviceRepository` protocol used by the service and offline alert handler. |
| Repository (`app/repositories/sqlalchemy_device_repository.py`) | Implements the contract with SQLAlchemy, stages writes, and converts rows to the existing response models. |
| Database (`app/db/`) | Defines the tables and provides the SQLite engine and session dependency. |
| Event (`create_offline_alert` in `app/devices.py`) | Builds the offline message with a UTC timestamp and calls the repository to record it. |
| Probe (`app/services/probe.py`) | Simulates a slow check with `asyncio.sleep`. The API and the command-line demo share this function. |

Each database-backed request shares one session. Its function-scoped dependency commits once before a successful HTTP response, rolls back on an exception, and closes the session. An offline status and its alert use the same transaction. Registration and status updates acquire the SQLite write lock before reading the device, so concurrent updates see the latest committed state. [FastAPI dependency scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope) · [SQLite transactions](https://www.sqlite.org/lang_transaction.html)

## Python runtime

Uvicorn is the ASGI server and FastAPI is the ASGI application that handles incoming requests. ASGI supports asynchronous handlers such as the simulated probe, which yields while waiting. FastAPI runs the synchronous SQLAlchemy routes and the probe's synchronous device lookup in worker threads, so database I/O stays off the event loop. The older WSGI interface defines a synchronous request-response callable. [ASGI introduction](https://asgi.readthedocs.io/en/latest/introduction.html) · [FastAPI concurrency](https://fastapi.tiangolo.com/async/#very-technical-details)

## Submission evidence

The result folder includes the live Swagger screenshots, HTTP and restart verification, pytest and demo outputs, and the Hands-on 3 Git commit. [Submission evidence](result/README.md)
