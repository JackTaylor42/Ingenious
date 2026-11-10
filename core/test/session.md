# Account and session testing plan

## Scope and current status

- Test the implemented [session decisions](../implementation/session_description.md) and [function contracts](../implementation/session.md).
- Account creation, login, and logout parse directly in their handlers. Other protected APIs use the Request-only common parser and shared validation.
- Coverage includes locked ticket comparison, GREATEST refresh, commit-before-expired-error, replacement login, standalone logout, and the revised SQL interfaces.
- Earlier preimplementation results below are historical, not the current expected outcome.
- All test passwords, salts, and tickets are generated locally at execution time. No actual account password, admin credential, provider key, or fixed valid credential is embedded in the test files.

## Test files and boundaries

| File | Purpose |
| --- | --- |
| session_support.py | Lazy pending-implementation diagnostics, explicit test requests/headers, fixed clocks, SHA-256 ticket helper, and an independently generated valid password hash for SQL-only fixtures. |
| test_session_passwords.py | Real scrypt round trips and an independent calculation; exact encoding/settings, fresh salts, mismatch/case behavior, and constant-time comparison. |
| test_session_sql.py | Every new SQL function's result branches, bound parameters, ownership, execute/fetch failures, and cancellation. Native semantics are checked separately. |
| test_session_verification.py | Session validation outcomes and transaction boundaries; parser credential/header/envelope rules; logout validation order; authentication-time clock. |
| test_session_handlers.py | Creation/login/logout orchestration, normalization, offloaded password work, early rejection, controlled errors, cancellation, transaction failures, and route registration. |
| test_session_routes.py | Every protected frontend route rejects a missing bearer ticket before domain work; account methods, function inventory, module boundaries, and fresh schema declarations. |
| test_session_postgres.py | Real PostgreSQL constraints, upserts, GREATEST refresh, mutation after locked ticket validation, cascade deletion, commit-before-401, row-lock ordering, full HTTP lifecycle, and already-admitted chat completion. |

Existing test doubles replace only the boundary outside a test's purpose. SQL and hashing behavior are not validated solely by mocks: independent scrypt calculation and native PostgreSQL cases cover their meaning.

## Function and branch matrix

| Function | Required cases | Executable checks |
| --- | --- | --- |
| hash_password | Fresh random salt; UTF-8 input preserved; exact six-field format; n/r/p, dklen, maxmem, salt/result lengths; repeat password gets a different hash. | Both tests in test_session_passwords.py. |
| verify_password | Correct password true; wrong password false; changed case false; independent recomputation; constant-time comparison called. | Both tests in test_session_passwords.py. Malformed stored hashes are explicitly excluded. |
| insert_user | Returned ID; duplicate returns null; parameterized names/hash/time; caller owns transaction; execute/fetch errors and cancellation propagate. | Parameterized test_session_sql.py cases; native signup success/duplicate lifecycle. |
| load_user_login | Found row; missing row; limited internal projection; bound username; execute/fetch failures and cancellation. | Parameterized SQL cases and handler unknown/mismatch cases; native login lifecycle. |
| load_session | Lock by user_id and return stored ticket/end_time or None; caller-owned transaction; failures and cancellation. | Current unit, SQL, and native session cases. |
| upsert_session | Insert and replacement; preserve session_id; reset ticket/start/end; other user untouched; failures/cancellation. | SQL/handler cases and test_native_session_upsert_refresh_matching_and_cascade. |
| refresh_session | Update by user_id after locked validation; GREATEST prevents shortening; ticket and start time unchanged. | Current unit, SQL, and native session cases. |
| delete_session | Delete by user_id after locked validation; affected count; no owned transaction. | Current unit, SQL, and native session cases. |
| validate_session | Valid refresh; exact/past expiry delete and commit before 401; missing/mismatched ticket never mutates. No logout mode. | Current unit, SQL, and native session cases. |
| validate_session timing and failure | Clock read after matching lock; no parser timestamp argument; refresh uses that instant plus one hour; failures/cancellation at reads, writes, acquisition, commit, and exit do not report success. | test_expiration_clock_is_read_after_matching_row_lock and test_authentication_failure_and_cancellation_do_not_report_success; native committed expiry cleanup and blocking test. |
| parse_api_request public path | Removed. Creation/login validate JSON and credentials directly in account handlers. | Current unit, SQL, and native session cases. |
| parse_api_request protected path | Request-only signature; matched route logging; Bearer/header and envelope checks; non-object JSON is 400; original args retained; no credential logs. | Current unit, SQL, and native session cases. |
| handle_create_user | Name strings required; missing/wrong types rejected before hashing; lowercase/empty names; hash offloaded with no lease held; successful commit and ID; duplicate 409; no session; parser/work/transaction failures and cancellation. | Creation and parameterized failure tests in test_session_handlers.py; native signup tests. |
| handle_login_user | Lowercase lookup; unknown user short-circuits password verification; mismatch rejects; valid verification offloaded after read lease; random ticket stored only as hash; one-hour times; return only after write commit. | Login and parameterized failure tests in test_session_handlers.py; native HTTP lifecycle. |
| handle_login_user error branches | Parser/read/hash/upsert failures; read/write acquisition/commit/exit failures; cancellation; connection errors become 503 while unrelated operational errors propagate; only the sessions-user foreign-key failure becomes 401. | Handler error matrices, test_login_write_transaction_failure_does_not_return_new_ticket, and foreign-key classification test. |
| handle_logout_user | Direct parsing; empty args checked before DB; valid deletion/204; expiry deletion committed before 401; missing/header failure says already logged out; mismatched ticket uses incorrect/replaced and preserves the row. | Current unit, SQL, and native session cases. |

