# NetPulse Hands-on 7 results

The verified dashboard showed **17 devices, 13 online, and 4 offline**, with **4 demo alerts** and **1 device with repeated alerts**. Branch-Router-02 (`RTR-502`) had two alerts. The run used a disposable database containing one existing UUID-style record, the 15 demo devices, and one device registered through React. [Dashboard](dashboard.png) · [Analytics panels](dashboard-analytics.png)

## SQL and API verification

| Query | Observed result |
| --- | --- |
| `AND` / `OR`, `COUNT`, `GROUP BY` | Router 5 online and 2 offline, Switch 4 online and 1 offline, Server 4 online and 1 offline. |
| `LEFT OUTER JOIN` | All 17 registered devices were included in the per-device counts. Fourteen had zero alerts. |
| `INNER JOIN`, `GROUP BY`, `HAVING` | Branch-Router-02 qualified with 2 alerts. |
| Latest-alert subquery and `ORDER BY` | Returned event IDs `2, 4, 3, 1` from newest to oldest by UTC timestamp. |

Swagger returned HTTP `200` from `/analytics/devices` with an `X-Request-ID`. SQLite reported `integrity_check: ok`. The plan recorded the device primary-key index, a temporary covering index for the left join, and temporary grouping or sorting. [Swagger screenshot](swagger-analytics.png) · [Full JSON response](analytics-response.json) · [Query plans](query-plan.txt)

Chrome verified empty alerts, recovery after an interrupted request, analytics refresh after registration, continued inventory filtering, and mobile layout. Analytics returned the same data after Uvicorn restarted. [Empty state](empty-alerts.png) · [Browser verification](browser-verification.txt) · [API verification](api-verification.txt)

## Backup, seeding, and cleanup

- The first run backed up a database with 16 devices and zero alerts, then inserted demo IDs `1–4`. The repeat run inserted zero, skipped four, and preserved the same SQLite bytes. [Seed and cleanup screenshot](alert-seed-runs.png) · [First seed](alert-seed-first.txt) · [Repeat seed](alert-seed-second.txt)
- The cleanup backup contained 17 devices and 5 alerts. Cleanup removed the four exact demo markers and retained every device, plus the ordinary alert created for the cleanup test. Each recorded backup was opened and passed SQLite integrity checking. The backup paths in the transcript belong to the disposable verification run. [Cleanup output](alert-cleanup.txt) · [Local commands](../../README.md#seed-and-clean-up-demo-alerts)

## Test, build, and source checkpoint

- **54 backend tests passed.** The production build passed TypeScript checking and Vite bundling. [Pytest screenshot](pytest-results.png) · [Pytest text](pytest-output.txt) · [Build screenshot](npm-build.png) · [Build text](npm-build-output.txt)
- Source commit `e71c2d3` is tagged `netpulse-hands-on-07`. The original submission ZIP contained the 41 source files tracked in that checkpoint. The tag provides those files for reproduction. [Git and archive verification](git-checkpoint.txt) · [Recreate the source snapshot](../../README.md#hands-on-7-source-checkpoint)
