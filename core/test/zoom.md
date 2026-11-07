# Zoom connection contract tests

These tests verify the implemented Zoom connection/access contract. Missing selected modules/functions fail explicitly; no expected failures or implementation skips disguise absent behavior. Default test runs deselect Zoom cases, matching the existing Information-stage approach.

## Stages

| --zoom-step | Contracts selected through this step |
| --- | --- |
| 1 | Credentials schema, shared external identities, direct user cascade (native PostgreSQL) |
| 2 | Credential SQL ownership, group lock ordering and FOR NO KEY UPDATE, upsert/shared update/deletion |
| 3 | parse_api_request: local correlation ID, metadata-only logging, no Requests insert or JSONB-audit requirement |
| 4 | exchange_zoom_code, _exchange_zoom_refresh_token, load_zoom_user_id: HTTP forms, authentication, expiry, controlled errors and cancellation |
| 5 | Callback redirects and validation; connection writes/upstream failure/rollback |
| 6 | One-minute access boundary, explicit transactional refresh, committed shared deletion, current locked refresh-token use, native lock contention |

Implementation contracts: credentials have user_id, issuer, issuer_user_id, access_token, refresh_token, access_token_expires_at, created_at. Primary key is (user_id, issuer); multiple users may share an issuer identity. Refresh locks all existing matching rows in user_id order with FOR NO KEY UPDATE, holds the transaction across the refresh call, and commits shared replacement or deletion before returning. Initial connection/reconnection races are an accepted MVP limitation.

The two HTTP protocol functions are exchange_zoom_code(client, code) and private _exchange_zoom_refresh_token(client, refresh_token). Public refresh_zoom_tokens(pool, client, user_id) reads and locks shared credentials, performs the refresh, commits replacement or deletion, and returns a dictionary containing access_token and issuer_user_id or raises 403. Environment settings are ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, ZOOM_REDIRECT_URL. OAuth callback is GET /oauth/zoom/callback and redirects to ingenious://oauth/zoom/callback. POST /zoom/connect receives user_id and args.code; it calls exchange, identity lookup, group lock, actor upsert, and shared update. Connection writes own a database transaction; refresh holds its transaction across the HTTP exchange. All database helpers accept a caller-owned connection.

check_zoom_access(pool, client, user_id) returns a dictionary containing access_token and issuer_user_id internally, on both reuse and refresh paths. Expiration at or below one minute delegates to refresh. Future resource callers return 403 with detail Zoom authorization required. directly after explicit invalid/expired access-token rejection; they do not refresh again or retry that resource request. Direct calls to refresh_zoom_tokens still always perform the exchange, even before expiration or after another caller refreshed. Waiting callers use the latest refresh token read under the lock. Definite refresh rejection commits shared deletion, then raises 403. Other upstream failures preserve rows.

