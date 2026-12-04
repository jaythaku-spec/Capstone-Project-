# NetPulse Hands-on 9 security assessment

The Hands-on 7 baseline passed 54 backend tests and built the React frontend. This review covers the copied FastAPI and React source, SQLite repositories, configuration, and local verification.

| Area | Hands-on 7 assessment | Verified Hands-on 9 controls |
| --- | --- | --- |
| Authentication | Confirmed issue. The baseline application exposed device and alert data without login. | Argon2id verification, a dummy check for unknown users, generic login errors, and HS256 bearer tokens with required signature and time validation. Malformed stored hashes fail safely. |
| Authorization | Confirmed issue. Device creation and status changes accepted requests directly. | FastAPI requires an active account for data routes and checks the current role for writes. Viewer writes return 403. The probe is a read-only simulation. |
| Input validation | Existing types, IPv4, enums, and pagination bounds were protected. Blank-after-trimming and oversized device names and IDs required review. | Registration rejects blank and oversized fields, slashes in IDs, and reserved IDs that conflict with device routes. Inventory search is bounded. Safe validation responses retain field locations and messages and omit submitted values. Login errors use a generic message. |
| SQL queries | Already protected. Repository and analytics queries use SQLAlchemy expressions and bound values. | User lookup uses SQLAlchemy bindings. The users table has unique indexed usernames and a role constraint. Existing device and alert rows survived additive schema creation. |
| Browser rendering | Already protected. React interpolated device and alert text. | Login, profile, and dashboard continue to render text through React. Protected API calls use a same-origin proxy and the bearer credential stays in memory. |
| Error handling | Unexpected errors were already generic. Validation payloads and authentication errors required review. | Authentication and permission errors expose generic details. Regression tests exercise redacted validation, request IDs, and safe 500 handling. |
| Secrets | Existing dotenv files were Git-ignored. Signing and password configuration required review for the new feature. | Environment settings supply a process-local generated signing key by default. `.env.example` has blank secret fields. Public profile schemas expose username, role, state, and creation time. |
| Logging | Already protected by request IDs, structured logging and sanitization. New credential fields required review. | The redaction list covers credential fields and hashes. The live verification checked captured server logs for disposable credentials, tokens, password hashes, and the signing key. |
| CORS and headers | Same-origin Vite proxy handled the public baseline. Direct browser origins and response headers required review for authenticated requests. | CORS permits the configured HTTP origins, methods, and request headers. Chrome uses the local proxy. API responses apply `nosniff`, `DENY`, `strict-origin-when-cross-origin`, and `no-store`. Preflight responses include request IDs. |

## Verification limits

The verification targeted local HTTP on FastAPI and Vite. The lab exercises access-token expiry and immediate account-state checks. HTTPS, production secret management, login rate limiting, MFA, refresh tokens, explicit token revocation, and password resets remain deployment or future-work items. [Recorded security verification](result/hands-on-09/README.md)
