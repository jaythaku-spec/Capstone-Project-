# NetPulse Hands-on 9 results

Verified on December 4, 2026 with FastAPI on port 8001 and Vite on port 5173. The SQLite verification used a disposable reconstruction of the Hands-on 7 demo inventory, and the Admin write walkthrough ran against a separate copy.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Hands-on 7 baseline | 54 pytest cases passed and the production build succeeded | [Baseline tests](baseline-pytest.txt) · [Baseline build](baseline-build.txt) |
| Hands-on 9 backend and frontend | 70 pytest cases passed and the production build succeeded | [Pytest](pytest-output.txt) · [Vite build](npm-build-output.txt) · [Terminal screenshot](tests-and-build.png) |
| Database upgrade | Backup verified. All 17 device rows and 4 alert rows persisted after creating the users table and seeding accounts | [SQLite verification](database-verification.txt) |
| Demo accounts | First run created 2. Second run created 0 and skipped both existing accounts. Admin and Viewer were active | [First run](seed-first-run.txt) · [Second run](seed-second-run.txt) · [Terminal screenshot](seed-runs.png) |
| Public endpoints and logins | Health and docs returned 200. Admin and Viewer login and safe profiles returned 200 | [Live API output](api-verification.txt) |
| Rejected requests | Missing or invalid bearer credentials returned 401. Viewer registration and status changes returned 403 | [Live API output](api-verification.txt) |
| Registration validation | A reserved device ID returned 422 and displayed a field error in Chrome. Registration succeeded after correcting the ID | [Browser log](browser-verification.txt) |
| Admin writes | Chrome registered a device with HTTP 201 and changed it offline with HTTP 200. The inventory and totals refreshed, and one offline alert appeared | [Admin write screenshot](admin-status-update.png) · [Browser log](browser-verification.txt) |
| Browser session | Logout, refresh, and a real 401 returned to sign-in. A simulated UI 403 displayed a permission message and kept the session active | [Browser log](browser-verification.txt) |

## Screenshots

- [Sign-in screen](login.png) and [mobile sign-in](login-mobile.png).
- [Admin dashboard](admin-dashboard.png) and [status update confirmation](admin-status-update.png).
- [Viewer dashboard](viewer-dashboard.png) and [mobile Viewer dashboard](viewer-mobile.png).

[Full live verification log](live-verification.txt) · [Security assessment](../../SECURITY_ASSESSMENT.md) · [Run the project](../../README.md)