## Native database behavior

- Use the existing dedicated TEST_DATABASE_DSN workflow and disposable integration_check_ schema. Never fall back to DATABASE_DSN.
- Fresh-schema checks require password_hash, one unique session owner, non-null session fields, user foreign key/cascade, and the encoded admin seed format.
- Insert two users' sessions; replace one user's ticket and verify session_id is retained and the other user's session is unchanged.
- Apply a later expiration followed by an earlier one; the stored expiration must remain at the later value. A stale ticket cannot update or delete the replacement row.
- At exact expiry, call validation and inspect the session from a new connection after the 401. The row must already be gone, including through the logout handler.
- For locking, hold the matched session inside validation, start a replacement upsert on a second connection, and inspect pg_blocking_pids from a third connection. Release the first operation, then confirm replacement commits and the old ticket fails. Use bounded waits and release the gate in finally.
- Exercise creation, login, replacement, stale-ticket rejection, nonempty logout args, valid logout, and repeated logout through real routes/parser/SQL.
- Send a valid ticket to an endpoint whose arguments fail; verify its session refresh remains committed despite the 422.
- Start a real chat stream with a scripted model and a controlled construction gate. Log out after admission, reject a subsequent request using that ticket, then release the model and confirm the original stream completes and releases its guard.
- A schema declaration assertion cannot prove SQL execution. Native cases remain required after implementation.

## Stale test repairs

| Existing file | Change and reason |
| --- | --- |
| support.py | asgi_call accepts explicit optional headers. It still sends no authentication by default, preserving missing-ticket tests. |
| test_chat.py | Authenticated request helper and validate_session boundary stub replace the verifier's old check_user stub. Keep body/range, timestamp metadata, connection, preparation, and guard assertions. Unknown authenticated caller/session now rejects with 401. |
| test_backend.py | Chat-only calls explicitly send generated bearer tickets and stub session admission. Keep the separate chat existence check and all stream/fallback/guard/error assertions. Inject parser failures at validate_session. |
| test_zoom_request_logging.py | Supply bearer headers and stub validation rather than the old existence query; retain safe metadata/no-code/no-ticket logging checks. |
| test_summary_routes.py | Authenticate cases intended to reach summary argument validation, so missing tickets do not mask timezone/meeting validation. Missing-ticket behavior has its own route tests. |
| test_zoom_handlers.py | Authenticate the real-parser connection composition case; retain the committed-authentication-before-provider-work boundary and provider/credential transaction assertions. Browser callback tests remain ticket-free. |
| test_information_integration.py | Permit the three planned user handlers and require the verifier's new session SQL dependency while retaining check_user for other callers. |
| test_postgres.py and test_zoom_postgres.py | Include generated valid password hashes in account fixture inserts. The real-parser chat case provisions a generated session and sends its header. Existing native cases still require the updated fresh schema. |

