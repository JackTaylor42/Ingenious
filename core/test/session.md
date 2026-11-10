# Account and session testing plan

## Scope and current status

- Test the approved [session decisions](../implementation/session_description.md) and [implementation plan](../implementation/session.md) before implementing runtime code.
- This change adds executable tests, repairs affected test fixtures/contracts, and writes this plan. It does not implement account/session functions, routes, or SQL setup.
- Missing functions produce explicit implementation-pending failures at test execution, not import errors during collection. New contracts are not skipped or marked expected-failure merely because implementation is pending.
- The current runtime should fail the new requirements. Updated older authentication-boundary tests also remain red until validate_session exists. A green result is required after implementation, not manufactured by weakening the tests now.
- Baseline before test changes: 2,178 passed and 106 native-database cases skipped with all Information and Zoom stages enabled.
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
| test_session_postgres.py | Real PostgreSQL constraints, upserts, GREATEST refresh, ticket-qualified mutation, cascade deletion, commit-before-401, row-lock ordering, full HTTP lifecycle, and already-admitted chat completion. |

Existing test doubles replace only the boundary outside a test's purpose. SQL and hashing behavior are not validated solely by mocks: independent scrypt calculation and native PostgreSQL cases cover their meaning.

## Function and branch matrix

| Function | Required cases | Executable checks |
| --- | --- | --- |
| hash_password | Fresh random salt; UTF-8 input preserved; exact six-field format; n/r/p, dklen, maxmem, salt/result lengths; repeat password gets a different hash. | Both tests in test_session_passwords.py. |
| verify_password | Correct password true; wrong password false; changed case false; independent recomputation; constant-time comparison called. | Both tests in test_session_passwords.py. Malformed stored hashes are explicitly excluded. |
| insert_user | Returned ID; duplicate returns null; parameterized names/hash/time; caller owns transaction; execute/fetch errors and cancellation propagate. | Parameterized test_session_sql.py cases; native signup success/duplicate lifecycle. |
| load_user_login | Found row; missing row; limited internal projection; bound username; execute/fetch failures and cancellation. | Parameterized SQL cases and handler unknown/mismatch cases; native login lifecycle. |
| load_session | Matched end_time; no match; both account and ticket predicates; FOR UPDATE; caller retains lock; failures/cancellation. | SQL cases, validation outcome tests, native replacement-lock test. |
| check_session | Present true; absent false; read only; used only for unmatched logout; failures/cancellation. | SQL cases and test_no_matching_ticket_never_mutates_current_session. |
| upsert_session | Insert and replacement; preserve session_id; reset ticket/start/end; other user untouched; failures/cancellation. | SQL/handler cases and test_native_session_upsert_refresh_matching_and_cascade. |
| refresh_session | Correct ticket extends end_time; older requested end_time cannot shorten it; wrong/replaced ticket has no effect; other fields unchanged; failures/cancellation. | SQL GREATEST/predicate checks, validation call contract, native refresh sequence. |
| delete_session | One matched row deleted; missing/wrong ticket affects zero rows; replacement/other user preserved; failures/cancellation. | SQL cases and native session/lifecycle checks. |
| validate_session | Valid refresh; exact-expiry and past-expiry delete then 401; valid logout delete; expired logout delete then already-logged-out 401; unmatched normal request; unmatched logout with missing/existing row. | test_matched_session_valid_expired_and_logout and test_no_matching_ticket_never_mutates_current_session. |
| validate_session timing and failure | Clock read after matching lock; no parser timestamp argument; refresh uses that instant plus one hour; failures/cancellation at reads, writes, acquisition, commit, and exit do not report success. | test_expiration_clock_is_read_after_matching_row_lock and test_authentication_failure_and_cancellation_do_not_report_success; native committed expiry cleanup and blocking test. |
| parse_api_request public path | Creation/login need no identity or ticket; args returned unchanged; verified user ID absent from public logs; malformed JSON/body/args; missing/wrong-type credentials; password length boundaries, whitespace, UTF-8 errors; username length after Unicode lowercase; empty username allowed. | Public-parser parameterized tests in test_session_verification.py. |
| parse_api_request protected path | Missing/malformed bearer; case-insensitive scheme; unchanged protected result; backend operation chooses exemption/logout; input cannot choose it; reject nonempty logout args before authentication; propagate controlled/unexpected/cancellation failures without accepted-user log. | Protected-parser tests in test_session_verification.py, existing test_chat.py envelope/range/metadata/connection checks, all-route missing-ticket checks. |
| handle_create_user | Name strings required; missing/wrong types rejected before hashing; lowercase/empty names; hash offloaded with no lease held; successful commit and ID; duplicate 409; no session; parser/work/transaction failures and cancellation. | Creation and parameterized failure tests in test_session_handlers.py; native signup tests. |
| handle_login_user | Lowercase lookup; unknown user short-circuits password verification; mismatch rejects; valid verification offloaded after read lease; random ticket stored only as hash; one-hour times; return only after write commit. | Login and parameterized failure tests in test_session_handlers.py; native HTTP lifecycle. |
| handle_login_user error branches | Parser/read/hash/upsert failures; read/write acquisition/commit/exit failures; cancellation; connection errors become 503 while unrelated operational errors propagate; only the sessions-user foreign-key failure becomes 401. | Handler error matrices, test_login_write_transaction_failure_does_not_return_new_ticket, and foreign-key classification test. |
| handle_logout_user | Delegate exactly once; no independent connection/deletion; empty 204; parser HTTP/connection/unexpected/cancellation outcomes. | Logout and handler parser-error tests; native valid/expired/missing/stale/nonempty-args cases. |

## Native database behavior

- Use the existing dedicated TEST_DATABASE_DSN workflow and disposable integration_check_ schema. Never fall back to DATABASE_DSN.
- Fresh-schema checks require password_hash, one unique session owner, non-null session fields, user foreign key/cascade, and the encoded admin seed format.
- Insert two users' sessions; replace one user's ticket and verify session_id is retained and the other user's session is unchanged.
- Apply a later expiration followed by an earlier one; the stored expiration must remain at the later value. A stale ticket cannot update or delete the replacement row.
- At exact expiry, call validation and inspect the session from a new connection after the 401. The row must already be gone, including for logout.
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

## Results of this test-authoring change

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
