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
| core/utils/db/users.py | Implemented | Provides insert_user and load_user_login alongside existing existence, displayed-person, and account-deletion SQL. |
| core/utils/db/sessions.py | Implemented | Provides load_session, check_session, upsert_session, refresh_session, and delete_session. |
| core/utils/verify/passwords.py | Implemented | Provides hash_password and verify_password using hashlib.scrypt. |
| core/utils/verify/verify.py | Implemented | Implements public/protected request parsing and validate_session for bearer authentication. |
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
- Keep ticket hashing inline in login and validate_session. It does not need a separate single-use wrapper or token service.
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

### hash_password — core/utils/verify/passwords.py — implemented

- **Description:** Create a salted password hash that can be checked later.
- **Input:** A password string already checked against the agreed 8–20 character and no-whitespace rules.
- **Modify:** Generate a fresh random salt and calculate hashlib.scrypt. No database, file, environment, logging, or HTTP changes.
- **Output:** One encoded string containing the algorithm name, work settings, salt, and derived hash for users.password_hash. Never return the plaintext password.
- **Implementation detail:** Use the exact shared format, UTF-8 encoding, salt size, work settings, derived-hash length, and memory allowance above.

### verify_password — core/utils/verify/passwords.py — implemented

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

### load_user_login — core/utils/db/users.py — implemented

- **Description:** Fetch the information needed to check login credentials.
- **Input:** Caller-owned connection and normalized user_name.
- **Modify:** Read users by username, selecting only user_id and password_hash. No writes or permission decisions.
- **Output:** Dictionary containing user_id and password_hash, or null when no account matches. This result is internal and must not be returned wholesale to the frontend.

## Session SQL function catalog

### load_session — core/utils/db/sessions.py — implemented

- **Description:** Find and lock the session matching the submitted account and ticket.
- **Input:** Caller-owned connection, integer user_id, and hashed ticket.
- **Modify:** Select the matching row using both user_id and ticket, with FOR UPDATE. The caller retains the row lock until commit or rollback, so login replacement cannot occur between the check and the matching refresh/deletion.
- **Output:** Dictionary containing end_time, or null for no match. No HTTP error and no commit.

### check_session — core/utils/db/sessions.py — implemented

- **Description:** Distinguish a missing session from an incorrect ticket during logout.
- **Input:** Caller-owned connection and integer user_id.
- **Modify:** Read whether any session exists for that user. Call this only when logout found no matching ticket. No writes.
- **Output:** Boolean existence result. The caller chooses the explanation; this function never grants access.

### upsert_session — core/utils/db/sessions.py — implemented

- **Description:** Save a successful login, replacing only that user's previous ticket.
- **Input:** Caller-owned connection, user_id, hashed ticket, start_time, and end_time.
- **Modify:** Insert the session. On a user_id conflict, update ticket and both times while retaining session_id. Do not affect another user.
- **Output:** None after SQL execution. The handler must finish its transaction before returning the plaintext ticket.

### refresh_session — core/utils/db/sessions.py — implemented

- **Description:** Save the new expiration for a session already validated under its row lock.
- **Input:** Caller-owned connection, user_id, hashed ticket, and requested_end_time equal to authentication time plus one hour.
- **Modify:** Update only end_time on the row matching both user_id and ticket, using GREATEST(end_time, requested_end_time). A refresh must never shorten the stored expiration. Keep session_id, ticket, and start_time unchanged.
- **Output:** None after SQL execution. The caller owns commit. This function neither decides expiration nor accepts an expired session.

### delete_session — core/utils/db/sessions.py — implemented

- **Description:** Remove exactly the ticket being expired or logged out.
- **Input:** Caller-owned connection, user_id, and hashed ticket.
- **Modify:** Delete only the row matching both values. Do not delete by user_id alone.
- **Output:** Integer affected-row count. The caller owns commit and error interpretation.

## Request parsing and authentication function catalog

### validate_session — core/utils/verify/verify.py — implemented

- **Description:** Check the bearer ticket and commit its refresh, expiry cleanup, or logout before returning control.
- **Input:** Existing pool; user_id; plaintext bearer ticket; logout Boolean, default false. The parser derives logout from its fixed backend operation name, never from request arguments. No parser-entry/arrival timestamp is supplied for expiration decisions.
- **Modify:** Hash the ticket with SHA-256, open a short connection transaction, and call load_session. After acquiring a matching row's lock, capture the current UTC authentication time and use that same instant for both the expiration check and requested_end_time calculation. Apply the outcomes below while retaining the matching row lock. Commit the transaction before returning or raising a controlled authentication error. Do not alter organization data, chat history, Zoom credentials, or guards.
- **Output:** None for an accepted authenticated request or successful logout. Otherwise raise HTTP 401 with a controlled explanation after any required deletion has committed.