The old server/chat catalog continues describing its existing functions. test_session_routes.py separately checks the complete planned session function inventory, without claiming the runtime catalog has already been implemented.

## Execution

Run from the repository root with the existing user-provisioned environment. No dependency installation is needed.

Offline collection:

```sh
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step=12 --zoom-step=17 --collect-only -q
```

Focused session contracts:

```sh
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_session_passwords.py core/test/test_session_sql.py core/test/test_session_verification.py core/test/test_session_handlers.py core/test/test_session_routes.py --tb=no --show-capture=no -q
```

Complete offline regression:

```sh
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step=12 --zoom-step=17 --tb=no --show-capture=no -q
```

After runtime/schema implementation, use the existing native runner from the repository root. The environment must supply a dedicated TEST_DATABASE_DSN; loading credentials through source.sh is allowed, inspecting or printing them is not.

```sh
source ./core/bin/source.sh
python core/test/run_database.py --information-step=12 --zoom-step=17
```

- --tb=no and --show-capture=no avoid dumping generated credential values from failed fixture representations. Do not expose raw database connection tracebacks.
- Once the implementation exists, measure branch coverage with the already-installed pytest-cov support, targeting utils.verify.passwords, utils.db.sessions, utils.verify.verify, utils.db.users, and handlers.users. Distinguish new functions from preexisting account deletion/person helpers in those modules.
- Before runtime implementation, missing functions prevent those branches from executing. These tests specify branch cases; they do not establish measured branch coverage or passing future behavior yet.
- Current execution results are recorded below; do not rewrite historical validation records.

## Local code-review verification — 2026-11-10

- Updated session SQL, Request-only parsing, direct account handlers, and standalone logout coverage; focused session run: 204 passed.
- Full offline suite with Information step 12 and Zoom step 17: 2,428 passed and 112 native-database cases skipped.
- Follow-up catalog, SQL, organization/account, and route run: 202 passed and one strict expected failure for the existing account-deletion guard mismatch.
- TEST_DATABASE_DSN is configured, but its PostgreSQL connection failed with OperationalError. Native SQL cases were updated and syntax-checked, but not executed. No schema, server, or deployment was changed.
- Account deletion still references state.guards, while startup creates state.chat_guards. The regression expects the handler to work with startup state and is explicitly marked as a known failure; permission to change that runtime reference is pending.

## Historical preimplementation test-authoring results

- Baseline: 2,178 passed, 106 skipped; all Information and Zoom stages enabled.
- Final collection: 2,546 tests, without collection errors.
- Full offline red run: 2,088 passed, 98 failed, 246 setup errors, and 114 native-database cases skipped. The failures cover absent account/session modules, functions, routes, and schema; repaired older fixtures also report the missing validate_session boundary. A focused run confirmed the explicit implementation-pending diagnostic for handle_create_user.
- Native execution is deferred because the approved session schema/runtime has not been implemented. No application or test database was changed by this task.
- Parsed all seven new Python test/support files and checked tracked diffs for whitespace errors. Neither check establishes executable branch coverage.

## DO NOT

- DO NOT implement or patch production functions, routes, schema, or deployment to make these tests pass during this task.
- DO NOT silently skip, xfail, or weaken a missing session requirement.
- DO NOT claim all branches executed or that native database checks passed before implementation and actual execution.
- DO NOT install dependencies, use containers, or use the application database for tests.
- DO NOT put real credentials or the approved admin password into test source, fixtures, logs, or this document.
- DO NOT add tests for malformed stored password hashes, password reset/change, additional login methods, device tracking, or other excluded features.
- DO NOT change the implementation document's production scope or restore its removed test components; this file owns the testing plan.