Future resource-handler verification must cover the [recommended workflow](../implementation/zoom.md#recommended-workflow-for-future-zoom-resource-apis): obtain the paired access/identity result first, make the resource request outside the credential transaction, and return the exact authorization-required 403 for explicit token rejection without another refresh, retry, or credential deletion. Distinguish token rejection from permission/scope/rate-limit/server failures. Verify that reauthorization exchanges and verifies before locking, commits replacement before success, and releases locks on every exit. These are future checks, not implemented resource tests or a claim of passing coverage.

parse_api_request replaces Requests audit persistence; original args remain in memory and never enter logs. Generated canaries replace all OAuth credentials in these tests. No live Zoom or model requests are permitted. Source-file pattern tests are not used as evidence of native database semantics.

## Approved OAuth error classification

The exact matching contract is in [the Zoom implementation plan](../implementation/zoom.md#oauth-token-error-classification). Tests classify by operation, upstream HTTP status, and case-sensitive top-level JSON fields, never HTTP status alone.

| Match | Code exchange | Refresh |
| --- | --- | --- |
| 400 with error=invalid_grant | 422 | None, then committed shared deletion and 403 |
| 401 with error=invalid_request and reason exactly Invalid Token! | 502 | None, then committed shared deletion and 403 |
| 400/401 with invalid_client, unauthorized_client, unsupported_grant_type, or invalid_scope | 500, preserve | 500, preserve |
| Other 400/401 with error=invalid_request | 500, preserve | 500, preserve |
| Unmatched response, numeric-only error, malformed response | 502, preserve | 502, preserve |
| Timeout / other transport failure | 504 / 502, preserve | Same |

test_zoom_tokens.py covers accepted matches, wrong statuses, exact-reason/case requirements, all configuration errors, unknown/malformed responses, and numeric-only errors including 4711 and 4737. The latter do not authorize deletion even when their prose suggests invalid tokens. No raw provider descriptions enter logs or frontend explanations. test_zoom_access.py composes the real refresh protocol function with the access-check function and database boundaries to verify committed shared deletion only for accepted rejections and preservation on configuration/unknown failures.

The request-logging prerequisite is implemented across schema, parser, handlers, message ownership, account deletion, and regressions. Historical validation results below remain unchanged.

## Run

From the repository root using the existing environment:

- Collect all Zoom contracts: core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_zoom_*.py --zoom-step 6 --collect-only -q
- Offline Zoom contracts: core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_zoom_*.py --zoom-step 6 -m "not database" -q
- Native Zoom cases: source core/bin/source.sh, then python core/test/run_database.py --zoom-step 6 -m "zoom and database"
- Existing regression suite: core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test -q

Native cases only use TEST_DATABASE_DSN and require the disposable integration_check_ schema created by run_database.py. They never initialize a database, alter the application database, or fall back to DATABASE_DSN. The schema and helpers are implemented, and existing regressions now verify logging-only requests and direct message ownership.

Current coverage deliberately excludes webhook runtime, future resource request retry implementations, iOS state validation, token revocation APIs, and concurrent initial connection guarantees. Implementation-stage checks cover HTTP resource lifetime, route registration, existing-history conversion, and direct Messages ownership. This suite is a focused contract set, not a claim of complete branch coverage.

On the development e2-micro VM, avoid collecting unrelated suites for Zoom-only work. Prefix the command with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 and add -p pytest_asyncio.plugin after pytest to load only the required async plugin. The installed coverage plugin is not needed for collection or these contract runs.

## Validation — 2026-11-05

- Syntax checks passed for the six test modules, shared support, and changed conftest.
- Focused collection: 88 tests collected successfully.
- Focused offline contracts: 85 failed, 3 native database cases deselected. Zoom runtime modules and parse_api_request are not implemented; this is a red contract baseline, not implementation validation.
- Existing SQL regression subset through Information step 3: 132 passed; all 88 Zoom cases deselected by default. The complete existing regression suite was not run.
- Native PostgreSQL tests were not run; their schema/helpers are still pending. No credential files were loaded, no dependencies installed, and no live Zoom requests made.

## Validation — 2026-11-06

- Approved OAuth status/JSON classification documented; stale save_request reuse instruction removed from the Zoom plan.
- Changed Python syntax, document links, whitespace, and stale-reference checks passed.
- Focused collection: 163 cases collected successfully.
- Focused offline run: 160 failed, 3 native cases deselected. Runtime Zoom modules and parse_api_request remain unimplemented; this is the updated red contract baseline, not a passing behavioral result.
- Added exact status/error/reason matching and composed refresh/access checks for shared deletion versus preservation, including numeric-only 4711/4737 fallbacks.
- Native database tests and the complete existing regression suite were not run for this documentation/test-only update. No runtime/schema/configuration files or local workspace files changed.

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

## Marketplace callback extension — 2026-11-06

The user approved code-only callbacks using server-only ZOOM_TEST_USER_ID, explicitly configured as 1 on this deployment. Stateful callbacks retain their iOS contract; missing state is now an intentional test branch. Empty state, duplicate protocol fields, mixtures, and denial without state remain invalid. Unit cases verify configured-user selection, no frontend-selected owner, missing/invalid configuration, unknown user before exchange, controlled failures/cancellation, and no code leakage. Native cases verify real shared-token persistence and created_at preservation through the callback, with mocked Zoom HTTP. Both entry points reuse connect_zoom; the existing rollback/deleted-actor/helper error cases remain regressions.

## Marketplace code-only callback validation — 2026-11-06

- User approved a code-only callback branch and server-configured test owner, explicitly selecting Ingenious user 1. ZOOM_TEST_USER_ID has no application default. The deployed setting is supplied by /etc/systemd/system/ingenious.service.d/zoom-marketplace-test.conf; no credential file was edited or inspected.
- Extracted connect_zoom into utils/zoom/zoom.py so POST /zoom/connect and the code-only callback share the exact exchange/profile/locked upsert/shared-update transaction. The callback checks the configured existing user before network calls, commits before empty 204, and does not redirect. A callback containing state keeps the iOS redirect contract. Empty state is rejected rather than falling through; duplicate fields, code/error mixtures, and denial without state remain 422.
- Focused offline Zoom contracts: 204 passed, 8 native cases deselected. Final complete suite with native PostgreSQL and both implementation stages: **1,864 passed**, no skips or deselections, 16 existing dependency warnings. Coverage: **1,650 runtime statements and 554 branches, all covered (100%)**. Native callback integration uses the registered ASGI route, real SQL and shared credential persistence with mocked Zoom HTTP; it verifies committed replacement and preserved first-connection time. Existing rollback, deleted-actor, protocol errors, and refresh locking remain passing regressions. The disposable test schema was removed.
- Activated the systemd setting and restarted the backend. Trusted HTTPS checks passed for the stateful redirect, malformed/ambiguous code-only requests, existing Information API, and safe callback logging with generated code/state canaries absent from journal output. The backend is active; no schema change or live Zoom token exchange was needed for this extension.
- The user can now start a fresh Marketplace Add App Now authorization. A successful code-only connection returns empty HTTP 204 and saves credentials for Ingenious user 1. Every subsequent code-only authorization may replace that same user's Zoom association; this is an intentional shared test account, not per-tester ownership. Actual live Marketplace exchange still requires the user's fresh authorization attempt and has not been claimed as verified here. The earlier iOS Local Test remains pending as approved.
- All changes were made on the server. Local workspace files and pre-existing staging were preserved; no dependencies were installed and no commit was created.

## Live OAuth failure diagnostics — 2026-11-06

A user-reported controlled 502 occurred before any credential was saved for test user 1. Configuration presence and callback URL equality checks passed; an unauthenticated HTTPS request to Zoom /users/me returned 401, establishing current network/TLS reachability only. Existing service logs could not distinguish code exchange from profile lookup. Added fixed operation plus numeric upstream HTTP status logs, and fixed transport diagnostics with exception class only, to exchange_zoom_code and load_zoom_user_id. No codes, tokens, headers, provider bodies, or raw exceptions are logged. Focused token/handler/access tests: 194 passed, including four new safe-diagnostic cases. Diff whitespace checks passed; backend restarted and trusted HTTPS response verified. A fresh user authorization attempt is required to identify the failing upstream stage/status; the cause is not yet established. No previous authorization code was reused and no local files changed.
