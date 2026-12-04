# NetPulse Hands-on 5 results

The live React dashboard displayed **16 total devices, 12 online, and 4 offline**. It fetched the 15 demo devices and one existing UUID-style device through the Vite proxy. The walkthrough used a disposable SQLite database initialized by the Hands-on 4 backend. [Dashboard screenshot](dashboard.png) · [Device JSON](device-inventory.json)

## Seed and backend

- The first seed inserted **15** devices and skipped **0**. The second inserted **0** and skipped **15**. The original device was preserved, and the 15 new records matched the assignment dataset. [Seed screenshot](seed-runs.png) · [First output](seed-first-run.txt) · [Second output](seed-second-run.txt)
- Swagger returned **16** records from `/devices` and **4** from `/devices?status=offline`. [Device list](swagger-device-list.png) · [Offline filter](swagger-offline-filter.png)
- The API returned matching device types and search results, sorted the page by ID, applied the default page size for an offset-only query, and returned `422` for all three invalid pagination values. All 16 records were still present after Uvicorn restarted. [API transcript](api-verification.txt)

## Browser and build

- Chrome observed HTTP `200` for the proxied `/devices` request and another `200` on refresh. Every cell in the inventory table matched the API response. Loading, empty, and error states were verified separately with the live backend and with the backend stopped. [Browser verification](browser-verification.txt)
- TypeScript checking and the Vite production build succeeded. [Build screenshot](npm-build.png) · [Build output](npm-build-output.txt)
- **38 tests passed**, including the 29 Hands-on 4 tests. Pytest left the SQLite file and live inventory intact. [Pytest screenshot](pytest-results.png) · [Pytest output](pytest-output.txt)

Run the backend and dashboard locally using the two-terminal setup. [Project README](../../README.md)
