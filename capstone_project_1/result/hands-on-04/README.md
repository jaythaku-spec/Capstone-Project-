# NetPulse Hands-on 4 results

The live PATCH for `RTR-401` returned HTTP `200` and echoed `X-Request-ID: lab-trace-401`. The status change, offline alert, and request completion events all carried that ID. The completion event recorded `PATCH /devices/{device_id}/status`, status `200`, and a duration of `5.059 ms`.

## Live request evidence

- Swagger displayed the eight existing API operations. The OpenAPI paths and schemas matched Hands-on 3. [Swagger overview](swagger-endpoints.png)
- The PATCH response included the supplied request ID and returned `RTR-401` with status `offline`. [Response screenshot](request-id-response.png) · [Raw HTTP response](request-id-response.txt)
- The application emitted `device_status_changed`, `offline_alert_created`, and `request_completed` for that PATCH. [Trace screenshot](request-trace.png) · [Filtered JSON lines](request-trace.jsonl) · [All live JSON events](netpulse-events.jsonl)
- The repeated offline PATCH produced only a completion event. The same single alert, with its original timestamp, was present after restart. [Persisted alert screenshot](offline-alert.png)
- The live run used a disposable SQLite file created by Hands-on 3. Hands-on 4 read the existing device and kept it alongside the two new devices. The transcript covers generated and replaced request IDs, the `404`, `409`, and `422` responses, and the probe and summary checks. [Live verification transcript](api-verification.txt)

## Tests and redaction

- `python -m pytest -q` reported **29 passed**. A forced commit failure returned a traced `500`, rolled back both writes, and kept the exception message out of the application log. The verification compared the live SQLite file and records before and after pytest. [Pytest screenshot](pytest-results.png) · [Pytest output](pytest-output.txt)
- The focused redaction test printed the masked top-level fields and preserved `device_id: RTR-TEST`. [Redaction screenshot](redaction.png) · [Captured test output](redaction-output.txt)

## Git and runtime

Hands-on 3 was verified at `bf6143b37be3e921e28fbc777bd668c2a1ab7f25` with 17 passing tests. The Hands-on 4 implementation commit is `289133d18df54d79e6087214ab427b0fdd4b3a7a`. [Git screenshot](git-commit.png) · [Git output](git-commit.txt)

The project README covers the trace walkthrough, fields and log levels, and the ASGI runtime. [Project README](../../README.md#read-the-logs)
