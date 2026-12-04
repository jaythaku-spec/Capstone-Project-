# NetPulse Hands-on 2 results

The live Swagger walkthrough registered two devices, took `RTR-101` offline, and confirmed a summary of two devices with one online and one offline. The alert list held exactly one entry after the repeated offline update and the simulated probe. The probe returned `reachable: true` and `simulated: true` while `RTR-101` remained offline.

## Swagger screenshots

- All eight operations, including `/devices/summary` and `/devices/{device_id}/probe`. [Swagger overview](swagger-endpoints.png)
- Both registrations returned HTTP `201`. [Router registration](router-registration.png) · [Switch registration](switch-registration.png)
- `RTR-101` was offline and `SW-102` was online. [Device list](device-list.png) · [Device summary](device-summary.png)
- After the second offline update, `/alerts` returned the original single alert. [Offline alert](offline-alert.png)
- The probe returned HTTP `200` for `RTR-101`. [Simulated probe](simulated-probe.png)

## Verification and terminal output

- Duplicate IDs returned `409`, unknown IDs returned `404`, and an invalid status returned `422`. Restarting Uvicorn cleared both lists and reset the summary to zero. [Live HTTP transcript](api-verification.txt) · [In-memory reset note](../../README.md#python-runtime)
- `python -m examples.async_probe_demo` returned the same three probe results in both runs. Sequential execution took **0.604 s** and concurrent execution took **0.202 s**. [Async demo output](async-probe-demo-output.txt)
- `python -m pytest -q` reported **12 passed**. [Pytest output](pytest-output.txt)

## Git revisions

| Revision | Commit ID |
| --- | --- |
| Hands-on 1 baseline | `0c7b5eac9d4d9d5b04cacdadc775ce44b48552de` |
| Hands-on 2 implementation | `bbcc7208da1c6c2c936d165877256268d9e11787` |

The Hands-on 1 baseline passed all nine tests and returned `200` with `{"status":"ok"}` from `/health`. Its six operations were registration, device listing, device lookup, status update, alert listing, and health. Its repository methods were `add_device`, `list_devices`, `get_device`, `update_status`, `save_alert`, and `list_alerts`. An alert was recorded when a device transitioned from `online` to `offline`.
