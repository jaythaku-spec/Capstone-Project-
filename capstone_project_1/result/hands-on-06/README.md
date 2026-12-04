# NetPulse Hands-on 6 results

The live dashboard displayed **17 total devices, 13 online, and 4 offline** after it registered `RTR-106` (`Chennai-Edge-Router`). The verification database started with one existing UUID-style device and the 15 Hands-on 5 demo records. Both the existing device and the new registration survived a browser refresh and a Uvicorn restart. [Final dashboard](dashboard.png) · [Saved inventory JSON](device-inventory.json)

## Device registration

- Swagger returned `201` and an `X-Request-ID` for the original UUID-style device. Posting the same ID again returned `409`. [Swagger screenshot](swagger-registration.png) · [Response JSON](swagger-registration-response.json)
- The React form used the four required API fields and submitted `RTR-106` through Vite. Required-field and IPv4 checks prevented invalid submissions. The browser also verified `409`, `422`, and network error feedback. [Desktop form](add-device-form.png) · [Mobile form](add-device-mobile.png)
- The successful POST on a 390 px viewport returned `201`, closed the form, and refreshed both inventory and totals. Searching for `Chennai` showed the success message and the registered device. [Registration result](search-chennai.png) · [Browser verification](browser-verification.txt)

## Search and filters

| Check | Result |
| --- | --- |
| Search `Chennai` | One matching device. [Search result](search-chennai.png) |
| Status `Offline` | Four offline devices. [Status filter](filter-offline.png) |
| Device Type `Router` | Seven routers. [Device type filter](filter-router.png) |
| `Chennai` + `Online` + `Router` | One online router matched all three conditions. [Combined filters](combined-filters.png) |
| Clear Filters | All 17 devices returned. [Cleared inventory](clear-filters.png) |

The cards displayed **17 / 13 / 4** throughout filtering. The browser also verified the empty result and recovery after a failed inventory request. The API transcript records successful legacy pagination, invalid query validation, the registration trace, and the restart check. [API transcript](api-verification.txt) · [Seed output](seed-output.txt)

## Test and build output

- **46 backend tests passed**, including the Hands-on 5 suite and registration contract tests. [Pytest screenshot](pytest-results.png) · [Pytest output](pytest-output.txt)
- TypeScript checking and the Vite production build succeeded. [Build screenshot](npm-build.png) · [Build output](npm-build-output.txt)

Use the run instructions to start both applications locally. [Project README](../../README.md)
