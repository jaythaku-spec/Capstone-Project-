# NetPulse · Hands-on 2

NetPulse is a FastAPI capstone project for registering routers, switches, and servers, recording their status, and reviewing offline alerts. Hands-on 2 adds fleet summaries, centralized domain error handling, and an asynchronous probe simulation.

**In-memory reset.** Restarting Uvicorn clears all devices and alerts. Register the sample devices again after each restart to repeat the walkthrough.

## Start locally

Run these commands from `capstone_project_2` with Python 3.11 or later.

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
| `GET /devices/summary` | `200` | Returns `total_devices`, `online_count`, `offline_count`, and alphabetically sorted, unique `device_types`. |
| `GET /devices/{device_id}` | `200` | Returns one device. An unknown ID returns `404`. |
| `PATCH /devices/{device_id}/status` | `200` | Updates the device status. An unknown ID returns `404`. |
| `GET /devices/{device_id}/probe` | `200` | Returns a simulated probe result for a registered device. An unknown ID returns `404`. |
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

3. Execute `GET /devices/summary`. Expect two devices, both online, with `device_types` equal to `["router", "switch"]`.
4. In `PATCH /devices/{device_id}/status`, use `RTR-101` and submit `{"status":"offline"}`. The summary now reports one online and one offline device.
5. Execute `GET /alerts`, repeat the same PATCH, and execute `GET /alerts` again. Both reads return the same single alert for `RTR-101`.
6. Execute `GET /devices/{device_id}/probe` for `RTR-101`. The response is `{"device_id":"RTR-101","reachable":true,"simulated":true}`. Reading the device and alerts again shows the router is still offline and the alert list still contains the same entry.
7. Repeat the router registration for `409`, look up an unknown device ID for `404`, and submit `{"status":"unknown"}` to the status endpoint for `422`.

A device registered as `offline` starts with no alerts. If it comes online and then goes offline, the service records a new alert.

## Async probe demo

```sh
python -m examples.async_probe_demo
```

The command runs the same three simulated probes sequentially and then with `asyncio.gather`. Each probe waits for 0.2 seconds. Both runs return the same three results, with elapsed times typically near 0.6 and 0.2 seconds, respectively. The demo runs on its own and uses sample device IDs.

## Tests

```sh
python -m pytest -q
```

Service tests each create a fresh in-memory repository. They cover registration, duplicate and missing IDs, alert transitions, repository copies, and summary counts and sorting. The probe test checks the simulated response with `asyncio.run`.

## Architecture

| Layer | Responsibility |
| --- | --- |
| Routes and exception handlers (`app/main.py`) | Define the endpoints and map the service's domain exceptions to `404` and `409`. FastAPI validates requests and returns `422` for invalid inputs. |
| Service (`DeviceService` in `app/devices.py`) | Applies registration, lookup, and status rules and computes the summary from the repository's device list. |
| Contract (`app/repositories/contracts.py`) | Defines the `DeviceRepository` protocol used by the service and offline alert handler. |
| Repository (`InMemoryDeviceRepository` in `app/devices.py`) | Stores devices in a dictionary and alerts in a list. Returns copies to protect the stored records. |
| Event (`create_offline_alert` in `app/devices.py`) | Builds the offline message with a UTC timestamp and calls the repository to record it. |
| Probe (`app/services/probe.py`) | Simulates a slow check with `asyncio.sleep`. The API and the command-line demo share this function. |

`app/main.py` wires one service and one repository into a single FastAPI app. The layers have distinct responsibilities and ship together as one modular monolith. The in-memory operations complete synchronously within each request handler, so a status update and its alert are recorded together before another handler can read the result.

## Submission evidence

The result folder contains the live Swagger screenshots, the HTTP walkthrough and restart verification, the pytest and async demo output, and the Hands-on 2 commit ID. [Submission evidence](result/README.md)
