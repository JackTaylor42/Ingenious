# Account and session implementation

## Scope and authority

- The account/session runtime implements the decisions in [session_description.md](session_description.md).
- This file records the implemented files and function contracts. Database reconstruction remains separate, explicitly authorized maintenance; runtime startup never applies schema changes.
- Paths below are relative to the repository root. Runtime imports follow the existing core/ namespace-package layout.
- Keep plain functions, native dictionaries, the existing async database pool, and parameterized SQL. Add no dependency or application layer.
- Authenticate frontend requests in the existing input parser. Existing organization, meeting, task, chat, and Zoom behavior stays under its current handlers.

## Implemented files and responsibilities

| File | Status | Responsibility |
| --- | --- | --- |
| core/db/create.sql | Implemented | Provides users.password_hash and sessions; includes only a salted hash of the approved admin password in the seed. |
| core/utils/db/users.py | Implemented | Provides insert_user and load_user_password alongside existing existence, displayed-person, and account-deletion SQL. |
| core/utils/db/sessions.py | Implemented | Provides load_session, upsert_session, refresh_session, and delete_session. |
| core/utils/common/credential.py | Implemented | Password hashing/verification, validate_session, and validate_api_request for protected APIs except logout. |
| core/utils/common/verify.py | Implemented | validate_id, validate_login_fields, parse_account_args, and parse_request_envelope; parsing alone makes no session changes. |
| core/handlers/users.py | Implemented | Provides handle_create_user, handle_login_user, and handle_logout_user alongside the existing account-deletion workflow. |
| core/main.py | Implemented | Imports and explicitly registers the three new handlers. No new application resource or middleware. |
| core/API usage.md | Implemented | Describes creation/login/logout, the bearer header, request bodies, responses, sliding expiration, and authentication errors. |
| core/README.md | Implemented | Describes account setup/login, authenticated API use, and fresh-schema requirements. |
| core/implementation/database.md | Implemented | Describes password_hash, sessions, cascade deletion, and the updated nine-table schema. |
| core/implementation/server_chat.md | Implemented | Describes parser/authentication contracts and the function catalog, retaining the chat stream and guard lifecycle. |
| core/implementation/request_logging.md | Implemented | Describes session verification and public-request metadata without a verified user ID. |
| core/implementation/information.md and information_description.md | Implemented | Describe authentication commits before separate domain actions. |
| core/implementation/zoom.md and zoom_description.md | Implemented | Describe bearer tickets on frontend calls and the separate browser callback/Zoom credential behavior. |

## Database changes

### users

- password_hash is required text with no default.
- Store the password algorithm, work settings, salt, and derived hash together in this field.
- Keep the existing identity, name constraints, lowercase naming rules, and explicit sign_up_ts.
- Supply the seeded admin account's approved password as a precomputed salted hash. Do not put its plaintext password into SQL or documentation.
- The encoded admin seed hash has already been generated with the shared scrypt settings and stored in create.sql. Fresh setup reuses it; no provisioning script, environment setting, or recurring hash-generation step is required.

### sessions

| Column | Type and rules |
| --- | --- |
| session_id | Integer identity primary key, following existing table conventions. |
| user_id | Required integer; unique; references users.user_id with cascading deletion. |
| ticket | Required text containing the SHA-256 hash of the random ticket. |
| start_time | Required timestamp with timezone; most recent successful login time. |
| end_time | Required timestamp with timezone; current expiration time. |

- Create sessions after users. The unique user_id constraint supplies its lookup index; add no duplicate index.
- Login inserts or updates on a user_id conflict. Replace ticket, start_time, and end_time, but not session_id.
- create.sql applies only to fresh creation. When an existing deployment lacks password_hash or sessions, stop the service and use the explicit delete/create/start workflow only after the user authorizes deleting its records. A code update or service restart alone cannot update that database.

## Function boundaries

- Database functions take an existing connection. They execute SQL and return native results, without acquiring connections, committing, normalizing input, checking permissions, or raising HTTP errors.
- Handlers own their account-creation and login transactions. validate_session owns the short authentication transaction used by the parser.
- Password functions perform blocking password work only. Async handlers call them through asyncio.to_thread so password calculation does not block unrelated requests.
- Keep ticket hashing inline in login, logout, and validate_session. It does not need a separate single-use wrapper or token service.
- Existing shared HTTP error formatting remains responsible for controlled responses and safe diagnostics.

## Password function catalog

### Shared stored format and calculation settings

- Use `scrypt$131072$8$1$<salt_hex>$<hash_hex>` for both runtime hashes and the admin seed. Dollar signs separate six fields; angle-bracketed labels stand for generated values, not literal stored text.

