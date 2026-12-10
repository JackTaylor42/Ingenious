# Zoom and manual summary implementation

> Use the [custom-role change plan](custom_roles.md#write-sequences-and-meeting-guard) for the planned meeting guards and separate proposal extraction and application steps.

## Scope and structure

This document records the implemented OAuth connection, meeting registration, actual-session selection, Zoom summary download, and manual Ingenious summary/task extraction. [zoom_description.md](zoom_description.md) records decisions and limitations in plain language. There are six Zoom routes plus the separate POST /meetings/summary. No webhook routes, jobs, polling, or workers are active.

All frontend POST requests require the application Bearer session and user_id/args envelope through validate_api_request(request). GET /oauth/zoom/callback is a separate browser redirect requiring state, without an application session. Application session authentication commits before endpoint/provider/domain work. Zoom tokens are separate credentials.

| File | Responsibility |
| --- | --- |
| core/main.py | Explicit routes, pool/runners, shared Zoom HTTP client, chat_guards, meeting_guards, and shared HTTP error formatting |
| core/handlers/zoom.py | OAuth forwarding/connect, registration check/add, session list, transcript retrieval |
| core/utils/zoom/credential.py | OAuth exchanges, verified Zoom identity, credential reuse/refresh, connection persistence |
| core/utils/zoom/zoom.py | Meeting number/time/UUID helpers, scheduled/past/summary resource calls, source-file publication |
| core/utils/common/credential.py | Application session validation and validate_api_request |
| core/utils/common/verify.py | validate_id and session-independent envelope/login parsing |
| core/utils/common/guards.py | shield_operation waits for started blocking filesystem mutations before allowing cancellation to unwind |
| core/utils/db/credentials.py | Credential reads, group locks, upsert, shared token replacement/deletion |
| core/utils/db/meetings.py | Raw/display meeting reads, registration/association, single-meeting status changes |
| core/handlers/meetings.py | Manual extraction and current meeting read/visibility behavior |
| core/utils/information/meetings.py | Read/change access, submission validation, roster/visibility preparation, stored summary reading |
| core/utils/harness/summary.py | SUMMARY_PROMPT, SummaryTask tool shape, summary_submission, run_summary_agent |
| core/utils/db/tasks.py | Task creation with awaited initial manual/meeting snapshot; existing snapshot operations |
| core/db/create.sql | Explicit complete nine-table schema; no migration or startup schema update |

These modules use direct function imports and namespace packages. Credential helpers are not re-exported from zoom.py. SQL functions take caller-owned connections and make no HTTP/permission decisions. The provider functions issue client.get/client.post directly; there is no shared _load_zoom_resource wrapper.

## Configuration and storage

| Environment setting | Use |
| --- | --- |
| ZOOM_CLIENT_ID | Public application identity; code and refresh exchanges |
| ZOOM_CLIENT_SECRET | Backend-only application secret |
| ZOOM_REDIRECT_URL | Configured valid HTTPS callback matching the authorization request and Zoom configuration |
| TRANSCRIPT_DIRECTORY | Source files named {meeting_id}.md |
| SUMMARY_DIRECTORY | Final summaries named {meeting_id}.json |
| TMP_DATA_DIRECTORY | Tool submissions under summary/{submitted_meeting_id}.json |

The launcher exports settings; runtime does not read .env. Relative data paths resolve under core/ independently of launch directory. Missing/blank exchange configuration returns 500 naming the variable only. Code exchange needs all three OAuth settings; refresh needs client ID/secret. There is no ZOOM_TEST_USER_ID or code-only callback path. Webhook secrets are not required.

The fixed iOS callback is ingenious://oauth/zoom/callback. The app generates and verifies state; the server validates the query shape and forwards it. The backend holds the client secret and performs the confidential-client code exchange. No PKCE, dynamic callback destination, frontend token delivery, or extra OAuth service is introduced.

Credentials use PRIMARY KEY (user_id, issuer), issuer zoom, verified issuer_user_id, access/refresh tokens, access_token_expires_at, and created_at. Multiple application users can independently authorize the same Zoom identity. Reconnect resets created_at for that user's association; shared token refresh/update preserves other rows' timestamps. Deleting an application account removes only its row.

Meetings store the non-PMI number as bigint, selected opaque zoom_occurrence_id, user-defined title, join URL, scheduled_time, nullable actual_time/UUID, statuses, org_id, historical registrant, and registration time. Frontend zoom_number is an actual integer in 0 < value < 10**11; bool is rejected. Local IDs remain signed 32-bit integers. Display uses actual_time or scheduled_time and derives has_happened from actual_time, without returning redundant raw fields.

## Credential function catalog — core/utils/zoom/credential.py

| Function | Input | Work / modifications | Output |
| --- | --- | --- | --- |
| exchange_zoom_code | client, code | Check required environment; POST authorization_code exchange using BasicAuth; validate both tokens and positive integer lifetime | Token dictionary with expiration calculated from request start |
| _exchange_zoom_refresh_token | client, refresh_token | POST refresh exchange with fixed error classification | Token dictionary, or None only for HTTP 400 invalid_grant |
| load_zoom_user_id | client, access_token | GET /v2/users/me; validate provider identity | Nonempty Zoom user ID |
| check_zoom_access | pool, client, user_id | Read credential; use directly if more than one minute remains, otherwise refresh | access_token and issuer_user_id; missing association 403 |
| refresh_zoom_tokens | pool, client, user_id | Read association; lock identity group; find actor's current locked row; exchange and persist/delete group in one transaction | access_token/issuer_user_id after commit; definite rejection commits deletion then raises 403 |
| connect_zoom | pool, client, user_id, code | Exchange code; verify /users/me identity; lock group; upsert actor and update shared tokens atomically | None after commit; user FK failure becomes controlled 422 |

Group locks use ORDER BY user_id FOR NO KEY UPDATE and last through the refresh HTTP call and SQL completion. Refresh always exchanges the latest locked refresh token, even after waiting behind another refresh. There is no second expiry check that reuses the preceding request's replacement. connect_zoom performs exchange/profile lookup before its transaction; empty-group and concurrent-connect races remain accepted. Provider issuance and local commit cannot be atomic; reauthorization is the recovery path.

### Credential SQL — core/utils/db/credentials.py

All inputs start with connection. No helper commits or performs network calls.

| Function | Remaining input | Database work | Output |
| --- | --- | --- | --- |
| load_credential | user_id, issuer | Read full association | Row or None |
| lock_issuer_credentials | issuer, issuer_user_id | Lock all existing shared rows in user_id order | Credential rows |
| upsert_credential | user_id, issuer, issuer_user_id, tokens | Insert/reconnect association with ON CONFLICT update, including new created_at | None |
| update_issuer_credentials | issuer, issuer_user_id, tokens | Replace both tokens and expiry on all matching rows; preserve created_at | Affected count |
| delete_issuer_credentials | issuer, issuer_user_id | Delete all matching associations | Affected count |

### OAuth failure classification

- HTTP 400 with error invalid_grant: code exchange returns 422; refresh exchange returns None and its owner commits shared deletion before 403.
- HTTP 400 with invalid_client or unsupported_grant_type: controlled 500, preserve credentials.
- Other error/unreadable/unusable token result: controlled 502, preserve credentials. Provider reason text never chooses deletion.
- Timeout: 504; other transport failure: 502. Missing/invalid client configuration: 500.
- /users/me has a separate existing rule: HTTP 401 with integer code 124 gives authorization-required 403. Other failures use controlled 502/504.
- Resource-call HTTP 401 gives 403 without automatic refresh/retry or credential deletion. The frontend authorizes again.

## Resource helpers — core/utils/zoom/zoom.py

| Function | Input | Work / modifications | Output |
| --- | --- | --- | --- |
| validate_zoom_number | zoom_number | Require actual positive int below 10**11 | Original number or 422 |
| _zoom_number | Provider value | Parse supported positive decimal number into signed 64-bit integer | Integer or None |
| _zoom_time | Provider value | Parse timezone-aware ISO timestamp and normalize to UTC | datetime or None |
| _zoom_uuid_path | uuid | URL-encode, twice for leading slash or embedded double slash | Encoded path segment |
| _previous_month_start | UTC datetime | Calculate midnight on first day of previous calendar month, handling January | datetime |
| _load_zoom_scheduled_meeting | client, token, issuer_user_id, zoom_number, occurrence_id=None | GET /v2/meetings/{number} with show_previous_occurrences and optional occurrence_id; check host, number, type 2/8, deletion, settings.use_pmi | Provider meeting dictionary |
| load_zoom_meeting_candidates | client, token, issuer_user_id, zoom_number | Read one scheduled response; select one-time start or available recurring occurrences since previous-month start | title/start_time/zoom_number/occurrence_id dictionaries sorted by start |
| load_zoom_registration | client, token, issuer_user_id, zoom_number, occurrence_id=None | Re-fetch selection; require explicit recurring occurrence; use top-level selected start_time and join_url | zoom_number, occurrence_id, scheduled_time, join_url |
| load_zoom_past_session | client, token, search_uuid | GET exact past UUID; validate returned UUID, number, host and start/end times | uuid, id, host_id, start_time, end_time |
| load_zoom_past_sessions | client, token, issuer_user_id, zoom_number | GET number's instances from previous-month start through current UTC date; filter times before detail calls; verify each detail's host | uuid/start_time/end_time rows sorted ascending |
| load_zoom_meeting_summary | client, token, uuid | GET exact UUID meeting_summary; require matching meeting_uuid | Provider summary dictionary |
| save_zoom_transcript | directory Path, meeting_id, content | Blocking: mkdir, write UTF-8 temporary file in same directory, os.replace final {meeting_id}.md; unlink leftover temp | None; filesystem errors propagate |

Scheduled check/add accept times at or after the start of the previous calendar month, including recent past meetings and future meetings. This is not a rolling 30-day cutoff. Recurring check candidates require status available and a nonempty occurrence_id. Add uses an occurrence-specific lookup and does not require Zoom to echo occurrence_id or an occurrence array. PMI rejection uses settings.use_pmi only, without extra PMI heuristics. The check result is a preview, not a reservation.

## Handler contracts — core/handlers/zoom.py

All functions take Request. Inputs below describe args except for the browser callback. Each successful write returns only after its SQL transaction commits.

| Function / route | Input | Work / modifications | Output |
| --- | --- | --- | --- |
| handle_zoom_callback GET /oauth/zoom/callback | Query state plus code, or state plus error=access_denied | Generate correlation ID; reject duplicate fields/invalid combinations; safely forward to fixed app URI; no SQL or exchange | 302 with no-store/no-referrer; invalid query 422 |
| handle_connect_zoom POST /zoom/connect | Nonempty code | Application authentication; connect_zoom | Empty 204 |
| handle_check_zoom_meeting POST /zoom/meeting/check | zoom_number | Validate number; check_zoom_access; load candidates | 200 meetings; empty matches 422 |
| handle_add_zoom_meeting POST /zoom/meeting/add | org_id, title, meeting_visibility, zoom_number, optional occurrence_id | Check Executive before Zoom call; verify selection; lock org and recheck Executive; insert registration | 201 meeting_id |
| handle_zoom_meeting_sessions POST /zoom/meeting/sessions | meeting_id | Load raw stored meeting and derive org; validate Executive; release connection; check Zoom access and list sessions | 200 sessions; empty allowed |
| handle_zoom_meeting_transcript POST /zoom/meeting/transcript | meeting_id, nonempty uuid | Guard meeting; verify session; locked ownership/Executive/status check; commit association; download and publish source; commit transcript ready | Empty 204 |

There is no application-session requirement on the callback and no state-less test-user mapping. Callback never saves credentials. The app submits the authorization code through authenticated /zoom/connect.

### Registration and session association

The partial unique index meetings_pending_org_zoom_number_unique rejects a second registration with the same org_id/number while actual_time is null. The handler translates that named conflict to 409. Other organizations can register the same number; completed/deleted registrations release pending uniqueness. This does not reserve a scheduled occurrence globally.

Transcript retrieval first loads raw meeting identifiers, then checks Zoom credentials and exact selected session. It matches the session number and host before applying changes. Actor authority and summary readiness are checked once in the later association transaction through validate_change_meeting(connection, user_id, stored_org_id, meeting_id), which locks the organization and matches current ownership. There is no early duplicate permission/status check before the Zoom request.

associate_zoom_meeting_session(connection, org_id, meeting_id, uuid, start_time) checks another row in the same organization with that UUID, regardless of statuses. A match returns None and the handler raises 409 without changing the file or association. Otherwise it updates UUID, actual_time, transcript_status pending and returns rowcount. Same-meeting retry and cross-organization UUID reuse remain allowed. The organization lock prevents participating association writers from claiming the same UUID concurrently.

Association commits before download, so a subsequent download failure preserves UUID/actual_time and the happened state. The handler checks Zoom access again before summary retrieval and rejects a changed connected host. It requires nonblank summary_content and passes the original Markdown to save_zoom_transcript through shield_operation. After publication, set_zoom_transcript_status(connection, meeting_id, 'ready') must affect one row. This helper takes one integer, not a list; its SQL uses equality.

On an ordinary exception after association, a separate transaction attempts the same single-ID status helper with error. A status-save failure logs a fixed secondary diagnostic and preserves the original exception. Before association, state/files are unchanged. Cancellation propagates and releases ownership after started file work finishes; it does not promise transcript error recording. A published file may remain when the status transaction fails. No rollback of files or atomic filesystem/database guarantee is added.

### Shared meeting guard and filesystem helper

Lifespan creates meeting_guards separately from chat_guards. Source retrieval and summary generation both claim meeting_id with request_id before work. A second operation for that meeting returns 409; operations for other meetings remain independent. Finally removes only matching ownership. These guards are process-local, so the deployment uses one worker.

shield_operation(operation, *args, **kwargs), in utils/common/guards.py, starts one asyncio task that runs the blocking operation with asyncio.to_thread. It awaits the task through shield. Cancellation interrupts the caller's await but not that task; the helper keeps shielding/waiting, including through repeated cancellations, until the thread finishes, then propagates cancellation. Without cancellation it raises a captured operation error. It returns no filesystem result. It uses create_task, not TaskGroup, and retains a reference until completion; it does not start a detached background job.

## Manual extraction — POST /meetings/summary

handle_generate_meeting_summary takes the application envelope with args.meeting_id and a required valid IANA timezone. There is no frontend org_id, transcript, date, prompt, or model override. It returns empty 204 after completion. The current code sequence is:

1. Validate local ID/timezone, then claim the same meeting guard used by transcript retrieval. Resolve TRANSCRIPT_DIRECTORY, SUMMARY_DIRECTORY, TMP_DATA_DIRECTORY relative to core/ as needed.
2. Load the raw meeting, derive org_id, and validate Executive authority. summary_status ready returns 409; transcript_status other than ready returns 422.
3. Read the source Markdown using to_thread. Missing/unreadable/non-UTF-8 source changes transcript_status to error through the single-ID helper and returns 500; summary_status stays unchanged. Input/configuration/access/source preconditions do not become extraction errors.
4. Convert stored actual_time using ZoneInfo(timezone) to its local calendar date. Load roster IDs/names and release the connection before the model call.
5. run_summary_agent(candidate, transcript, meeting_id, meeting_date, roster) uses the fixed prompt/tool and one configured runner. No chat history, Messages, weather tool, or frontend SSE participates.
6. Read the requested temporary JSON in a thread and call validate_summary_submission. Exact task fields are task_name, overview, to_dos, assignees, due_date. Date becomes datetime.date; assignees are deduplicated; backend sets incomplete status.
7. Open the final transaction, lock the stored organization, reload its current roster, and call prepare_summary_result with the admitted meeting visibility. Actor authority and meeting state/visibility are deliberately not rechecked after the model call.
8. Write the final artifact through shield_operation, then call insert_task(connection, org_id, True, meeting_id, task) for each eligible task. This inserts the stable task and awaits its initial meeting-sourced snapshot. Set summary_status ready for the single meeting and commit all task/history/status writes together.
9. On failure/cancellation in extraction/application, attempt summary_status error separately and propagate the original failure. A secondary status failure is logged without replacing it. Finally remove only the requested temporary file through shield_operation, then release the guard. Cleanup failure has its own fixed log.

A final artifact can survive a rolled-back SQL transaction; no filesystem compensation is added. Zero eligible tasks, including all tasks skipped solely for restricted visibility, is valid ready completion. Already-ready summary blocks reruns to avoid duplicate task creation.

### Summary functions and artifacts

| Function | File / input | Work / modifications | Output |
| --- | --- | --- | --- |
| summary_submission | utils/harness/summary.py; meeting_id, topics, decisions, people_mentioned IDs, SummaryTask list | Create configured temporary summary directory; write submitted-ID JSON through shield_operation | Tool confirmation string |
| run_summary_agent | utils/harness/summary.py; one runner, transcript, meeting_id, local meeting_date, roster | Build fixed prompt/tool agent, consume native stream under 120-second invocation timeout, fail on tool errors/invalid calls, close the owned async client | None after completed invocation; errors propagate |
| validate_summary_submission | utils/information/meetings.py; parsed result | Validate collection/task/date types; construct incomplete proposals with native dates | Prepared submission |
| prepare_summary_result | Same module; submission, current members, admitted visibility | Reject unknown roster IDs; add visibility; expand names; split restricted tasks containing ordinary Member assignees | (applicable tasks, final artifact) |
| check_summary_people_format | Same module; value | Require exact Person fields and supported value types | Boolean |
| load_meeting_summary | Same module; meeting_id | Threaded optional file read and independent field validation | topics/decisions/people_mentioned/not_applied; unavailable fields null |
| insert_meeting_snapshot | utils/db/tasks.py; connection, task_id, meeting_id, snapshot | Save seven mutable fields, meeting source, null editor; defaults supply history ID/time | New history ID; no commit |
| set_meeting_summary_status | utils/db/meetings.py; connection, meeting_id, status | Set one meeting's summary status | Affected count; no commit |

The final artifact has exactly topics, decisions, people_mentioned, not_applied. Skipped entries have exactly task_name, overview, to_dos, due_date, assignees, with no task/history IDs or generic error fields. Person objects contain user_id/user_name/first_name/last_name populated from the validated roster. Created tasks are stored only in SQL, not copied into the final file. /meetings/read loads latest linked task previews with current expanded assignees, filters task visibility, and derives accessible created/updated counts. Stored mentioned/skipped names remain generation-time snapshots.

The temporary tool path uses the submitted ID; the handler reads/cleans the requested ID. Repeated tool calls overwrite the same submitted-ID file. Wrong-ID files, stale files, ambiguous commits, and process crashes retain their accepted limitations. No startup cleanup, request-specific directory, matching-ID binding, exact-once tool count, or distributed guard is introduced. The shared guard now prevents simultaneous same-meeting source/generation operations within the single process.

### Model decisions

SUMMARY_PROMPT in utils/harness/summary.py is the exact runtime prompt. It treats source as evidence, extracts explicit commitments, writes concrete owner/deadline-preserving to_dos, and groups related actions by one concrete work purpose across owners/components. Topics are broad objectives; decisions are accepted choices. IDs require confident roster name matches; unmatched owners can remain in text without invented IDs. due_date is a stated whole-task deadline or null, with relative dates resolved from the backend-provided local date/weekday. The model supplies no task IDs, history IDs, status, visibility, org ownership, or editor. There are no fixed example categories in the prompt.

## HTTP and logging behavior

- Application authentication failures are 401; Zoom authorization failures are 403. Missing/forbidden domain items and invalid registration/selection arguments are controlled 422. Unknown routes retain framework 404 behavior.
- Resource HTTP 401 maps to authorization-required 403 without deleting credentials/retrying. Scheduled/past detail 404, and occurrence-specific 400, map to meeting-unavailable 422. Summary 404 maps to summary-unavailable 422. Instance-list errors other than 401 map to 502.
- Invalid provider payload/other resource failure is 502; timeout is 504. Empty/non-string summary_content after association is 400. Missing OAuth settings is 500 naming the setting; recognized pool/connection unavailability is 503 through the shared formatter; other unexpected failures are generic 500.
- Current resource failure messages identify the failed step; provider bodies, codes, state, tokens, source text, model prompts/results and callback queries are not logged or returned. There is no duplicate primary handler log. Secondary status/cleanup failures retain fixed diagnostics.
- The callback returns Cache-Control no-store and Referrer-Policy no-referrer on redirects and controlled query errors. Granian access logging is disabled by the launcher to keep callback query credentials out of logs.

## DO NOT

- DO NOT add code-only callbacks, ZOOM_TEST_USER_ID, callback SQL, callback code exchange, dynamic redirect targets, or frontend access/refresh-token delivery.
- DO NOT merge credential and meeting-resource helpers back into one module or introduce a resource GET wrapper.
- DO NOT treat application session tickets as Zoom tokens, replace current organization role checks with credentials, or let ordinary Members register/retrieve/generate meetings.
- DO NOT support PMI through extra heuristics; scheduled lookup rejects settings.use_pmi only. Do not require future-only dates or use a rolling 30-day window.
- DO NOT trust prior check/list results as final verification, require an occurrence echo, choose an actual UUID automatically, or fan out a selection across organizations.
- DO NOT allow duplicate pending org/number registration or another meeting in the same org to claim an already associated UUID. Do not enforce UUID uniqueness across organizations.
- DO NOT hold an organization lock during download/model execution, recheck actor authority at final publication, or invent atomic file/database commits, crash recovery, or distributed guards.
- DO NOT restore the list contract on set_zoom_transcript_status; every caller passes one integer.
- DO NOT release meeting ownership before a started filesystem mutation finishes or allow same-meeting source retrieval and generation to overlap.
- DO NOT delete credentials for temporary errors, provider reason text, or resource HTTP 401; only the exact refresh rejection rule commits shared deletion.
- DO NOT add access-check/status/disconnect endpoints, proactive refresh jobs, retry loops, provider layers, migrations, schema reset, webhook ingestion, polling, queues, or workers.
- DO NOT match/update existing tasks, add evidence/embeddings/RAG, or treat arbitrary omissions/errors as not_applied.
- DO NOT drop overview/to_dos from skipped tasks, trust model display names, refresh stored names on read, or store applied tasks in the summary file.
- DO NOT add timezone columns, derive deadlines from the server/request date, default an invalid timezone, or ask the model to convert timezones.
- DO NOT add new artifact cleanup/retention policies or alter code/tests/deployment as part of this documentation update.
