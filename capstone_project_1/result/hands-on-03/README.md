# NetPulse Hands-on 3 results

The live SQLite walkthrough saved two devices and one offline alert. After restarting Uvicorn against the same database file, the API returned both devices, the original alert with its timestamp, and the same summary of one online and one offline device.

## Swagger evidence

- All eight Hands-on 2 operations were present in Swagger. The OpenAPI paths and schemas matched the baseline. [Endpoint overview](swagger-endpoints.png)
- The router and switch each registered with HTTP `201`. [Router registration](router-registration.png) · [Switch registration](switch-registration.png)
- After the router went offline, the device list showed two records and the summary counted one online and one offline. [Devices](device-list.png) · [Summary](device-summary.png)
- Repeating the offline update left a single alert. The simulated probe returned `reachable: true` and preserved the router's stored status and alert. [Offline alert](offline-alert.png) · [Simulated probe](simulated-probe.png)
- Both devices and the original alert were still present after restart. [Devices after restart](devices-after-restart.png) · [Alert after restart](alerts-after-restart.png)

## Command output

- `python -m pytest -q` reported **17 passed**. The rollback test confirmed that both staged writes were reverted, and concurrent offline updates produced one alert. [Pytest screenshot](pytest-results.png) · [Pytest text](pytest-output.txt)
- `python -m examples.sqlite_crud_demo` demonstrated create, read, update, and delete in a temporary SQLite database. [CRUD demo output](sqlite-crud-demo-output.txt)
- `python -m examples.async_probe_demo` returned the same three results in both runs. The sequential run took **0.603 s** and the concurrent run took **0.202 s**. [Async demo output](async-probe-demo-output.txt)
- The live transcript records the `409`, `404`, and `422` responses, the comparison of saved records before and after restart, and the Git ignore checks. The tests and the CRUD demo left the live SQLite file and its API responses unchanged. [Verification transcript](api-verification.txt)

## Git and runtime

The Hands-on 2 baseline was `5d367ebcff05ba6739bc8c9c254df5eea3cf8693` and passed its 12 tests. The Hands-on 3 implementation commit is `b944955b076bb663f883aef1d2091a82566ce652`. [Git commit screenshot](git-commit.png) · [Commit output](git-commit.txt)

The project README explains the SQLite transaction, startup behavior, and how Uvicorn and FastAPI use ASGI. [Project README](../../README.md#python-runtime)
