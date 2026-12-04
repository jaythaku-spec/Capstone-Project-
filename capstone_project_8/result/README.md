# NetPulse Hands-on 8 results

The walkthrough ran the Django development server against a fresh SQLite database in a disposable project copy. Chrome exercised the public pages and Django Admin. Django's automated tests ran in a separate test database.

## Dashboard and inventory

| Check | Observed result | Evidence |
| --- | --- | --- |
| Empty database | 0 total, 0 online, 0 offline, 0 locations | [Empty dashboard](dashboard-empty.png) |
| Seeded database | 15 total, 11 online, 4 offline, 5 locations | [Seeded dashboard](dashboard.png) |
| Search for `Chennai` | 3 matches | [Search results](search-chennai.png) |
| Status set to Offline | 4 matches | [Offline filter](filter-offline.png) |
| Device type set to Router | 5 matches | [Router filter](filter-router.png) |
| Search for `Hyderabad` with Router and Offline selected | 1 match | [Combined filters](combined-filters.png) |
| Search with no matches, then clear filters | Empty-state message, then all 15 rows | [Browser log](browser-verification.txt) |
| Inventory at 390 px wide | Navigation and filters fit with horizontal scrolling inside the table | [Mobile inventory](inventory-mobile.png) |

## Django Admin

An anonymous click on **Add device** redirected to Admin login. After signing in with the disposable verification account, the same link opened the add form. The walkthrough created a device, changed its name and status, located it with IP search and the Offline filter, and deleted it. The dashboard returned to its original totals. [Browser log](browser-verification.txt)

[Admin home](admin-devices.png) · [Add Device form](admin-add-device.png) · [Creation confirmation](admin-add-success.png) · [Updated device in filtered results](admin-search-filter.png) · [Deletion confirmation](admin-delete-success.png)

## SQLite, ORM, and tests

| Check | Observed result | Evidence |
| --- | --- | --- |
| Device migration | `0001_initial` applied | [Migration output](migration-output.txt) |
| First seed run | 15 created, 0 existing, 15 total | [First run](seed-first-run.txt) |
| Second seed run | 0 created, 15 existing, 15 total | [Second run](seed-second-run.txt) |
| ORM queries | 15 total, 4 offline, 5 routers, 3 in Chennai | [Shell output](orm-shell-output.txt) |
| Django system checks | No issues reported | [System check output](django-check-output.txt) |
| Django test suite | 14 passed | [Test output](test-output.txt) |
| Server restart | All 15 original rows persisted and SQLite integrity passed | [Full verification log](live-verification.txt) |

[Seed run screenshot](seed-runs.png) · [Test run screenshot](django-tests.png)