| Result of lookup/check | Ordinary protected request | Logout |
| --- | --- | --- |
| Matching session, end_time after authentication time | Update end_time to GREATEST(end_time, authentication time plus one hour); commit; accept. | Delete the matching row; commit; accept. |
| Matching session, end_time at/before authentication time | Delete the matching row; commit; return 401 for expiration. | Delete the matching row; commit; return 401 saying already logged out. |
| No matching ticket | Return 401 without changing a session. | Use check_session: missing row means already logged out; an existing row means incorrect/replaced ticket. Return 401 and change nothing. |

- Do not raise the expired-session HTTP error inside a transaction that still needs to commit the deletion.
- Successful logout uses deletion instead of first extending a session that will immediately be removed. Keep this decision in the shared function so checking and deletion occur under the same matching-row lock.
- The parser must reject nonempty logout args before calling this function. Ordinary refresh-before-endpoint-validation policy does not authorize logout deletion before its empty-args check.
- Authentication means verifying the ticket/account match and expiration. A protected request is admitted only after that check succeeds and its session change commits. Starting the parser before expiry does not preserve eligibility through body-upload, connection, or row-lock waits.
- Database failures/cancellation roll back unfinished changes. Reuse existing handler/error boundaries rather than treating a database failure as bad credentials.

### parse_api_request — core/utils/verify/verify.py — implemented

- **Description:** Parse the common request, authenticate protected calls, and retain safe request metadata.
- **Input:** FastAPI Request and fixed backend-supplied request_api_name. Keep its current two-argument signature.
- **Modify:** Generate request.state.request_id and capture UTC parser-entry time for existing arrival metadata only; parse JSON; validate the common envelope. Only the backend names users/create and users/login select the public path. For those calls, require args without requiring user_id or a ticket, and validate their shared username/password rules. For protected calls, retain integer user_id/args checks and parse Authorization as a Bearer ticket. For users/logout, reject nonempty args with 422 before calling validate_session; for other protected operations, call validate_session before endpoint-specific validation. Pass logout true only for users/logout. Log only existing allowed metadata; public requests have no verified user ID to log. Do not record a Requests row or log bodies, usernames/passwords, or headers.
- **Output:** For public calls, a dictionary containing the original args. For protected calls, the existing dictionary containing user_id and original args. Preserve malformed-JSON 400 and invalid-input 422 behavior. Missing/malformed bearer headers and rejected sessions return 401. No endpoint work follows a rejected ticket.
- **Existing dependency change:** Replace its existence-only check_user lookup with session validation. Keep check_user itself because chat's post-guard existence recheck and the Zoom test callback still use it.
- **Password handling:** Reject any whitespace and lengths outside 8–20 inclusive. Preserve the submitted password exactly; malformed text must produce a controlled validation response rather than an exception containing the password.
- **Username handling:** For creation and login, require user_name to be a string before calling lower; missing, null, numeric, or object values return 422. Check the 30-character limit after lowercasing because lowercasing can increase length. Return original args; handlers use the lowercase username for storage/lookup. Existing rules permit an empty username; add no nonblank requirement or new trimming rule.

## Account handler catalog

### handle_create_user — core/handlers/users.py — implemented

- **Description:** Create an account and return its identity without logging it in.
- **Input:** Request containing args.user_name, args.first_name, args.last_name, and args.password. No existing user_id or ticket required.
- **Modify:** Call parse_api_request with users/create, which checks username/password types and limits. Require first_name and last_name to be strings, permitting empty strings under existing rules; normalize the three name fields to lowercase without adding a nonblank requirement. Call hash_password through asyncio.to_thread. Open the account write transaction and call insert_user with an explicit account creation time. Commit before success. Do not create a session, organization, or membership.
- **Output:** HTTP 201 containing user_id. An existing lowercase username, including a case-only variation, returns HTTP 409 with detail `Username already exists.` and leaves the original account unchanged. Invalid fields return 422. Reuse the existing account handler's database-unavailability handling and shared error formatter.