| Field | Meaning |
| --- | --- |
| scrypt | Algorithm identifier. |
| 131072 | n: the main work setting, controlling computation and memory cost. |
| 8 | r: the block-size setting, also affecting computation and memory cost. |
| 1 | p: the parallelization setting, specifying one independent unit of work; not an application thread count. |
| salt_hex | Random 16-byte salt encoded as 32 lowercase hexadecimal characters. Store it openly with the derived hash; generate a fresh salt for each password hash. |
| hash_hex | The 64-byte derived hash encoded as 128 lowercase hexadecimal characters. Recompute it during login using the submitted password and stored salt/settings. |

- Encode passwords with UTF-8, preserving their exact characters. Set dklen to 64 and maxmem to 268435456 bytes (256 MiB) explicitly. These are fixed calculation settings, not additional stored fields; maxmem is a limit rather than an allocation guarantee.
- Creation, verification, and one-time seed generation share this format. Do not add special malformed-stored-hash handling.

### hash_password — core/utils/common/credential.py — implemented

- **Description:** Create a salted password hash that can be checked later.
- **Input:** A password string already checked against the agreed 8–20 character and no-whitespace rules.
- **Modify:** Generate a fresh random salt and calculate hashlib.scrypt. No database, file, environment, logging, or HTTP changes.
- **Output:** One encoded string containing the algorithm name, work settings, salt, and derived hash for users.password_hash. Never return the plaintext password.
- **Implementation detail:** Use the exact shared format, UTF-8 encoding, salt size, work settings, derived-hash length, and memory allowance above.

### verify_password — core/utils/common/credential.py — implemented

- **Description:** Check a submitted password against a stored account hash.
- **Input:** The submitted password string and stored password_hash string.
- **Modify:** Read the stored algorithm/settings/salt, encode the submitted password as UTF-8, calculate the 64-byte hash with the shared memory allowance, and compare the result using hmac.compare_digest. No persistent changes or logging. Add no special branch for malformed stored hashes.
- **Output:** Boolean: true for a matching password, false for a nonmatching password. Unexpected internal failures remain controlled by the existing HTTP error boundary; do not include submitted credentials in authored exceptions.

## User SQL function catalog

### insert_user — core/utils/db/users.py — implemented

- **Description:** Insert an account without creating a session or organization membership.
- **Input:** Caller-owned connection; normalized user_name, first_name, and last_name strings; encoded password_hash; timezone-aware sign_up_ts.
- **Modify:** Insert one users row. Use the existing username uniqueness constraint with ON CONFLICT (user_name) DO NOTHING to report a duplicate without exposing a database error.
- **Output:** New integer user_id, or null if the lowercase username already exists. Caller owns commit and the HTTP conflict response. ON CONFLICT DO NOTHING never changes an existing user or session.

### load_user_password — core/utils/db/users.py — implemented

- **Description:** Fetch the information needed to check login credentials.
- **Input:** Caller-owned connection and normalized user_name.
- **Modify:** Read users by username, selecting only user_id and password_hash. No writes or permission decisions.
- **Output:** Dictionary containing user_id and password_hash, or null when no account matches. This result is internal and must not be returned wholesale to the frontend.

## Session SQL function catalog

### load_session — core/utils/db/sessions.py — implemented

- **Input:** Caller-owned connection and user_id.
- **Modify:** Select ticket and end_time by user_id with FOR UPDATE. The caller retains the lock through comparison and mutation.
- **Output:** Row or None. No HTTP errors or transaction completion.

### upsert_session — core/utils/db/sessions.py — implemented

- **Description:** Save a successful login, replacing only that user's previous ticket.
- **Input:** Caller-owned connection, user_id, hashed ticket, start_time, and end_time.
- **Modify:** Insert the session. On a user_id conflict, update ticket and both times while retaining session_id. Do not affect another user.
- **Output:** None after SQL execution. The handler must finish its transaction before returning the plaintext ticket.

### refresh_session — core/utils/db/sessions.py — implemented

- **Input:** Connection, user_id, requested_end_time.
- **Modify:** Update end_time by user_id using GREATEST(end_time, requested_end_time). The caller must first validate the ticket under the same transaction's row lock.
- **Output:** None; the caller commits.

### delete_session — core/utils/db/sessions.py — implemented

- **Input:** Connection and user_id.
- **Modify:** Delete by user_id after the caller validates the ticket under the same transaction's row lock.
- **Output:** Affected row count; the caller commits.

## Request parsing and authentication function catalog

### validate_session — core/utils/common/credential.py — implemented

- **Input:** Pool, user_id, plaintext ticket. No logout parameter.
- **Modify:** Hash with SHA-256 and lock the user's session. Missing or mismatched sessions return 401 without mutation. For a matching row, capture current time after locking. Delete expired rows and commit before raising 401; otherwise refresh to at least authentication time plus one hour and commit.
- **Output:** None on success; controlled 401 for incorrect/replaced or expired sessions. Used only by protected APIs other than logout.

