# Zoom unit and integration tests

Connection/access, the fresh meeting schema, registration, actual-session listing, manual transcript retrieval, and the meeting guard are implemented. Contracts through step 12 cover implemented behavior; stages 14–17 add prepared, unimplemented manual extraction/read contracts. Native cases require the dedicated test database. This revision prepares tests and updates stale tests without executing or collecting them.

## Stages matching the implementation plan

The --zoom-step option is cumulative; its default remains 0. The numbers match the implementation-order table in [the Zoom plan](../implementation/zoom.md#implementation-order-and-verification).

| Step | Current implementation | Unit and integration contracts |
| --- | --- | --- |
| 1 | Implemented | Credential columns, shared identities, user cascade in native PostgreSQL |
| 2 | Implemented | Five caller-owned credential SQL helpers; shared updates and deletion; ordered FOR NO KEY UPDATE locking |
| 3 | Implemented | Metadata-only parsing, original in-memory args, generated correlation IDs, no Requests persistence |
| 4 | Implemented | Code exchange, refresh exchange, profile lookup, exact OAuth classification, HTTP lifetime and controlled failures |
| 5 | Implemented | Stateful iOS callback, code-only Marketplace callback, connection transaction, explicit ASGI routes |
| 6 | Implemented | One-minute access boundary, direct refresh, current locked refresh token, commit-before-403, rollback and cancellation |
| 7 | Documentation/development checkpoint | No new runtime function or automatic live-provider test; retain the existing connection checks |
| 8 | Fresh schema implemented; live reconstruction is explicit maintenance | Nullable actual UUID, required API meeting ID, nullable occurrence ID, one pending organization/Zoom-number pair, completed-number reuse, cross-organization UUID reuse |
| 9 | Implemented | Registration SQL and providers, direct non-PMI meeting lookup, selected recurring occurrences, check/add validation, organization authority and duplicate registration |
| 10 | Implemented | Actual-session details and listing, UUID encoding, window beginning on the first day of the previous month, host filtering, sessions route |
| 11 | Implemented | Association SQL, summary request, manual verification/admission, processed-meeting rejection, same-organization UUID rejection and short organization-lock serialization |
| 12 | Implemented | Transcript status SQL, guarded file replacement, status/error transactions, retries, cancellation and complete native ASGI workflows |
| 14 | Planned | Configurable model prompt/tools, standalone runner, native submission schema/file, full inputs, exact prompt, native tool errors, repeated overwrite, startup fallback and resource cleanup |
| 15 | Planned | Meeting-source snapshot and summary-status SQL, affected rows, date/string-array storage, native transaction rollback |
| 16 | Planned | Manual extraction handler/route, current authority/source status, result/member validation, visibility skips, final JSON, atomic task/history/status writes, failure/retry and requested-temp cleanup |
| 17 | Planned | Four-field summary reader, stored people/skipped-task names, no error_reason, latest created-task assignee names in the existing query |

Steps 13 and 18 in the implementation document are documentation maintenance, not runtime test stages. Select through step 12 for implemented Zoom behavior and through step 17 for planned extraction contracts. Revised Information reader cases also require --information-step 12. The complete five-function and changed-function map is in [summary.md](summary.md). Missing selected implementations fail; collection alone does not establish coverage.

## Function and branch map

| Functions | Unit coverage | Integration coverage |
| --- | --- | --- |
| load_credential, lock_issuer_credentials, upsert_credential, update_issuer_credentials, delete_issuer_credentials | test_zoom_sql.py: parameters, native results, caller ownership, empty/missing rows, SQL failures | test_zoom_postgres.py: shared identities, first-connection timestamps, cascades, locking, commit and rollback |
| parse_api_request | test_zoom_request_logging.py: correlation IDs, safe metadata, original args, malformed JSON | test_zoom_handlers.py and native callback cases: real parser and ASGI route; no audit insertion |
| exchange_zoom_code, _exchange_zoom_refresh_token, load_zoom_user_id | test_zoom_tokens.py: successful protocol, expiry, malformed responses, exact status/error matches, configuration, cancellation, safe diagnostics | test_zoom_handlers.py and test_zoom_postgres.py: composed connection/refresh with real SQL and mocked HTTP |
| check_zoom_access, refresh_zoom_tokens, connect_zoom | test_zoom_access.py and test_zoom_handlers.py: reuse/refresh boundaries, missing and vanished rows, shared deletion, failures and transaction order | test_zoom_postgres.py: native contention, committed replacement/deletion, rollback and callback persistence |
| handle_zoom_callback, handle_connect_zoom | test_zoom_handlers.py: success, denial, encoding, ambiguous query fields, code-only configuration, unknown users and controlled errors | Registered ASGI routes, real parser/protocol/SQL boundaries, safe logs, native Marketplace connection |
| load_zoom_meeting, insert_zoom_meeting | test_zoom_meeting_sql.py: results, parameters, missing rows, caller ownership, exceptions and cancellation | test_zoom_meeting_postgres.py: complete registration round trip and native pending uniqueness |
| load_zoom_meeting_candidates | test_zoom_meeting_protocol.py: single direct lookup, connected host/number checks, settings.use_pmi rejection, recurring available occurrences, future filtering, and malformed responses | test_zoom_meeting_integration.py: real check handler and mocked provider |
| load_zoom_registration | test_zoom_meeting_protocol.py: direct non-PMI lookup, occurrence query without echoed identifiers, ID/host mismatch, unavailable/past/unscheduled selection and required occurrence | Native add workflow preserves frontend title and fresh schedule/link |
| handle_check_zoom_meeting, handle_add_zoom_meeting | test_zoom_meeting_handlers.py: input types/ranges, candidates, current roles, demotion before write, named duplicate versus unrelated constraint failure | Real ASGI/parser/provider/SQL registration and explicit route registration |
| load_zoom_past_session, load_zoom_past_sessions | test_zoom_meeting_protocol.py: normal/double UUID encoding, required fields, UTC previous-month start including January/year rollover and leap years, filtering before details, host filtering, empty and failed detail response | Native manual listing uses the stored number and connected caller identity |
| handle_zoom_meeting_sessions | test_zoom_meeting_handlers.py: internal ID, derived organization, current Executive/Leader authority, missing meeting, empty list and no writes | Native authority checks include nonmembers, ordinary members and executives |
| associate_zoom_meeting_session | test_zoom_meeting_sql.py: conflict before update, affected rows, caller transaction and failures | test_zoom_meeting_postgres.py: all transcript statuses, self retry, cross-organization reuse, missing row, pending reset and competing organization-locked claims |
| load_zoom_meeting_summary | test_zoom_meeting_protocol.py: UUID encoding, returned identity, original content, absent/blank content passed to handler, error mapping | Native transcript workflow retrieves by the verified actual UUID |
| set_zoom_transcript_status | test_zoom_meeting_sql.py: ready/error, affected counts, caller ownership and SQL failures | Native selected-ID update and transaction rollback; final status in complete retrieval |
| handle_zoom_meeting_transcript | test_zoom_meeting_handlers.py: admission, guard ownership, UUID/host/number verification, duplicate and processed rejection, committed pending association, second access check, all eligible retry states, original file content, missing content, provider/file/status/commit failures, error-recording failure, permission loss, cancellation and core-relative paths | test_zoom_meeting_integration.py: registration through ready, self retry, same-organization rejection, cross-organization copies, missing-summary error then retry, processed preservation, resource 401 without refresh/deletion |
| lifespan and explicit meeting routes | test_zoom_meeting_routes.py plus existing test_lifetime.py: separate chat/meeting guards, exact handlers/methods/statuses and resource lifetime | Registered routes used by native end-to-end workflows; deprecated webhook/access routes remain absent |

The planned extension adds test_summary_tools.py, test_summary_agent.py, test_summary_sql.py, test_summary_handlers.py, test_summary_routes.py, test_summary_postgres.py, and test_summary_integration.py with summary_support.py. Stale generic-diagnostic tests are replaced rather than retained as compatibility requirements. See summary.md for the per-function map and accepted limits.

The contract matrices describe approved branches. Measure statement/branch coverage through the runtime functions with the complete suite. The suite does not add test-only production functions or assert implementation from source-text patterns.

## Current error contracts

Token exchange uses HTTP status plus the case-sensitive top-level error string. HTTP 400 invalid_grant is code-rejection 422 or definite refresh rejection; the public refresh commits shared deletion before 403. HTTP 400 invalid_client or unsupported_grant_type is controlled 500. Unknown/legacy/numeric-only responses are 502 and preserve credentials. Timeout is 504; other transport failure is 502. The implemented profile helper separately recognizes HTTP 401 with integer code 124.

Meeting-resource tests use only HTTP status and operation. They deliberately supply conflicting provider codes/messages to verify that those fields are ignored.

| Upstream outcome | Expected frontend outcome |
| --- | --- |
| Any resource HTTP 401 | 403, Zoom authorization required.; no forced refresh/retry/deletion |
| Meeting or actual-session lookup 404; occurrence lookup 400 or 404 | 422, Zoom meeting is unavailable. |
| Summary lookup 404 after verified association | 422, Zoom summary is unavailable.; preserve association and attempt transcript error |
| Other error status, malformed response or transport failure | 502 with the fixed failed-step explanation |
| Timeout | 504, Zoom request timed out. |
| Valid empty instance list | 200 with empty sessions |

Same-organization UUID conflicts return 409 before any association/status/file change or summary request. The duplicate check excludes the selected meeting itself, includes every artifact status, and runs under the existing short organization lock. A separate process-local meeting guard covers the complete retrieval. Same-meeting retries and reuse across organizations remain allowed.

## Run

Run from the repository root with the user-provisioned environment. No dependency installation is needed.

- Collect all Zoom contracts: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 core/.venv/bin/python -m pytest -p pytest_asyncio.plugin -c core/test/pyproject.toml core/test/test_zoom_*.py --zoom-step 12 --collect-only -q
- Implemented offline Zoom contracts: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 core/.venv/bin/python -m pytest -p pytest_asyncio.plugin -c core/test/pyproject.toml core/test/test_zoom_*.py --zoom-step 12 -m "not database" -q
- Native Zoom contracts: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin --zoom-step 12 -m zoom.
- Full implemented regression/coverage: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin -p pytest_cov --information-step 12 --zoom-step 12 --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing.

Native tests use only TEST_DATABASE_DSN in the wrapper-owned integration_check_ schema built from current create.sql. The wrapper removes the schema afterward. They never reset the application database or fall back to DATABASE_DSN. Meeting fixtures supply the Zoom number and optional occurrence ID; the removed api_meeting_id column is not used. HTTP calls use MockTransport, credentials are generated canaries, and files use temporary paths. No live Zoom authorization or model request is part of this suite.

## Use during implementation

Run the selected stage contracts during changes and the complete native regression before deployment. Keep mocked Zoom HTTP, native database verification, and live-provider verification distinct.

Record future execution results in [validation.md](validation.md). Historical runs there retain their original dates and counts; they do not claim coverage of the new planned functions. Missing runtime functions remain explicit failures when selected.

## Excluded testing claims

- Decided to not call a missing implementation a passed, skipped, or expected-failure test.
- Decided to not claim measured branch coverage for functions that have not been written.
- Decided to not test deprecated webhook ingestion, automatic polling/task matching, distributed guards, or first-connection race coordination as active behavior. Manual summary/new-task extraction is approved planned work covered by stages 14–17.
- Decided to not use live Zoom credentials, install dependencies, reset the deployment database, or change production behavior to satisfy the tests.
- Decided to not execute the newly prepared extraction tests or report coverage before their implementation exists.

## Reviewed direct-lookup coverage

- Candidate lookup uses the connected host and Zoom number directly, returns no api_meeting_id, and filters future available occurrences from the returned meeting.
- Both candidate lookup and registration reject settings.use_pmi; absent/false settings remain accepted. Tests do not require top-level PMI checks.
- Missing meetings/occurrences and invalid host/type selections return 422; provider/malformed failures retain 502, token rejection 403, and timeout 504.
- Native fixtures follow the current schema without api_meeting_id. Saved skipped-task entries have only task_name, due_date, and assignees.
- The earlier tests expecting preserved reconnect timestamps and a list from load_meeting were repaired to match reset created_at and a single dictionary result.
