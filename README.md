# NetPulse

NetPulse is a FastAPI capstone project for registering routers, switches, and servers, recording their status, and reviewing offline alerts. Devices and alerts are stored in memory and cleared when the server restarts. Status updates come from API requests.

## Start locally

Run these commands from the project folder with Python 3.10 or later.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) to try the endpoints or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) to inspect the contract. Use one server process so all requests share the same device and alert lists.

## API endpoints

| Method and path | Success | Result |
| --- | --- | --- |
| `POST /devices` | `201` | Registers and returns a device. A duplicate ID returns `409`. |
| `GET /devices` | `200` | Lists registered devices. |
| `GET /devices/{device_id}` | `200` | Returns one device. An unknown ID returns `404`. |
| `PATCH /devices/{device_id}/status` | `200` | Updates the device status. An unknown ID returns `404`. |
| `GET /alerts` | `200` | Lists alerts in the order they were recorded. |
| `GET /health` | `200` | Returns `{"status":"ok"}`. |

The API accepts `router`, `switch`, and `server` device types and valid IPv4 addresses. Status is `online` or `offline`, with `online` as the registration default. Invalid request bodies return `422`.

## Swagger walkthrough

1. Start with a fresh server. In `POST /devices`, select **Try it out**, enter this body, and select **Execute**. The response is `201`.

   ```json
   {
     "device_id": "RTR-101",
     "name": "Branch Router",
     "device_type": "router",
     "ip_address": "192.168.10.1",
     "status": "online"
   }
   ```

2. In `PATCH /devices/{device_id}/status`, use `RTR-101` as the path value and execute with `{"status":"offline"}`. The response is `200` and the device now shows `offline`.
3. Execute `GET /alerts`. It returns one alert for `RTR-101` with a UTC timestamp.
4. Repeat the same PATCH and execute `GET /alerts` again. The list still contains the same alert. Posting `RTR-101` again returns `409`.

A device registered as `offline` starts with no alerts. If it comes online and then goes offline, the service records a new alert.

## Tests

```sh
python -m pytest -q
```

Each test creates its own service and repository. The suite covers registration, duplicate and missing IDs, the alert transition rules, and protection against accidentally changing stored records through a returned model.

## Architecture

| Layer | Responsibility |
| --- | --- |
| Routes (`app/main.py`) | Define the HTTP endpoints, use Pydantic request and response models, and translate service errors into HTTP `404` or `409`. |
| Service (`DeviceService` in `app/devices.py`) | Applies registration and lookup rules and detects when a stored status changes from `online` to `offline`. |
| Repository (`InMemoryDeviceRepository` in `app/devices.py`) | Stores devices in a dictionary and alerts in a list. Returns copies to protect the stored records. |
| Event (`create_offline_alert` in `app/devices.py`) | Builds the offline message with a UTC timestamp and calls the repository to record it. |

`app/main.py` wires one service and one repository into a single FastAPI app. The layers have distinct responsibilities and ship together as one modular monolith. The in-memory operations complete synchronously within each request handler, so a status update and its alert are recorded together before another handler can read the result.

A later database-backed repository can implement the `DeviceRepository` interface and be wired into `app/main.py`. The service rules and HTTP contract can stay the same. The database integration would enforce unique device IDs and use a transaction for the status update and alert insert.

FastAPI generates `/openapi.json` from route declarations, status codes, documented responses, and Pydantic schemas. Swagger UI reads that description to show the endpoints, request examples, and response formats. [FastAPI OpenAPI documentation](https://fastapi.tiangolo.com/how-to/extending-openapi/)

## Submission evidence

The evidence PDF contains the Swagger endpoint list, the successful `RTR-101` registration, the single alert after two offline updates, the pytest output, and the API verification transcript. [Submission evidence](NetPulse-evidence.pdf)

### Result screenshots

The Swagger walkthrough was captured on a temporary local port.

- [Swagger overview with all six endpoints](result/swagger-endpoints.png)
- [Register a device with `POST /devices`](result/device-registration.png)
- [List devices with `GET /devices`](result/device-list.png)
- [Look up `RTR-101` with `GET /devices/RTR-101`](result/device-details.png)
- [Set the device offline with `PATCH /devices/RTR-101/status`](result/status-update.png)
- [View one alert after two offline updates with `GET /alerts`](result/offline-alert.png)
- [Check server health with `GET /health`](result/health-check.png)
- [Pytest output showing all nine tests passed](result/pytest-results.png)
