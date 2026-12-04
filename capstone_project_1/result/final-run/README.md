# Project 1 final verification

The final run started FastAPI and served the built React bundle through Vite preview from the consolidated project. All 70 pytest tests passed, the production build succeeded, and Chrome verified both roles. Registration and status updates ran against disposable SQLite copies. The workspace inventory kept all 17 devices and 4 alerts. [Final run transcript](verification.txt) · [Project setup](../../README.md)

## Requirements checked

| Hands-on | Verified in Project 1 | Original evidence |
| --- | --- | --- |
| 1 | Device API, OpenAPI schema, and one UTC alert per online-to-offline transition | [Architecture and Swagger](../hands-on-01/README.md) |
| 2 | Repository contract, fleet summary, simulated probe, and sequential and concurrent probe demos | [Backend fundamentals](../hands-on-02/README.md) |
| 3 | SQLite persistence, transactional updates, CRUD demo, and the ASGI and WSGI explanation | [SQLite integration](../hands-on-03/README.md) |
| 4 | Request IDs, structured outcomes, and credential redaction | [Logging and traces](../hands-on-04/README.md) |
| 5 | Inventory dashboard, filtering and pagination, and repeatable 15-device seeding | [Inventory and dashboard](../hands-on-05/README.md) |
| 6 | Admin registration, invalid ID feedback, combined filters, and responsive layouts | [Registration and filters](../hands-on-06/README.md) |
| 7 | Device and alert analytics, SQL query plans, SQLite backups, and repeatable demo alert seed and cleanup | [Analytics and checkpoint](../hands-on-07/README.md) |
| 9 | Argon2id, expiring access tokens, Admin and Viewer access, 401 and 403 responses, and repeatable account seeding | [Authentication and security](../hands-on-09/README.md) |

The original Hands-on 7 source ZIP is a separate submission artifact. The Git checkpoint documents its recorded checksum and the project guide provides the archive command. [Source checkpoint](../../README.md#hands-on-7-source-checkpoint)

## Cursor-free screenshots

The final images were captured directly in headless Chrome with the pointer and text caret hidden. The archived milestone images and the screenshots embedded in the first assessment PDF were also visually checked for visible pointers.

- [Desktop sign-in](login.png) and [mobile sign-in](login-mobile.png)
- [Admin dashboard](admin-dashboard.png), [Add Device form](add-device-form.png), [combined filters](combined-filters.png), and [status update](admin-status-update.png)
- [Viewer dashboard](viewer-dashboard.png) and [mobile Viewer dashboard](viewer-mobile.png)