### handle_login_user — core/handlers/users.py — implemented

- **Description:** Verify credentials and issue a replacement session ticket for that user.
- **Input:** Request containing args.user_name and args.password. No existing user_id or ticket required.
- **Modify:** Call parse_api_request with users/login, which requires a string username and checks its length after lowercasing before any lookup. Use the lowercase username to read load_user_login in a short connection, then release that connection before calling verify_password through asyncio.to_thread. On success, generate a random ticket with secrets.token_urlsafe(32), hash it with SHA-256, capture login time, and set expiration one hour later. Open a write transaction and call upsert_session. Commit before returning the plaintext ticket. No device identity or other user's session is involved.
- **Output:** HTTP 200 containing user_id, plaintext ticket, and timezone-aware end_time. Unknown username and wrong password use the same controlled HTTP 401 explanation. Invalid input uses 422. Do not expose the password hash or full database row.
- **Account-deletion overlap:** If the user is deleted before saving the session, translate the sessions user foreign-key failure to controlled invalid-login 401 after rollback. Do not misclassify unrelated database errors or introduce a new account lock/guard.

### handle_logout_user — core/handlers/users.py — implemented

- **Description:** Complete the logout already checked and committed by the shared parser path.
- **Input:** Request with Authorization bearer ticket, integer user_id, and args as an empty object.
- **Modify:** Call parse_api_request with users/logout. The parser first rejects nonempty args with 422, without changing the session; validate_session then owns the matching-session deletion and commit. Add no second ticket check, duplicate deletion, post-deletion argument validation, or separate logout transaction in the handler.
- **Output:** Empty HTTP 204 after successful parser completion, or the controlled HTTP 401 from authentication. Reuse the existing database-unavailability and HTTP error paths.

## Existing functions and routes to preserve

| Function/file | Input | Modify | Output |
| --- | --- | --- | --- |
| check_user, core/utils/db/users.py | Connection and user_id. | Existing read-only existence query; no source change required. | Boolean, still used by chat admission and the configured Zoom test callback. |
| delete_user, core/utils/db/users.py | Connection and user_id. | Existing deletion; the new foreign key additionally cascades sessions without extra SQL. | Existing affected-row count. |
| handle_delete_user, core/handlers/users.py | Existing protected request. | Authentication now happens through its existing parser call; preserve leadership checks, organization cleanup, and chat guard. | Existing empty 204 or controlled domain error. |
| parse_chat_input and handle_chat, core/handlers/chat.py | Existing request and authenticated parser result. | Inherit authentication through the current parser call; keep post-guard existence recheck, message order, persistence, and SSE lifetime. No session-specific source edits needed. | Existing prepared input and SSE/HTTP responses. |
| Existing frontend handlers in organizations.py, members.py, tasks.py, meetings.py, and zoom.py | Existing request with the new bearer header. | Already call parse_api_request before endpoint processing. No duplicated ticket logic or handler edits needed. | Existing endpoint responses after authentication. |
| handle_zoom_callback, core/handlers/zoom.py | Existing browser query parameters and optional configured test owner. | Preserve forwarding and code-only test connection. No application session lookup. | Existing controlled redirect, empty test success, or protocol error. |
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
- DO NOT let a stale ticket refresh or delete a newer session, or delete a session by user_id alone.
- DO NOT use already logged out for an incorrect/replaced ticket when a current session exists.
- DO NOT cancel or repeatedly reauthenticate already-admitted requests solely because logout or another login invalidates their ticket.
- DO NOT require an application ticket on the Zoom browser callback or remove its approved code-only testing branch.
- DO NOT change Zoom token refresh, shared credential ownership, or organization permission rules through this feature.
- DO NOT duplicate authentication across every handler or add authentication middleware, services, classes, DTOs, an ORM, or a new logging layer.
- DO NOT let database helpers own connections/commits, raise HTTP errors, or import handlers/verification modules.
- DO NOT remove check_user, chat's existence recheck, or account-deletion guards merely because session authentication is added.
- DO NOT add migrations, automatic schema changes, or an automatic database reset.
- DO NOT add special malformed-stored-hash handling or a separate admin-password provisioning system.
- DO NOT add frontend implementation, password reset/change, account-profile editing, additional login methods, or other unrequested APIs.
- DO NOT edit archived descriptions to imply this design was previously implemented.
- DO NOT apply schema setup at startup or rebuild a database without explicit user authorization.
