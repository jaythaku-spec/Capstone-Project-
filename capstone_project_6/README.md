# NetPulse Hands-on 6

NetPulse manages network devices and offline alerts in SQLite. Hands-on 6 adds device registration and combined inventory filters to the existing React dashboard. The FastAPI routes, database schema, and request tracing come from Hands-on 5.

## Start the backend

Run from `capstone_project_6` with Python 3.11 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

FastAPI opens `netpulse.db` in the current directory. Run `python scripts/seed_devices.py` from that directory to add any missing demo devices. The seed preserves existing records. [Swagger UI](http://127.0.0.1:8000/docs) · [Device API](http://127.0.0.1:8000/devices)

To re-open an existing Hands-on 5 database from its original directory, activate the environment that has the backend dependencies and start the Hands-on 6 app from `capstone_project_5`.

```sh
python -m uvicorn app.main:app --app-dir ../capstone_project_6 --reload --reload-dir ../capstone_project_6
```

## Start the dashboard

Open a second terminal in `capstone_project_6`. Use Node.js 20.19+ on the 20.x line, or 22.12 or later, with npm.

```sh
cd frontend
npm ci
npm run build
npm run dev
```

Vite proxies `/devices` requests to `http://127.0.0.1:8000`. Set `NETPULSE_API_URL` before starting Vite if Uvicorn uses a different port. [Dashboard](http://localhost:5173/)

## Register a device

Select **Add Device**, enter a device ID, name, type, and IPv4 address, then submit. For example, use `RTR-106`, `Chennai-Edge-Router`, `Router`, and `192.168.80.10`. Use a different ID if the example already exists.

`POST /devices` requires `device_id`, `name`, `device_type`, and `ip_address`. Device types are `router`, `switch`, and `server`. The optional `status` field defaults to `online`. The form sends the four required fields, displays field and API errors, and refreshes both the inventory and totals after HTTP `201`. A duplicate ID receives `409` and an invalid payload receives `422`.

## Search and filter

The dashboard sends the selected values to FastAPI in one `GET /devices` request. Search matches a substring of the device name, ID, or IP address without regard to letter case. Combine search with Status and Device Type, or select **Clear Filters** to return to the full inventory.

| Example | Result |
| --- | --- |
| `/devices?search=Chennai` | Devices matching `Chennai`. |
| `/devices?status=offline` | Offline devices. |
| `/devices?device_type=router` | Routers. |
| `/devices?search=Chennai&status=online&device_type=router` | Online routers that match `Chennai`. |
| `/devices?search=NoSuchDevice` | An empty list when no record matches. |

The cards use `/devices/summary` to show full-inventory counts while filters are active. The backend still accepts `limit` and `offset` for API consumers. The dashboard shows the complete list of matching devices.

## Verification

Run `python -m pytest tests/ -q` from `capstone_project_6`. Tests use temporary SQLite files. The saved live run started with one existing UUID-style record and 15 seeded devices. Registering one more online device produced **17 total, 13 online, and 4 offline**. The results include Swagger, registration and filter screenshots, browser and API traces, and the test and build outputs. [Verified results](result/README.md)
