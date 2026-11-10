# Validation record

For current database setup, execution commands, and temporary-schema cleanup, use [the test database workflow](README.md#test-database-workflow). The dated entries below are historical results, not instructions for preparing today's schema.

## Completed Information implementation — 2026-11-04

- Implemented all 12 steps: 29 SQL functions, nine reusable helpers, 28 Information handlers, explicit POST registrations, and the required chat admission recheck after acquiring the user guard. Existing shared verification and HTTP formatting remain the entry and error boundaries.
- Added `core/test/run_database.py` for the README's dedicated test database workflow. It applies the current `create.sql` transaction in a unique schema, selects it only for the pytest child, and drops that schema afterward. Existing public schemas and the application database were not changed.
- Ran both stages cumulatively after every milestone against native PostgreSQL 18: steps 1–9 passed with 435, 504, 552, 561, 605, 609, 640, 757, and 1,007 tests. Step 10 initially exposed an off-by-one test expectation: its fixture contains eight visible tasks for Members and nine for Executive/Leader, requiring eight/nine person lookups. Corrected that count; step 10 passed 1,448 tests, step 11 passed 1,638, and step 12 passed 1,641.
- Reviewed every uncovered branch in the first full coverage run. Added 28 cases ensuring non-connection operational database errors propagate rather than become 503, plus two task-creation cases for invalid date types and noncanonical dates.
- Final command: `source core/bin/source.sh`, then `python core/test/run_database.py --information-step 12 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing`. Result: **1,671 passed**, no skips or deselections, in 47.23 seconds. All **22 runtime modules reached 100% statement and branch coverage: 1,456 statements and 500 branches**. Python control-flow coverage complements the native SQL and transaction checks; no live provider calls were made.
- Every temporary schema was removed, including after the failed step-10 run. The same 16 upstream dependency warnings remain. No dependencies were installed or credential values displayed. Static review and `git diff --check` passed.

Updated 2026-11-02.

- PyPI DNS and HTTPS access now succeed. uv successfully synchronized the implementation and test dependencies into core/.venv using core/pyproject.toml and core/uv.lock.
- Runtime imports succeeded for FastAPI, Uvicorn, httpx, LangChain, all five native provider integrations, psycopg/pool, and sse-starlette. No provider/model clients were constructed and no credential files were read.
- pytest, pytest-asyncio, and pytest-cov are development dependencies in the same core project. Verified that runtime packages and pytest import from the interpreter whose sys.prefix is core/.venv.
- Removed the obsolete core/test/.venv and core/test/uv.lock. core/test/pyproject.toml now holds pytest/coverage configuration only. Both implementation and tests use the same resolved runtime packages.
- `uv run --project core --no-sync pytest -c core/test/pyproject.toml core/test --collect-only -q` succeeded: 320 test cases collected. This verifies collection, not test execution or backend behavior.
- The earlier static check compiled all 15 Python source files and mapped the test plan to all 24 documented backend functions.
- Full test execution, native provider calls, real PostgreSQL behavior, and measured branch coverage remain unverified. The planned backend implementation and SQL scripts are not present yet. PostgreSQL tests require the explicit --database option and dedicated TEST_DATABASE_DSN.

Use the shared-environment commands in plan.md. Adapt only the documented provisional bindings if implementation chooses equivalent signatures or containers; retain the behavioral assertions.

## SQL implementation checkpoint — 2026-11-02

- Added db/create.sql and db/delete.sql. The creation script defines the eight documented tables, three enums, shared Executive-leader constraint function, two constraint triggers, and three history indexes. Neither script has been executed.
- Static review checked the schema against both database documents and verified comment spacing. This does not validate PostgreSQL parsing or behavior.
- The shared interpreter is Python 3.14.3 with psycopg 3.3.6, psycopg-pool 3.3.3, and pytest 9.2.0. The psql client is available, but TEST_DATABASE_DSN is not exported to the coding-agent session. No credential file or connection value was read.
- Native schema tests and Python implementation are paused for the user's manual test-database setup and instruction to continue. No backend test execution or schema-test success is claimed at this checkpoint; no packages were added.

## Environment-enabled schema test attempt — 2026-11-02

- Following the user's instruction to proceed, sourced core/bin/source.sh only for test execution and a database readiness check; no credential values were displayed.
- Selected eight native schema cases in test_postgres.py and stopped at the first setup error: 1 error, 5 deselected, with the remaining selected cases unexecuted. No schema assertion passed.
- A separate read-only check connected successfully through TEST_DATABASE_DSN. The server reports PostgreSQL 18, and all eight required tables are absent from the connection's search path. The plans specify PostgreSQL 16.
- Implementation remains paused pending approval of database setup and the local PostgreSQL version. No schema creation, database deletion, package changes, or Python implementation followed the failure.

## PostgreSQL 18 setup attempt — 2026-11-02

- The user approved PostgreSQL 18 and initialization of the database targeted by TEST_DATABASE_DSN. A read-only check confirmed that the existing target is a non-maintenance database with no user relations or public functions/types.
- Attempted to apply the schema transaction from db/create.sql through psql without recreating or dropping the existing database. The psql connection failed with exit status 2 before SQL execution; no objects were created and schema tests were not rerun.
- The attempted connection supplied the full DSN through PGDATABASE. Proposed correction: use psql's documented --dbname connection-string argument while suppressing credential-bearing output. Awaiting approval to retry, as required by the user's stop-on-failure instruction.

## Schema syntax checkpoint — 2026-11-02

- After the user approved retrying, psql connected using --dbname but rejected the schema with SQLSTATE 42601. The schema transaction rolled back.
- A read-only diagnostic located the syntax error at `position position NOT NULL` in Belongs. PostgreSQL rejects the unquoted type name in that declaration. The public schema still has zero relations.
- Proposed fix: rename the enum type to membership_position and update its column declaration, trigger variable, and cast, preserving the position column and Member/Executive values. Schema tests and further implementation await approval of this correction.

## Initialized schema and enum naming revision — 2026-11-02

- The user first requested inline allowed-value declarations. Applied text columns with CHECK constraints to the existing empty PostgreSQL 18 test database; all eight selected schema tests passed.
- Implemented check_user, load_user_messages, tool_error_description, and db_message. Their targeted checks passed in groups of 2, 5, 9, and 14 cases respectively. Remaining Python functions are pending.
- The user then requested native enums with enum_ prefixes. create.sql now defines enum_position, shared enum_visibility, and enum_status.
- Converting the initialized test database rolled back with SQLSTATE 0A000. The leadership trigger explicitly depends on the position column. Proposed correction: drop and recreate that trigger around the column conversion within the same transaction. Approval is pending; the database still uses the previously tested text/CHECK schema.

## Native enums and runtime implementation checkpoint — 2026-11-02

- After approval, converted the test database to enum_position, shared enum_visibility, and enum_status in one transaction, recreating the dependent leadership trigger. The eight schema checks passed. After implementing database writers and history helpers, all 12 available PostgreSQL cases passed; the whole-chat case remains pending.
- New function checks passed: save_request (15), save_messages (20), restore_history (4), terminal invalid-call repair (8), current-message selection (3), load_runners (42), order_runners (2), get_weather (21), build_tools (1), and build_agent (39).
- HTTP/request helpers passed targeted checks: parsing (21), lock (1), release (4), controlled HTTP errors (10), cleanup (5), final response saving (5), and SSE sender (4). These counts describe separate targeted runs, not a complete-suite run.
- Implemented run_agent and stopped at its first integration-test failure. The real v3 SDK returns final AIMessage.content as native blocks, while test_streaming.py expects the string ab. Text queueing, terminal completion, and one final save passed the preceding assertions. Proposed test correction: use the public message.text accessor for plain-text assertions while preserving canonical content blocks in production storage.
- Remaining work: approve and correct native-message text expectations, finish producer validation, implement handle_chat and main.lifespan, and run complete/integration suites. No packages or real provider calls were added.

## Completed implementation validation — 2026-11-02

- The user approved public .text access for text assertions. Updated the four affected v3 integration assertions; canonical message serialization assertions continue to compare full native payloads.
- Completed all 24 planned Python functions and both SQL scripts. Added handle_chat and main.lifespan after the earlier checkpoint. Targeted tests passed for streaming/native tools (36), handle_chat (20), lifespan/registration (8), and whole-backend behavior (14).
- Final command: `source ./core/bin/source.sh && python -m pytest -c core/test/pyproject.toml core/test --database -x --tb=no --show-capture=no --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing -q`. Result: 320 passed in 9.19 seconds, including all 13 native PostgreSQL cases and the real PostgreSQL-backed POST /chat.
- Production-only coverage with branch measurement enabled: 96% combined, 369 statements, 10 missed statements, 114 branches, and 6 partially covered branches. Coverage is not complete. Reviewed uncovered paths: rejection of unsupported message kinds, invalid internal queue items, replay-error/cancellation alternatives, synchronous producer transport closing, numeric provider-status alternatives, and preparation cleanup failures.
- Compiled all seven production Python modules and verified every production Python/SQL file has at most four consecutive lines without a comment, counting blank lines. Git diff whitespace checks passed.
- The final run reported 16 upstream warnings covering LangSmith asyncio deprecation, LangChain's Pydantic v1 compatibility import, and the experimental v3 protocol. They did not fail tests. No packages were installed, no live provider requests were made, and no database was dropped. The initialized test database uses PostgreSQL 18 and the three approved enum_ type names.

## Simplified lifecycle scripts checkpoint

- Added db_create.sh, db_delete.sh, and stop.sh; start.sh records its exec-preserved PID. Each script first loads source.sh. Database wrappers now contain their own short inline DSN-to-psql invocation; the user rejected the extra setup.py helper and test_setup_scripts.py, and both files were removed.
- Reduced README.md to the configured-PostgreSQL workflow. Per the latest user instruction, create.sql seeds ingenious admin, organization Ingenious, and its Executive leader membership within the schema transaction.
- Bash syntax checks passed for all four executable lifecycle scripts. The first new setup test failed because the imported module's SQL path contains core/test/../db, while the assertion expects a canonical core/db path. No database or backend was launched by this check.
- The earlier helper-path mismatch is superseded by removal of that helper. Inline script checks passed for both wrappers: maintenance-connection derivation, configured host/port/user retention, direct SQL-file delegation, native failure propagation, and rejection of a maintenance-database deletion target (six cases). No real database was created or deleted in those checks; the revised seed has not yet been exercised against PostgreSQL.

## Meeting schema validation — 2026-11-03

- Built the current create.sql schema and dev seed in a temporary PostgreSQL schema inside a rolled-back transaction. Verified both pending defaults, independent transcript/summary states, required fields, the 30-character title limit, rejection of invalid file-status values, and enum_task_status with incomplete/complete values. The verification schema was removed by rollback.
- Full suite against the existing public test schema: 320 passed in 5.62 seconds. Inspection showed that schema predates user_name and the new meeting columns, so this result does not establish compatibility with the latest schema.
- Ran native integration tests against a separate temporary schema created from the current create.sql. Stopped on the first fixture setup error: users.user_name was omitted, SQLSTATE 23502. Proposed fix: supply unique lowercase usernames of at most 30 characters in both user fixtures and distinct organization names in organization fixtures.
- Removed the temporary integration schema after testing. Existing public schemas and application code were not altered. Awaiting approval before changing fixtures and rerunning latest-schema integration tests.

## Updated fixtures and latest-schema suite — 2026-11-03

- With user approval, updated both user-insertion helpers in test_postgres.py to supply unique lowercase usernames of 30 characters. Organization fixtures now generate distinct lowercase names. Test assertions and application code were unchanged.
- Built a temporary PostgreSQL schema from the current create.sql, including the dev seed, meeting_title, both file-status columns, and enum_task_status. Pointed TEST_DATABASE_DSN at that schema through its connection search_path for the full suite.
- Result: 320 passed, including all 13 native PostgreSQL cases, in 5.69 seconds. The run reported the same 16 upstream compatibility/deprecation/experimental-protocol warnings.
- Dropped the temporary schema after testing. Existing public schemas were unchanged. Git diff whitespace checks passed; implementation-plan fixture warnings were updated to reflect the successful run.

## Unrestricted meeting title — 2026-11-03

- Changed meeting_title to text NOT NULL, with no declared length limit. Updated the database description and both implementation plans.
- Added four native PostgreSQL cases covering a 31-character title, a long Unicode title, an empty title, and rejection of NULL. Successful inserts also verify pending artifact-status defaults. All four targeted cases passed.
- Full suite against a temporary schema built from the updated create.sql: 324 passed, including all 17 native PostgreSQL cases, in 6.75 seconds. The same 16 upstream warnings remain.
- Removed the temporary schema afterward; existing public schemas were not altered. Python compilation and Git diff whitespace checks passed.

## Task-history editor checkpoint — 2026-11-03

- Added nullable historical integer editor to tasks_history, without a user foreign key, and a check requiring meeting_id or editor to be non-NULL. Both may be present. Updated the schema documents and implementation plans.
- Added five native PostgreSQL cases: four source-field combinations and one editor-retention case covering account deletion and repeated manual snapshots.
- Python compilation and Git diff whitespace checks passed. Native execution stopped before creating a verification schema: the TEST_DATABASE_DSN connection raised OperationalError, and pg_isready reported no response. The five new cases and the full updated suite have not run. No existing database schema was altered.

## Exclusive task-history source refinement — 2026-11-03

- Tightened the source check to num_nonnulls(meeting_id, editor) = 1. Updated the schema documents and four-combination test so both NULL and both non-NULL are rejected.
- Python compilation and Git diff whitespace checks passed. PostgreSQL still reports no response; native execution of the five new cases and the full updated suite remains pending. Existing databases were not altered.

## Exclusive task-history source verification — 2026-11-03

- Built the current create.sql schema and dev seed in a temporary PostgreSQL schema. All five targeted task-history cases passed: meeting-only, editor-only, rejection of both/neither, and editor retention after account deletion with repeated manual snapshots.
- Full suite: 329 passed, including all 22 native PostgreSQL cases, in 7.42 seconds. The same 16 upstream warnings remain.
- Removed the temporary schema after testing. Existing public schemas were unchanged.

## Snapshot-stored task visibility — 2026-11-03

- Moved task_visibility from Tasks to Tasks_history as enum_visibility NOT NULL without a default. The latest task_history_id supplies effective visibility for the entire task, all history, and related chunks. Tasks without history have no effective visibility.
- Updated existing task-history fixtures and added six cases covering accepted/invalid visibility values, both directions of visibility change, selection by history ID despite reversed timestamps, exclusion of tasks without history, and filtering by the latest rule before reading older snapshots. All six targeted cases passed.
- Full suite against a temporary schema created from the updated create.sql: 335 passed, including all 28 native PostgreSQL cases, in 7.66 seconds. The same 16 upstream warnings remain.
- Removed the temporary schema afterward. Existing public schemas and application runtime were unchanged; Python compilation and Git diff whitespace checks passed.

## Shared API request recording — 2026-11-03

- Moved save_request unchanged from db/harness_db.py to db/common.py. Updated the chat import, direct test callers, module-contract assertions, and implementation-plan ownership; no compatibility wrapper was added.
- Targeted persistence, preparation, and contract tests: 70 passed. Full suite against a temporary schema built from the current create.sql: 335 passed, including all 28 native PostgreSQL cases, in 5.72 seconds.
- Removed the temporary schema afterward; existing public schemas were unchanged. The same 16 upstream warnings remain, and Git diff whitespace checks passed.

## HTTP error middleware and approved input changes — 2026-11-04

- Added handle_unexpected_error HTTP middleware. Unexpected failures before response start produce one application error record with the original exception and traceback, and return only the generic 500 JSON body without escaping to the server for duplicate logging. Expected HTTPException responses and controlled tool/SSE logging remain unchanged.
- Added caller integer-range checks and controlled 422 handling for unsupported request-audit JSON values. Tests verify range boundaries, rejection before database work, rollback, and no published request ID after an unrecordable input.
- Updated the task snapshot timestamp default to clock_timestamp(). The SQL setup was not applied to an existing database in this run.
- Ran `core/.venv/bin/python -m pytest core/test -q`: 370 passed, 28 database cases skipped, 16 dependency warnings. Coverage includes unexpected failures before/after recording, original exception logging, generic frontend responses, HTTP routing, streaming completion, disconnect/transport cleanup, and guard reuse. No credential files were loaded and no dependencies were installed.
- The middleware may forward response headers after the response-owned producer starts. The backend integration assertion now checks required preparation/persistence/completion ordering without assuming a scheduling order between producer startup and outer header forwarding.
- Native PostgreSQL behavior remains outside this run; the skipped cases require --database and TEST_DATABASE_DSN.

## Information contract suite — 2026-11-04

- Added 1,226 Information cases in implementation order: 1,207 unit/architecture cases and 19 integration cases, including 16 opt-in native PostgreSQL cases. The catalog covers 29 SQL functions, nine reusable helpers, and all 28 handlers. Shared verifier, audit, middleware, formatter, and lifespan contracts retain their Server and Chat regressions.
- Added core/test/README.md and information.md with stage commands, all function/file/test mappings, required dependencies, per-step case counts, native database requirements, and explicit scope exclusions. Two catalog checks verify that the map matches the implementation document and references real tests.
- Added --information-step 1–12. Default execution retains Server and Chat plus the two catalog checks; later Information milestones are explicitly deselected. Selected missing implementations fail, never xfail or silently skip. Legacy check_user test bindings follow its planned relocation to users.py without changing runtime code.
- Added 14 Server and Chat cases for remaining branches: non-final message rejection, SSE notices/invalid queue items, cleanup failure preservation, synchronous client cleanup, numeric error statuses, progress replay, and replay cancellation. Replaced the existing timeout test's machine-speed-dependent 30 ms deadline with expiry triggered after observed first text (or immediately for the pre-output case).
- Full current-runtime run with branch coverage: **386 passed, 28 database cases skipped, 1,226 Information cases deselected**, with 16 upstream warnings. All eight existing runtime Python modules reached **100% statement and branch coverage: 399 statements and 120 branches**. The command used --cov-config=core/test/pyproject.toml so test files are excluded. This measures Python control flow, not native SQL correctness.
- The existing Information audit writer's four selected boundary cases passed. A deliberately selected users.check_user case failed with the documented missing-module explanation because utils/db/users.py does not exist yet. No pending Information implementation was fabricated to obtain passing results.
- All **1,640** cases collect successfully when Information step 12 is enabled. Information runtime assertions remain pending implementation, and native database cases were not run. No credential files were loaded, external services called, dependencies installed, runtime files changed, or database schema modified.

## Zoom implementation validation — 2026-11-06

- Implemented the request-logging prerequisite: generated correlation IDs, metadata-only accepted-request logs, direct Messages.user_id ownership, removal of Requests/save_request, all frontend call sites, chat guard/history saves, and account cascades. Existing regressions were updated rather than retaining obsolete Request fixtures.
- Added Credentials schema/index, five caller-owned SQL helpers, direct authorization-code/refresh/profile protocol functions, callback/connect routes, lifespan-owned HTTP client, and internal access checking with ordered shared-group locks. Exact approved OAuth status/JSON classification is implemented; no resource endpoint, webhook, scheduler, dependency, or frontend was added.
- Initial native verification was blocked by an absent dedicated test database. The user explicitly approved creating it using existing TEST_DATABASE_DSN settings. All native tests then used wrapper-owned disposable schemas; every schema was removed. The application connection was never used as a test fallback.
- Verified explicit history conversion against native PostgreSQL: preserved message IDs, payloads, timestamps, ownership, and subsequent sequence allocation; rejected message-bearing non-chat Requests without losing data. With application writers stopped, applied the reviewed conversion, preserving message count/ID bounds, and separately applied the additive Credentials definition. The live schema has eight tables, no Requests, and direct user cascades.
- Focused original offline Zoom contract run: 160 passed. Expanded native Zoom checks: 7 passed, including locks held during refresh, same-group contention and committed replacement reuse, unrelated-group independence/FOR KEY SHARE compatibility, shared deletion before 403, temporary-failure preservation, connection rollback, and actor deletion before persistence.
- Final complete suite, including Server/Chat, Information step 12, Zoom step 6, and native PostgreSQL: **1,845 passed**, no skips/deselections, 16 existing dependency warnings. Coverage: **1,631 runtime statements and 544 branches, all covered (100%)**. Remaining exception branches from the first coverage run were reviewed and exercised through controlled client-configuration, expiration-overflow, and unrelated-foreign-key failures. Python coverage does not establish live provider availability.
- Final command: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin -p pytest_cov --information-step 12 --zoom-step 6 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing.
- Python/shell syntax and diff whitespace checks passed. Both launchers omit access logging. Standard logging initialization makes accepted metadata visible without introducing another formatter.
- Deployed service is active. Trusted HTTPS checks verified both routes, exact encoded app redirect, no-store/no-referrer headers, controlled callback/connect validation, and an existing Information read. Generated callback code/state canaries were absent from service logs; fixed metadata events were visible. No separately active nginx/caddy/apache2 service was found on this direct Granian deployment.
- The user explicitly approved leaving the actual Zoom/iOS Local Test **pending** on 2026-11-06. No live authorization code was exchanged and no real refresh/provider request was made during implementation verification. The manual step requires the iOS ASWebAuthenticationSession/state flow; mocked protocol/native SQL/HTTPS checks do not replace it.
- Existing Python 3.14/Pydantic compatibility and experimental LangChain v3/deprecation warnings remain; tested runtime behavior passes. No credentials/environment-file contents were inspected or displayed, no dependencies installed, and no local workspace files changed. Pre-existing server edits/staging were preserved; no commit was created.

## Marketplace code-only callback validation — 2026-11-06

- User approved a code-only callback branch and server-configured test owner, explicitly selecting Ingenious user 1. ZOOM_TEST_USER_ID has no application default. The deployed setting is supplied by /etc/systemd/system/ingenious.service.d/zoom-marketplace-test.conf; no credential file was edited or inspected.
- Extracted connect_zoom into utils/zoom/zoom.py so POST /zoom/connect and the code-only callback share the exact exchange/profile/locked upsert/shared-update transaction. The callback checks the configured existing user before network calls, commits before empty 204, and does not redirect. A callback containing state keeps the iOS redirect contract. Empty state is rejected rather than falling through; duplicate fields, code/error mixtures, and denial without state remain 422.
- Focused offline Zoom contracts: 204 passed, 8 native cases deselected. Final complete suite with native PostgreSQL and both implementation stages: **1,864 passed**, no skips or deselections, 16 existing dependency warnings. Coverage: **1,650 runtime statements and 554 branches, all covered (100%)**. Native callback integration uses the registered ASGI route, real SQL and shared credential persistence with mocked Zoom HTTP; it verifies committed replacement and preserved first-connection time. Existing rollback, deleted-actor, protocol errors, and refresh locking remain passing regressions. The disposable test schema was removed.
- Activated the systemd setting and restarted the backend. Trusted HTTPS checks passed for the stateful redirect, malformed/ambiguous code-only requests, existing Information API, and safe callback logging with generated code/state canaries absent from journal output. The backend is active; no schema change or live Zoom token exchange was needed for this extension.
- The user can now start a fresh Marketplace Add App Now authorization. A successful code-only connection returns empty HTTP 204 and saves credentials for Ingenious user 1. Every subsequent code-only authorization may replace that same user's Zoom association; this is an intentional shared test account, not per-tester ownership. Actual live Marketplace exchange still requires the user's fresh authorization attempt and has not been claimed as verified here. The earlier iOS Local Test remains pending as approved.
- All changes were made on the server. Local workspace files and pre-existing staging were preserved; no dependencies were installed and no commit was created.

## Live OAuth failure diagnostics — 2026-11-06

A user-reported controlled 502 occurred before any credential was saved for test user 1. Configuration presence and callback URL equality checks passed; an unauthenticated HTTPS request to Zoom /users/me returned 401, establishing current network/TLS reachability only. Existing service logs could not distinguish code exchange from profile lookup. Added fixed operation plus numeric upstream HTTP status logs, and fixed transport diagnostics with exception class only, to exchange_zoom_code and load_zoom_user_id. No codes, tokens, headers, provider bodies, or raw exceptions are logged. Focused token/handler/access tests: 194 passed, including four new safe-diagnostic cases. Diff whitespace checks passed; backend restarted and trusted HTTPS response verified. A fresh user authorization attempt is required to identify the failing upstream stage/status; the cause is not yet established. No previous authorization code was reused and no local files changed.

## Live saved-token verification — 2026-11-06

After the user added the missing user:read:user scope and reauthorized, both code exchange and /users/me returned HTTP 200, and the application database contained access/refresh credentials for Ingenious user 1. The user then authorized live tests of token-dependent backend functions.

- check_zoom_access reused the valid saved access token without any HTTP request or credential change.
- load_zoom_user_id used that saved token against real Zoom /users/me (HTTP 200); the returned identity matched the stored issuer_user_id. No profile or identity value was displayed.
- Two concurrent check_zoom_access calls deliberately supplied the saved token through rejected_access_token to exercise forced refresh. This was a test trigger, not an observed Zoom rejection. Exactly one real refresh_zoom_tokens request returned HTTP 200; both callers returned the same committed replacement.
- The replacement access token, refresh token, and expiration agreed across the one existing shared-identity association. The verified identity and created_at were preserved. No extra user/association was created for this live test.
- Subsequent ordinary reuse and a stale rejected-token check both returned the saved replacement without another HTTP request or refresh.
- The refreshed access token successfully called real Zoom /users/me (HTTP 200), with matching stored identity. Final database readback confirmed the saved credential row remained consistent. The current refreshed pair is committed in the application database.

The live checks used the existing environment loader and native pool/client on the server. Tokens remained in process memory and database bindings and were never printed or logged. No source code, schema, credential file, local file, or service configuration changed. No credential revocation, deletion, fabricated expiration, or meeting/transcript endpoint was exercised. The iOS state/redirect flow remains separately pending as previously approved.

## Runtime documentation cleanup — 2026-11-06

Added module docstrings to all 24 Python runtime files under main.py, handlers/, and utils/. All 101 runtime functions have triple-double-quoted docstrings (100 added; the existing weather-tool description retained). Removed obsolete audit/DEPRECATED comments and comments restating straightforward syntax. Retained or added concise explanations for cancellation ownership, model-progress fallback, SQL latest-state selection, shared refresh locking, creation-time provenance, diagnostic filtering, retry units, and weighted ordering. Documented meaningful state/record shapes and the currently unused candidate_state parameter without changing signatures.

Executable AST comparisons before/after the documentation changes matched after excluding docstrings; syntax and module/function docstring checks passed. Existing offline Server/Chat, Information step 12, and Zoom step 6 regressions: 1,814 passed; 54 native database cases deselected. No native database or live token requests were needed for this documentation-only change. No documentation linter was installed; documentation structure and syntax were checked directly. Runtime behavior, SQL strings, tool description, system prompt, local files, and service state were preserved. Tests/configuration scripts and non-Python files were outside this runtime documentation scope.

### Zoom module relocation — 2026-11-06

- Moved the unchanged module from core/utils/zoom.py to core/utils/zoom/zoom.py, retaining namespace packages without re-exports. Updated handler imports, test imports and logger assertions, and implementation/test documentation.
- Full Information step 12 / Zoom step 6 suite with native PostgreSQL: 1,868 passed; 16 existing dependency warnings. Temporary test schema removed; git diff --check passed.

### Expiration-only Zoom access — 2026-11-06

- Removed the optional rejected_access_token argument and forced-refresh branch at user request. Historical live-test entries above describe the former interface. Refresh now depends only on stored expiration, with the locked re-read still preventing duplicate refreshes. Early rejection of an unexpired access token is an explicit limitation.
- Updated function documentation, implementation/test plans, and removed two tests for the deleted interface. Native PostgreSQL full suite: 1,866 passed, 16 existing dependency warnings; temporary test schema removed.

### Transactional refresh and paired Zoom identity — 2026-11-06

- User approved moving refresh locking/persistence into refresh_zoom_tokens(pool, client, user_id), then requested unconditional refresh after locking. It reads the current locked refresh token, exchanges it, updates all shared credentials, and commits before returning; definite rejection commits shared deletion before 403. Concurrent callers refresh sequentially without a replacement-reuse check. The private _exchange_zoom_refresh_token retains the existing HTTP/error classification.
- check_zoom_access retains the expiry fast path and delegates renewal. Both public access/refresh functions now return a dictionary containing access_token and issuer_user_id. Updated implementation/test plans, protocol tests, result assertions, and native concurrent-refresh tests. The lock observer clears PostgreSQL's activity snapshot on each poll to avoid stale wait-state assertions.
- Final scoped Zoom suite with native PostgreSQL: 219 passed, 1,652 deselected, 14 existing dependency warnings. Focused token/access tests: 153 passed; native lock cases: 6 passed. Syntax and git diff --check passed. Temporary test schemas removed. Service restarted; trusted HTTPS stateful callback returned 302 without exchanging a real code.
- Full regression verification remains incomplete: one run was stopped after stalling with 1,508 passing cases; an attempt excluding three membership cases stalled elsewhere after 769 passing cases. Both were interrupted and their temporary schemas removed. These stalls were outside the Zoom-only run; no full-suite pass is claimed. Earlier historical entries describe superseded function signatures and reuse behavior.

## Manual Zoom meeting implementation and deployment — 2026-11-08

- Implemented the four approved meeting routes in the server checkout: scheduled meeting check/add, one-calendar-month actual-session listing, and manual transcript retrieval/retry/replacement. Preserved OAuth and shared credential refresh behavior. No deprecated webhook, polling, downstream processing, dependency, migration, or frontend was added.
- Added caller-owned meeting SQL helpers and controlled Zoom resource requests with status-only error classification. Registration handles pagination, PMI precedence, one expansion per recurring series, explicit occurrence selection, fresh scheduling/link data, frontend titles, current Executive/Leader authority, and the named pending-number unique index.
- Manual retrieval derives organization ownership from the meeting, verifies the caller's current Zoom host/number/UUID, rechecks authority and processed state under the short organization lock, rejects same-organization UUID reuse, and commits the selected session with transcript pending before summary retrieval. Its independent process-local meeting guard remains held through atomic UTF-8 file replacement and repeated cancellation cleanup. Ready/error writes affect only the selected meeting and preserve summary status, title, schedule, and verified happened state.
- Corrected two prepared test inconsistencies: session-handler assertions now use the generated fixture token, and the association-preservation test explicitly supplies its expected scheduled time instead of inheriting a different module's fixture date. Added checks for state changes before association, repeated cancellation, unavailable recurring occurrences, malformed provider successes, decimal-string meeting numbers, timezone-aware timestamps, and calendar-month/year boundaries.
- Final complete Server/Chat, Information step 12, Zoom step 12, and native PostgreSQL suite: **2,097 passed**, no failures, skips, or deselections; 16 existing dependency warnings. Combined statement/branch coverage: **99%**, with 1,965 runtime statements (one uncovered) and 670 branches. Coverage is measured against implemented runtime; it does not establish live Zoom availability. The wrapper-owned temporary schema was removed.
- Final command: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin -p pytest_cov --information-step 12 --zoom-step 12 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing. Python syntax and git diff --check also passed.
- The live database initially retained the old globally unique, nonnullable meeting UUID and lacked registration columns/index. The user explicitly approved reconstruction and activation. Stopped the service and ran the existing delete_db.sh/create_db.sh/start.sh workflow successfully. Verified nullable/nonunique UUID, required api_meeting_id, nullable zoom_occurrence_id, and meetings_pending_org_zoom_number_unique. The development user and organization are seeded as ID 1; prior application records and saved Zoom credentials were removed. The dedicated test database is distinct and was not reset.
- The systemd backend is active. Trusted public HTTPS checks verified the four route registrations, absence of deprecated webhook routes, controlled argument/missing-meeting errors, expected authorization-required 403 after credential removal, repeated transcript-failure guard cleanup, seeded organization read, and exact stateful OAuth redirect/privacy headers. Generated callback code/state canaries were absent from journal output while fixed callback metadata was present. External system curl and Ubuntu Python both verified TLS; the local framework Python's default CA store could not verify the issuer, which is a local tooling trust-store limitation.
- Live Zoom registration/session/summary retrieval remains **unverified**. Reauthorize after reset with user:read:user, meeting:read:list_meetings, meeting:read:meeting, meeting:read:list_past_instances, meeting:read:past_meeting, and meeting:read:summary. The summary source additionally requires an eligible licensed host with AI Companion summarization actually enabled/started. Automated provider tests use mocked HTTP and generated canaries, not real grants or summaries.
- Existing Python 3.14/Pydantic compatibility, deprecated asyncio detection, and experimental LangChain streaming warnings remain. No dependency installation, credential-file inspection, secret output, or Git commit occurred. Pre-existing server edits and staging were preserved; the local workspace source was not changed.

### Live reconnection and meeting-scope verification — 2026-11-08

- Following the user's reconnection, verified the saved user-1 credential and its identity against live Zoom /users/me (HTTP 200). Scheduled meeting listing succeeded (HTTP 200), returning three entries. Live past-instance listing and session-detail verification succeeded for the available meeting numbers; three host/number-matching sessions were found across them. No local meeting registrations existed.
- Registration candidate expansion failed because Zoom's meeting-detail endpoint returned HTTP 400 and explicitly reported that the grant lacks meeting:read:meeting. Summary reads for verified sessions returned HTTP 400 and explicitly reported missing meeting:read:summary. Only fixed outcomes, HTTP statuses, known scope names, and absence flags were printed; no provider message, response body, credential, identity, meeting title, UUID, or summary content was displayed.
- These resource HTTP 400 responses correctly remain controlled step-specific 502 outcomes under the approved status-only runtime mapping. Runtime behavior was not changed to inspect provider codes/messages, refresh/retry rejected resource calls, or hide a required recurring expansion failure. The user must add the two scopes to the Zoom application and authorize again before registration and summary retrieval can be verified end to end.
- The checks were read-only for meetings and transcript storage. No session was selected/associated, no transcript file was created/replaced, and no database reconstruction, dependency change, service restart, or runtime edit occurred. Summary availability/content and the complete live registration-to-transcript workflow remain unverified until the grant is corrected.

- After the user reported adding the scopes, repeated live checks still found the saved grant missing meeting:read:meeting and meeting:read:summary (Zoom HTTP 400, controlled backend 502). Scheduled/past-session lookup remained successful. A fresh authorization after saving the scope changes is still required; no runtime, credentials, meeting associations, or transcript files were manually changed.

### Live corrected-grant verification — 2026-11-08

- After the user's fresh authorization, the previously rejected meeting-detail expansion succeeded (HTTP 200). All six eligible future recurring occurrences passed direct occurrence-specific registration verification, including fresh host/number/ID/time/link validation. The other two scheduled invitation numbers had no eligible future candidates.
- Live past-instance and past-session lookups succeeded, returning three verified sessions across the available numbers. Summary requests returned HTTP 404 for two sessions, correctly mapped to 422 Zoom summary is unavailable. The third session's summary returned HTTP 200, matched the verified actual UUID, and supplied nonblank string summary_content satisfying the Markdown transcript contract. No missing-scope failure remains in these tested calls.
- These checks used the production helpers and real Zoom responses. No credentials, provider response, summary content, meeting titles, or session identifiers were displayed. No meeting selection/association, local registration, transcript file replacement, code change, or service restart occurred. Successful live summary retrieval is now verified; a complete live HTTP registration/selection/file-publication workflow still requires a user-selected meeting and session. Existing native integration tests cover that composed workflow using mocked provider HTTP.

## Manual summary extraction and meeting-reader implementation — 2026-11-08

- Read the server's current implementation/design documents and Server/Chat, Information, Zoom, and new summary test plans. Implemented exactly five production functions: handle_generate_meeting_summary, run_summary_agent, summary_submission, insert_meeting_snapshot, and set_meeting_summary_status. Extended build_agent with caller-selected prompt/tools while preserving chat defaults. No dependency, table, migration, guard, queue, automatic processing, or task matching was added.
- The manual endpoint derives organization/authority from its meeting and rejects processed or unready sources before generation. A missing/unreadable ready source marks only transcript error. The standalone runner receives the literal full transcript, actual UTC start time, meeting ID, and roster names/IDs with the approved prompt verbatim and only the native submission tool. Model execution holds no database connection, chat guard, chat history, Messages persistence, frontend stream, or Zoom token/call.
- The handler validates the requested temporary file, required fields/types/dates, and all IDs against the reloaded roster. Any invalid organization ID fails the entire extraction. Executives-only proposals with any Member assignee are individually skipped; other proposals become new incomplete tasks with inherited visibility. One transaction owns all task/history inserts, final four-field JSON saving, and ready status. Histories use meeting_id with editor NULL and database-generated metadata. Failure rolls back task/history writes and attempts summary error separately. Cleanup targets only the requested temporary path and cannot undo a committed success.
- Repaired meeting reads: removed the old filter_not_applied diagnostics function/call, diagnostic task lookups, error_reason, string-only mentioned people, and per-task assignee-name reads. The existing latest-task SQL query now projects ordered, distinct current assignee person objects while retaining missing/deleted IDs. Final artifacts retain generation-time names for mentioned people and visibility-skipped tasks, stable task-name ordering, partial-field tolerance, and unchanged current access/count rules. Existing comments from removed logic remain marked DEPRECATED.
- Baseline before runtime edits: native full regression through Information 12 / Zoom 12 passed 2,058 cases, with 187 later-stage cases deselected. New focused cases initially identified escaped source formatting and a native dependency cancellation defect. Literal source formatting was corrected.
- The installed LangChain BaseChatModel.agenerate mishandles a provider-originated CancelledError: it collects BaseException results but later excludes only Exception when reading res.generations, yielding AttributeError. No dependency source or runtime workaround was added. Updated the scripted-provider fixture to exercise cancellation of the owning request instead. Native graph execution, client cleanup, handler cancellation/rollback, and requested-file cleanup then passed. This dependency limitation remains distinct from supported caller cancellation and is not claimed fixed.
- Full Server/Chat + Information 12 + Zoom/summary 17 regression with native PostgreSQL: **2,245 passed**, no failures, skips, or deselections; 16 existing dependency warnings. Command: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin -p pytest_cov --information-step 12 --zoom-step 17 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing. The wrapper-owned test schema was removed.
- Coverage review added six meaningful cases for missing source configuration, absent status targets, and cleanup failure preserving committed success/original failure. The summary-handler file then passed **78 cases**, including those six, using pytest_cov with --cov-append. Combined coverage is **100% statement/branch coverage for every runtime module changed in this task** and **99% overall** (2,140 runtime statements and 742 branches; one uncovered statement and two partial branches remain in unchanged Zoom code). The complete regression count above precedes the six added cases; no second full-suite pass is implied.
- Updated implementation, API, README, and test status documentation. Python syntax and git diff --check passed. Restarted ingenious.service successfully; it is active. No application or test database reconstruction was performed; existing application data and Zoom connections were preserved. Native tests used only dedicated TEST_DATABASE_DSN and disposable schemas.
- Trusted HTTPS smoke checks passed for all 36 application routes, explicit POST /meetings/summary with 204 success contract, 422 argument/missing-meeting responses before model execution, GET method rejection, and the existing meeting list/seeded user. External system curl also verified HTTPS 200. There are currently no registered application meetings, so no production generation or file publication was triggered. Native integration tests exercised the complete real ASGI/parser/agent/tool/files/PostgreSQL/read workflow with scripted provider output, including rollback/retry and current-versus-stored names.
- No live LLM call or extraction-quality claim was made. No credential-file contents, resolved secrets, source transcript, provider response, roster, or submission contents were logged or displayed. Existing Python 3.14/Pydantic, asyncio deprecation, and experimental LangChain streaming warnings remain. Existing server edits/staging were preserved; no Git commit was created, and local workspace source was not changed.

### User-requested live extraction preview — 2026-11-08

- Located the one available Zoom-generated summary through user 1's current connection, with verified host/number/session details. There was no unique internal meeting registration, so the preview supplied meeting_id 0 and the current organization roster. Ran the production run_summary_agent with its configured runners, unchanged approved prompt, and native summary_submission tool against the full live source.
- Isolated the submission path in a process-local temporary core root; no application source, meeting/task/history rows, production summary/transcript files, or service configuration changed. The requested extraction JSON was returned to the user as an artifact. Native tool execution/model completion and structural/date/member checks succeeded; 11 proposed tasks were produced. This verifies live extraction execution, not production task persistence or semantic correctness.
- Semantic inspection identified inconsistent inferred weekday/date pairs in the unchanged model output. Calendar dates were valid ISO values but did not match the weekdays the model itself described. The preview was not saved as tasks, and no deterministic date-correction rule or new validation requirement was added. The result was shown unchanged with this quality limitation stated. No source transcript, provider response, prompt, roster, credentials, or extraction contents were added to application logs or this validation record.

## Required timezone and grouped-task prompt revision — 2026-11-08

- Read the updated server implementation/design documents and revised summary test plan. Changed only the two required runtime files: core/handlers/meetings.py and core/utils/harness/summary.py. Preserved the user's pre-existing documentation/test edits. Added two invalid-timezone cases to the prepared handler matrix to exercise ZoneInfo's ValueError boundary as well as unknown-name errors. No new production function, dependency, schema, guard, setting, or task field was introduced.
- POST /meetings/summary now requires args.timezone as a nonblank valid named zone. Missing, wrong-type, blank, unknown, raw-offset, and invalid relative/absolute names return controlled 422 before meeting lookup, model execution, or file/status/task mutations. There is no default timezone. The handler uses ZoneInfo to convert stored aware actual_time at the meeting instant and passes its Python date to the runner. Runner context now contains meeting_date as YYYY-MM-DD rather than a UTC timestamp. Frontend meeting_date overrides remain ignored; stored start instants and shared PostgreSQL date values are unchanged.
- Replaced SUMMARY_PROMPT with the revised approved prompt verbatim. It requests broad short topics, accepted decisions, relevant commitments grouped by shared outcome, concrete actions and action-specific owner/deadline text in to_dos, combined matched responsible IDs, and only an explicit overall group deadline. It excludes incidental suggestions and keeps independently scheduled follow-up meetings separate. No deterministic regrouping or model deadline-arithmetic guarantee was added. Existing whole-group executives-only visibility skipping, transaction/error behavior, file formats, cleanup, and model/client lifetime remain intact.
- Focused revised agent/handler/route tests: **125 passed**. Final full Server/Chat, Information 12, Zoom/summary 17 regression with native PostgreSQL: **2,284 passed**, no failures, skips, or deselections; 16 existing dependency warnings. The wrapper-owned test schema was removed. Full command: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin -p pytest_cov --information-step 12 --zoom-step 17 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing.
- Tests verify UTC/local previous/next-day and year boundaries, historical winter/summer timezone offsets, required-timezone/no-mutation errors, ignored scheduled time/frontend date overrides, date-only native model context, exact approved prompt, grouped actions/combined assignments, whole-group visibility skips, and unchanged date/history/source storage. Existing rollback, retries, permissions, cancellation, chat, and Zoom cases remain passing.
- Coverage: **100% statements and branches in both changed runtime modules**; **99% overall**, with 2,148 runtime statements and 744 branches. The one uncovered statement and two partial branches remain in unchanged Zoom code. Python syntax and git diff --check passed. Updated documentation status without changing the approved behavior or historical validation entries.
- Restarted ingenious.service successfully; it is active. Trusted HTTPS smoke checks passed for required/malformed/unknown/raw-offset/invalid timezone rejection, valid UTC/America/Detroit reaching normal meeting lookup, method restriction, and an existing Information read. A generated invalid-timezone canary was absent from journal logs while safe operation metadata was present. External system curl verified HTTPS 200.
- No database reconstruction, application task generation, production artifact replacement, live model/Zoom request, credential-file inspection, secret output, dependency installation, Git commit, or Git push was performed. Existing application data/connections were preserved. Grouping tests use scripted native model output and do not claim a live model's semantic grouping or deadline arithmetic has been revalidated. Existing dependency warnings and the previously documented provider-self-cancellation limitation remain unchanged.

### User-requested two-person live extraction preview — 2026-11-08

- Reran the available user-1 Zoom summary through the production extraction runner with the user's explicit test roster: ID 1 Ben Rao and ID 2 Jack Taylor. The roster was supplied only to this preview process; no application users or organization memberships were inserted or modified. Used America/Detroit and the derived meeting date 2026-11-07 with the revised approved prompt and native submission tool.
- Isolated native tool files under a process-local temporary core root and used preview-only meeting_id 0 because there was no unique internal registration. Model/tool execution and structural, member-ID, and ISO-date checks succeeded. Returned the unchanged extraction JSON to the user as a separate artifact; seven task groups were proposed, with assignments referencing the supplied IDs.
- Semantic review found remaining prompt-compliance failures: repeated commitments across groups, retained incidental future-interest work, no distinct follow-up-meeting task, and an inferred overall deadline whose weekday conflicts with the model's own description. Backend local-date conversion was correct; these live model judgments are not established by the deterministic wiring/persistence tests. No silent correction, extra model retry, prompt edit, task creation, production artifact replacement, service restart, or source-code change was performed. Source text, raw provider responses, prompts, roster contents, credentials, and extraction contents were not added to application logs or this validation record beyond the explicit test roster requested by the user.

### Unchanged two-person live preview retry — 2026-11-08

- At the user's request, repeated the same production extraction preview with the two-person test roster and America/Detroit meeting date 2026-11-07. Used the current unchanged prompt, configured runner selection, and isolated temporary submission files. Model/tool execution and structural/member-ID/ISO-date checks completed; seven task groups were returned as a separate unchanged JSON artifact.
- The retry excluded the previously retained incidental future-interest item and represented the follow-up meeting separately. Remaining semantic failures include incorrect weekday/date pairs, incomplete adherence to the requested broader grouping, and assignment of work attributed to an unmatched source name to a supplied user ID without an explicit alias mapping. These are model-output quality issues; no correction or further retry was performed automatically.
- No production users, meetings, task/history rows, summary/transcript files, application source, prompt, or service state changed. Requested extraction contents were returned only in the user artifact, without raw source, credentials, prompt, or provider response in application logs.

- A further user-requested unchanged two-person preview returned six task groups. Structural/member-ID/date-format checks passed, but semantic failures remained: the incidental future-interest item returned, the agreed demo-video deliverable was omitted, grouping differed from the agreed broader outcomes, and both weekday-labelled deadlines had inconsistent calendar dates. Returned the unchanged JSON artifact without creating tasks or modifying production users/artifacts, application code, prompt, or service state.


## 2026-11-09: two-pass summary implementation

Focused runner contracts: 14 passed. Focused native summary integration contracts: final run 26 passed; an initial run had four fixture failures because timezone assertions inspected the grouping call rather than extraction. The fixture now retains both model inputs. Native checks used only a temporary schema in the dedicated test database; the schema was removed. No live model provider was called, no application database was reset, and no service restart was performed. These checks verify pipeline/SQL/file behavior with scripted model output, not real model extraction quality.

## 2026-11-09: text handoff between summary passes

Focused runner tests: 12 passed. Plain text and fenced text reach grouping unchanged; empty and whitespace-only results stop before grouping. Client cleanup and second-pass failures remain covered. No live model call, application database change, or service restart.

## 2026-11-09: restored one-pass workflow

Restored the saved one-pass runner with prompt revision 2, recorded as the best partial one-pass trial. Removed the intermediate extraction/grouping implementation and tests. Preserved timezone inputs, final schema, storage, and unrelated changes. Earlier trial records are historical, not the current workflow.

Restoration checks: 18 focused runner tests and 26 native summary integration tests passed. Native checks used a temporary dedicated-test schema, removed afterward. No live model calls, application database reset, or service restart.

## Local review alignment — 2026-11-10

- Updated implementation catalogs and test plans for user-ID session locking, standalone account parsing/logout, effective member roles, task summary/full-snapshot separation, meeting summary classification, separate single-meeting loading, and reconnect timestamps.
- Removed tests of the deleted one-time request-history conversion script. Historical validation entries above remain unchanged.
- Full offline command: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step=12 --zoom-step=17 --tb=short --show-capture=no -q`: 2,428 passed, 112 skipped, 16 dependency warnings.
- Follow-up changed-contract/catalog run: 202 passed, one strict expected failure, 14 dependency warnings. The expected failure documents account deletion reading state.guards although startup defines state.chat_guards; the runtime fix awaits explicit authorization.
- The configured native test database was unreachable (OperationalError). Native test cases were repaired and parsed, but actual PostgreSQL semantics and integration remain unverified in this run.
- Modified only local documentation and tests. No runtime code, server, Git commits, dependencies, or databases were changed.

## Reviewed Zoom and information revisions — 2026-11-10

- Updated callers to load_zoom_registration. Added settings.use_pmi rejection only, with no top-level PMI checks. Missing meetings/occurrences and invalid selections now use controlled 422 responses; provider/malformed failures keep 502.
- Aligned tests and documentation with direct scheduled-meeting lookup, removal of api_meeting_id, the previous-month-start session window, full fresh snapshot rows, distributed require helpers, and three-field skipped-task entries.
- Repaired native tests for single-dictionary meeting reads, reconnect timestamps, and the current meeting schema. These cases were not executed against PostgreSQL in this run.
- Full offline suite with Information step 12 and Zoom step 17: 2,447 passed, 112 skipped, 16 dependency warnings. Follow-up current catalog, OAuth, and Zoom protocol checks: 223 passed.
- The local TEST_DATABASE_DSN connection remains unavailable (OperationalError); no server, schema, or deployment was changed.
- The previously pending account-deletion guard reference was already fixed with explicit approval; its expected-failure marker and legacy alias are removed.