### validate_api_request — core/utils/common/credential.py — implemented

- **Input:** Request only.
- **Modify:** Generate UUID and UTC metadata, read JSON, require an object, PostgreSQL-range integer user_id excluding Boolean, args object, and a Bearer header. Call validate_session. Log safe metadata using the matched backend route; no argument or ticket logging.
- **Output:** user_id and original args. Malformed JSON or a non-object body returns 400; invalid fields return 422; session rejection returns 401. Creation/login use parse_account_args; logout uses parse_request_envelope from utils/common/verify.py.

### Parsing helpers — core/utils/common/verify.py

| Function | Input | Modify | Output |
| --- | --- | --- | --- |
| validate_id | Value and field name | Validate an actual integer in PostgreSQL signed 32-bit range, excluding bool | Original integer or 422 |
| validate_login_fields | args | Check whitespace-free username, lowercase length at most 30, and UTF-8 password of 8–20 characters with no whitespace | None or 422; does not normalize or write |
| parse_account_args | Request | Decode JSON and require object body and args; no authentication | args; malformed JSON 400, non-object body/args 422 |
| parse_request_envelope | Request | Decode JSON, validate user_id and args; no authentication or logging | user_id/args; malformed or non-object body 400, invalid fields 422 |

## Account handler catalog

### handle_create_user — core/handlers/users.py — implemented

- **Description:** Create an account and return its identity without logging it in.
- **Input:** Request containing args.user_name, args.first_name, args.last_name, and args.password. No existing user_id or ticket required.
- **Modify:** Call parse_account_args and validate_login_fields to check username/password types, whitespace, UTF-8 password encoding, and limits. Require first_name and last_name to be strings, permitting empty strings under existing rules; normalize the three name fields to lowercase without adding a nonblank requirement. Call hash_password through asyncio.to_thread. Open the account write transaction and call insert_user with an explicit account creation time. Commit before success. Do not create a session, organization, or membership.
- **Output:** HTTP 201 containing user_id. An existing lowercase username, including a case-only variation, returns HTTP 409 with detail `Username already exists.` and leaves the original account unchanged. Invalid fields return 422. Reuse the existing account handler's database-unavailability handling and shared error formatter.

### handle_login_user — core/handlers/users.py — implemented

- **Description:** Verify credentials and issue a replacement session ticket for that user.
- **Input:** Request containing args.user_name and args.password. No existing user_id or ticket required.
- **Modify:** Call parse_account_args and validate_login_fields; require a whitespace-free string username and check its length after lowercasing before lookup. Use the lowercase username to read load_user_password in a short connection, then release that connection before calling verify_password through asyncio.to_thread. On success, generate a random ticket with secrets.token_urlsafe(32), hash it with SHA-256, capture login time, and set expiration one hour later. Open a write transaction and call upsert_session. Commit before returning the plaintext ticket. No device identity or other user's session is involved.
- **Output:** HTTP 200 containing user_id, plaintext ticket, and timezone-aware end_time. Unknown username and wrong password use the same controlled HTTP 401 explanation. Invalid input uses 422. Do not expose the password hash or full database row.
- **Account-deletion overlap:** If the user is deleted before saving the session, translate the sessions user foreign-key failure to controlled invalid-login 401 after rollback. Do not misclassify unrelated database errors or introduce a new account lock/guard.

### handle_logout_user — core/handlers/users.py — implemented

- **Input:** Request containing user_id, empty args, and a Bearer ticket.
- **Modify:** Call parse_request_envelope without validate_api_request or validate_session. Reject invalid arguments before session mutation. Hash the ticket and lock the session by user_id. Missing sessions and malformed/missing Bearer headers return 401 saying User is already logged out. Mismatched tickets return Session ticket is incorrect or replaced and preserve the row. Matching tickets delete the row. Commit before returning an expiration error.
- **Output:** Empty 204 for a valid logout; 401 saying User is already logged out for an expired matching session. Other input and database error handling remains unchanged.

## Existing functions and routes to preserve

| Function/file | Input | Modify | Output |
| --- | --- | --- | --- |
| check_user, core/utils/db/users.py | Connection and user_id. | Existing read-only existence query; no source change required. | Boolean, used by chat admission after acquiring its guard. |
| delete_user, core/utils/db/users.py | Connection and user_id. | Existing deletion; the new foreign key additionally cascades sessions without extra SQL. | Existing affected-row count. |
| handle_delete_user, core/handlers/users.py | Existing protected request. | Authentication now happens through its existing parser call; preserve leadership checks, sorted organization locks, and assignment/membership cleanup. Account deletion does not acquire chat_guards. | Existing empty 204 or controlled domain error. |
| parse_chat_input and handle_chat, core/handlers/chat.py | Existing request and authenticated parser result. | Inherit authentication through the current parser call; keep post-guard existence recheck, message order, persistence, and SSE lifetime. No session-specific source edits needed. | Existing prepared input and SSE/HTTP responses. |
| Existing frontend handlers in organizations.py, members.py, tasks.py, meetings.py, and zoom.py | Existing request with the new bearer header. | Already call validate_api_request before endpoint processing. No duplicated ticket logic or handler edits needed. | Existing endpoint responses after authentication. |
| handle_zoom_callback, core/handlers/zoom.py | Browser query parameters containing state plus code or access_denied. | Forward the result to the fixed iOS return URI. No code exchange, database mutation, or application session lookup. | HTTP 302 redirect or controlled 422 callback error, with no-store and no-referrer headers. |
| lifespan, core/main.py | FastAPI application. | Existing pool, clients, runners, and guards only. No source change required. | Existing async resource lifetime. |
| process_api_http_error and handle_unexpected_error, core/main.py | Existing request/error or middleware continuation. | Reuse safe logging and controlled formatting without new authentication middleware or formatter. | Existing controlled HTTP responses, including authored 401 details. |

### Route registration — core/main.py

- Import the three new handlers from handlers.users.
- Register POST /users/create with success status 201, POST /users/login with 200, and POST /users/logout with 204 using explicit app.add_api_route calls.
- Preserve all existing routes, callback behavior, exception handlers, resources, and guards.
- A request authenticated before logout or another login may finish. Do not add background checks to chat, model execution, or long-running meeting operations.

## Implemented dependency order

1. Update fresh schema and the admin seed hash; add password and SQL helper functions.
2. Add validate_session and extend the common parser, keeping its signature and protected-call return shape.
3. Add the three handlers and explicit route registrations.
4. Update active usage/design documents so existence-only authentication statements no longer contradict this feature.

## DO NOT

- DO NOT expand the implemented account/session behavior without an explicit user request.
- DO NOT add features outside session_description.md or change unrelated lines.
- DO NOT automatically log in a newly created account.
- DO NOT create a duplicate normalized username or overwrite an existing account during signup.
- DO NOT accept only a user ID as authentication for a protected frontend API.
- DO NOT put session tickets in the JSON request body or URL. Use the Authorization header.
- DO NOT store plaintext passwords or plaintext session tickets in the database, SQL setup, logs, comments, or committed documentation. The plaintext login ticket is returned only as the agreed login response.
- DO NOT use a plain SHA-256 password hash. Passwords use salted scrypt; random session tickets use SHA-256.
- DO NOT add Argon2id or another password-hashing dependency.
- DO NOT allow whitespace in passwords or accept passwords outside 8–20 characters inclusive.
- DO NOT trim, lowercase, or silently change a password.
- DO NOT keep multiple current session rows for one user.
- DO NOT track device identity to decide which session to replace. Use user_id.
- DO NOT invalidate another user's session because both accounts were used on the same device.
- DO NOT delete and recreate a session during login. Insert or update on conflict, preserving session_id.
- DO NOT rotate the ticket or reset start_time during ordinary refresh.
- DO NOT shorten end_time during refresh or use parser-entry time to decide whether a session has expired. Capture authentication time after obtaining the matching row lock.
- DO NOT delete a logout session before confirming that args is empty.
- DO NOT add a separate refresh API, refresh-token system, or background expiry worker.
- DO NOT roll back a committed refresh because the endpoint later fails.
- DO NOT return an expired-session error before the required deletion commits.
- DO NOT let a stale ticket refresh or delete a newer session. SQL refresh/deletion uses user_id only after ticket comparison under the same transaction’s row lock.
- DO NOT use already logged out for an incorrect/replaced ticket when a current session exists.
- DO NOT cancel or repeatedly reauthenticate already-admitted requests solely because logout or another login invalidates their ticket.
- DO NOT require an application ticket on the Zoom browser callback or restore its removed code-only test-user branch.
- DO NOT change Zoom token refresh, shared credential ownership, or organization permission rules through this feature.
- DO NOT duplicate authentication across every handler or add authentication middleware, services, classes, DTOs, an ORM, or a new logging layer.
- DO NOT let database helpers own connections/commits, raise HTTP errors, or import handlers/verification modules.
- DO NOT remove check_user, chat's existence recheck, or account-deletion organization locks merely because session authentication is added. Account deletion deliberately has no chat guard.
- DO NOT add migrations, automatic schema changes, or an automatic database reset.
- DO NOT add special malformed-stored-hash handling or a separate admin-password provisioning system.
- DO NOT add frontend implementation, password reset/change, account-profile editing, additional login methods, or other unrequested APIs.
- DO NOT edit archived descriptions to imply this design was previously implemented.
- DO NOT apply schema setup at startup or rebuild a database without explicit user authorization.
