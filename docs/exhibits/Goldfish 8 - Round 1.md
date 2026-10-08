# Goldfish 8 — Round 1 critique of "Project Architecture and Features" (implementation readiness)

*Raw report from an isolated sub-agent session acting as a senior software engineer. It was given only the architecture page (the Celery/Docker-era first draft) and no other source. Verdict: SM-05 and SM-07 Blocked; all other cards Needs minor clarification. See the audit table in `Review Audit.md` for what was changed in response.*

---


# Goldfish 8 report: "Project Architecture and Features.md" (read in full, 1,593 lines; no other file read)

Notation: "n.k" means the k-th gap on that card (for example SM-07.2). "Q:" is the exact question I would ask the author. G8-nn points to the Top 15 list at the end.

Library checks (2 WebFetch calls, 3 sources):
- **Celery config docs:** `task_acks_on_failure_or_timeout` defaults to enabled. It applies to late-ack tasks and acks even on failure or timeout.
- **Celery RabbitMQ docs (5.5):** native delayed delivery is automatically enabled when quorum queues are detected. This contradicts the §4.8.2 claim that a countdown retry is "held by the worker as an unacknowledged message".
- **Zoom webhook docs:** retry on 5xx and some network codes at 5, 20 and 60 minutes. No retry on 3xx or 4xx. 3-second response limit. The `v0:{ts}:{body}` signature scheme and the url_validation handshake match §4.6.2. The fetched page said nothing on `app_deauthorized`, so that payload stays unverified.
- **Not verified:** whether a hard time-limit kill acks the message. It follows from the Celery default above, so settle it with a failure-injection spike.

---

## SM-01 Zoom account connection (§4.2, 4.4, 4.6.1, 4.7.1–4.7.2)

**Build order**
1. Repo skeleton, `Settings`, db, errors (problem+json plus `request_id`), `security.py` (argon2id, PyJWT, Fernet).
2. Migrations: users, zoom_connections, oauth_states.
3. signup, login, `/me`.
4. `zoom_client`: authorize, callback, `/users/me`, encrypted token storage.
5. `fake_zoom`.

**Gaps**
- **SM-01.1 (§4.2/4.3/4.7.1).** JWT algorithm, claims and `JWT_SECRET` strength are unspecified. Password rules, `display_name` limits and the 422 triggers are also unspecified. Q: HS256 with `sub`, `exp`, `iat`; minimum password length?
- **SM-01.2 (§4.6.1 table vs §4.2).** The authorize URL is a literal `https://zoom.us/...`, while the other calls use `ZOOM_OAUTH_BASE`. Q: should the authorize URL use `ZOOM_OAUTH_BASE` (needed for the fake)?
- **SM-01.3 (§4.7.2).** The callback is hit by a browser but returns JSON `{"status":"connected"}`. The mobile client's landing page or deep link is not defined. Q: JSON, an HTML page, or a redirect?
- **SM-01.4 (§4.7.2/4.4.3).** Is the `state` consumed when Zoom returns `error=access_denied`, when the exchange fails (502), or both? A 502 means the user must call `/authorize` again. If `state` is invalid and `error` is also present, which error wins? Can several unconsumed states per user coexist? Are expired rows purged?
- **SM-01.5 (§4.4.3 zoom_connections).** What happens if the user already has a connection row (reauth after `needs_reauth` or `revoked`)? Is it an upsert, and does it reset `last_error`? What if the new `zoom_user_id` differs from the old one? Existing meetings have `host_user_id` and the old host identity. There is no UNIQUE on `zoom_user_id`, so `app_deauthorized` matched on `zoom_user_id` could hit several rows.
- **SM-01.6 (§4.4.1/4.7.1/4.10).** Does `users.status` revert to `pending_zoom` when the connection goes to `needs_reauth` or `revoked`? `ACCOUNT_NOT_ACTIVE` (403) is defined in §4.10, but no endpoint names it. Q: where is it returned?
- **SM-01.7 (§4.6.1).** Required scopes are "confirm in the spike", but nothing says to validate the granted `scope` string returned by the token call. Is a missing scope an error?
- **SM-01.8 (§4.6.1 `get_valid_access_token`).**
  - It commits its own transaction mid-worker-step, so I need a separate Session; the doc does not say so.
  - The 120 s skew is hard-coded, not in §4.2.
  - If Zoom's refresh succeeds but the DB commit fails, the rotated refresh token is lost and the connection is bricked. Is that accepted?
  - Which 400 responses count as permanent (`invalid_grant` only, or also `invalid_client`)?
- **SM-01.9 (§4.2).** Fernet key format and rotation (MultiFernet?) are not stated.
- **SM-01.10 (§4.3).** Nothing says to remap FastAPI's default 422 to `VALIDATION_ERROR` problem+json. There is no `type` field, and no `request_id` source or header. Logging redaction for `httpx` is unspecified.

---

## SM-02 Meeting registration (§4.4 organizations/memberships/meetings, 4.5, 4.7.3–4.7.4)

**Build order**
1. Migrations: organizations, memberships, meetings.
2. `authz.require_member` and `require_executive`.
3. `zoom_client.get_meeting`.
4. `POST /organizations/{org}/meetings` with the 5 steps in order.
5. List and get endpoints.

**Gaps**
- **SM-02.1 (§4.7.4).** Zoom `GET /meetings/{id}` details are missing.
  - Which fields feed `title`, `scheduled_start` and `scheduled_end`? The request body has no scheduled times, yet the Meeting object has them.
  - How are past or expired meeting IDs and PMIs handled?
  - What are the numeric bounds of `zoom_meeting_id`?
  - How do Zoom 400, 401 (token invalid) and 429 map? Only 404 and "other" are covered. Does a 401 flip the connection status?
  - Is `ZOOM_NOT_HOST` reachable at all, since Zoom likely returns 404 for non-hosts? Q: pick a precedence.
- **SM-02.2 (§4.7.4).** There is no edit, unregister or move. `zoom_meeting_id` is UNIQUE worldwide, so a meeting registered in the wrong organization is stuck forever. Is that intended?
- **SM-02.3 (§4.4.3).** `created_by` and `host_user_id` are always equal under DD-3. Do I keep both columns?
- **SM-02.4 (§4.7.4).** `GET /meetings/{id}` returns `"jobs": {…}` with no shape. List sort order is undefined for meetings, tasks and members, as is the cursor format.
- **SM-02.5.** Errors that are not listed or ordered:
  - Is body validation (422) checked before membership?
  - `title`, `departments` and `people` limits and dedupe are not given.
  - Can `executive_only` be requested by an executive who is also not the Zoom host?
- **SM-02.6 (card map vs §4.7.3).** The card says it builds from §4.7.3, but those endpoints are tagged SM-06, 09 and 16. Q: confirm org creation and add-member belong to SM-06 (G8-15).

---

## SM-03 Zoom notice intake (§4.4 zoom_notices/outbox/transcript_jobs, 4.6.2, 4.8, 4.9.A)

**Build order**
1. Migrations.
2. `outbox.enqueue_outbox`.
3. Webhook handler: raw body, HMAC, url_validation, ignore rules, one transaction, 200.
4. `celery_app` config.
5. Publisher process.
6. `/healthz`.
7. Tests with signed fixtures.

**Gaps**
- **SM-03.1 (§4.8.1–4.8.2).** Celery topology is underspecified.
  - Routing keys and the exchange binding for `jobs` (direct) are not given.
  - How are the quorum arguments set (`Queue(queue_arguments=…)` versus `task_default_queue_type`)?
  - The explicit task names, via `@app.task(name=…)`, are not stated.
  - Celery also creates pidbox and celeryev entities, and in 5.5 native-delayed-delivery queues. "Exactly three queues" cannot hold at the broker level. Q: scope the Queues test to application queues? (G8-14)
- **SM-03.2 (§4.9.A step 8).** If the notice insert returns a row but the `transcript_jobs` insert conflicts, the outbox payload has no `job_id`. Q: enqueue only if the job insert returned a row?
- **SM-03.3 (§4.9.A step 6).** What if there are several `TRANSCRIPT`/`completed` files in one notice? Do I create one job each?
- **SM-03.4 (§4.9.A step 4/§4.6.2).** The `app_deauthorized` payload shape and its identifying field are not given. The sprint plan puts this in SM-07, but the algorithm sits in SM-03.
- **SM-03.5 (§4.8.3 publisher).** On any broker error it "stops the batch". A deterministic per-row failure (unroutable, serialization) blocks the head of the queue forever. `publish_attempts` has no cap and there is no `failed` outbox status or dead-letter. Q: how do I tell broker-down from poison-row?
  - Also unspecified: the confirm timeout, SIGTERM handling, retention of `published` rows, and the partial-index suggestion.
- **SM-03.6 (§4.3/4.9.A).** Whether the webhook handler is `async def` (needed for `await request.body()`) while the engine is synchronous is not stated. How is the 3 s budget met?
  - The Celery prefork plus SQLAlchemy engine-per-process setup (`worker_process_init`) is also not stated.
- **SM-03.7 (§4.11).** The test "webhook responds within 3 s with a deliberately slow downstream" is meaningless. The handler has no downstream beyond Postgres. Q: what is slow?
- **SM-03.8 (§4.7.8).** The `/healthz` queue check method (open a broker connection?) and the 503 body shape are not defined.
- **SM-03.9.** A malformed JSON body with a valid signature: 200 ignore or 400? The doc says "200 for anything deliberately ignored".
- **SM-03.10 (§4.4.3 `zoom_notices`).** `org_id` has no FK (not even composite). `max_attempts` should come from `JOB_MAX_ATTEMPTS`, but the column default is a literal 3.

---

## SM-04 Transcript download and storage (§4.4 transcripts/meeting_summaries, 4.6.3, 4.8, 4.9.B)

**Build order**
1. `claim_job` and `finish_attempt`.
2. `zoom_client.get_recordings` and `download`.
3. `vtt.py` plus tests.
4. `download_transcript` task: store transaction, summarize handoff, `duplicate`, source-error.
5. `/jobs` endpoint.
6. Real-host spike.

**Gaps**
- **SM-04.1 (map: SM-04→4.8 vs SM-07→4.8.4–4.8.6).** Which of claim, lease and retry belong to Skeletal? §4.9.B step 1 calls `claim_job`. Q: ship full §4.8.5 in SM-04? (G8-04)
- **SM-04.2 (map: refresh in SM-07).** SM-04 needs refresh logic, since tokens last about 1 hour and a meeting ends hours after authorization. Skeletal cannot pass the real-host checkpoint without it. Q: build refresh in SM-01/04?
- **SM-04.3 (§4.6.3 error table).** HTTP 400 and other 4xx (invalid UUID, for example) are unmapped. A 401 on a token that looks valid is treated as unusable immediately. Do I try one forced refresh first? Network errors in the download step versus the recordings step are not distinguished.
- **SM-04.4 (§4.6.3 step 4).** VTT rules are too thin.
  - Cue-time formats (`HH:MM:SS.mmm` versus `MM:SS.mmm`), NOTE/STYLE blocks, BOM and encoding.
  - Speaker regex: what about a colon inside text with no speaker?
  - What if `Unknown` is produced for every cue?
  - **An empty or unparseable VTT has no job error code in §4.10.** Q: store an empty transcript, or fail with a new `TRANSCRIPT_INVALID`?
- **SM-04.5 (§4.6.3 step 2).** If the file is found but its `status` is not `completed`, or it has no `download_url`, I do not know how to treat it. Treat as unavailable?
- **SM-04.6 (§4.9.B step 4).** The summarize outbox `job_id` must be the new `summarization_jobs.id`, but the doc says "insert … RETURNING" nowhere. The outbox row's `task_name` is omitted here (it is only in §4.8.1).
- **SM-04.7 (§4.9.B step 5).** `error_message = "Zoom API error HTTP <status>"` covers HTTP errors only. What about timeouts and network errors? Is the Summary `error.code` nullable? The §4.7.0 example shows an int only.
  - `meeting_summaries.metadata` keys are undefined ("title, scheduled times, departments, people": which key names?).
  - The `ATTEMPTS_EXHAUSTED` path in `claim_job` writes no source-error entry. Intended?
- **SM-04.8 (§4.4.3 `transcripts`).** The `content` size cap is unspecified. `content_sha256` is never used.
  - A second `source_error` or `structured` row is possible for the same UUID with a different `recording_file_id`. Expected?
- **SM-04.9 (§4.4.3 jobs).** `locked_until` should be cleared on retry_wait and failed too. Only success says so.
- **SM-04.10.** `STORAGE_FAILED`: how do I detect it (which exception classes)? If the DB is down, `finish_attempt` itself cannot write. What then?

---

## SM-05 Structured summary and task chunks (§4.4, 4.6.4, 4.9.C–D)

**Build order**
1. `LLMClient` protocol, one adapter and `fake_llm`.
2. Prompt and schema, plus validation and the long-transcript windowing.
3. `summarize_transcript` steps `extracted`, `persisted`, `resolved` (AlwaysNew) and `reported`.
4. Read endpoints: summaries, tasks, chunks, reports.
5. Tests.

**Gaps**
- **SM-05.1 (§4.6.4/4.2).** No provider is named, so which adapter do I write? How do I get JSON from it (native schema mode, tool use, or prompt-only)? There are no `LLM_BASE_URL` or `LLM_MAX_OUTPUT_TOKENS` variables. (G8-03)
- **SM-05.2 (§4.6.4 vs §4.10).** The exceptions are only `LLMTimeout` and `LLMError`. Unparseable JSON must map to `LLM_INVALID_OUTPUT` (retriable) but would surface as `LLM_FAILED`. Is there an `LLMInvalidOutput`?
- **SM-05.3 (§4.9.D schema).** The "schema" is pseudo-JSON (`"string (required, 1-200 chars)"`).
  - Needs real JSON Schema: required fields, `minItems`/`maxItems`, `status` and `commitment` enums, date format.
  - A non-UUID `member_id` fails the whole attempt per the schema row, but the validation table says it is nulled. Which?
- **SM-05.4 (D11 vs §4.9.D).** D11 and §4.4.3 say a chunk is "built from extracted task facts". §4.9.D has the LLM free-write `chunk_text` while seeing the whole transcript. Q: is `chunk_text` backend-templated from the structured fields, or LLM-written? "Decision needed" has no schema field. (G8-06)
- **SM-05.5 (§4.9.D limits).** Up to 100 tasks times 2000 chars of `chunk_text` is far above typical model output limits. There is no output-token budget. What happens on truncated JSON: `LLM_INVALID_OUTPUT` every attempt?
- **SM-05.6 (§4.9.D DD-19).** Windowing is under-defined.
  - Does 60% of `LLM_MAX_INPUT_TOKENS` include the system prompt, roster and output reserve?
  - What is the window size and overlap, exactly?
  - `LLM_MAX_INPUT_TOKENS` has no default in §4.2 and is required for SM-05.
  - Merging by exact normalized name plus "longest chunk_text" leaves `chunk_text` inconsistent with the unioned assignees and todos. Intended?
  - Conflicting `status` and `due_date` across windows: which wins?
- **SM-05.7 (§4.9.D prompt).**
  - Prompt injection: should `</transcript>` inside the transcript be escaped?
  - The extraction prompt gets "scheduled time", which is optional. The transcript's `recording_start` is not provided, so relative due dates ("by Friday") cannot be resolved and must be null. Q: pass `recording_start` as the reference date?
  - The roster may contain duplicate display names. The rule "exactly one roster member" is then undecidable.
- **SM-05.8 (§4.9.C).** Problems collected in steps `extracted`, `resolved`, `tracked` and `embedded` are only written at step `reported`. A crash and retry loses them, and `task_dropped_invalid` is only knowable in the attempt that validated. Q: where are problems persisted between attempts (e.g. an appended `problems` jsonb)?
- **SM-05.9 (§4.9.C step 8).** "Append `reported`" is not stated, unlike the other steps. In Skeletal, are `tracked` and `embedded` appended as no-ops or skipped?
- **SM-05.10 (§4.7.0/4.9.C).** `problems[]` is `{kind, detail}` but the `reason` values (`ambiguous` and the rest) have no field. How are they mapped from `commitment=unclear`?
  - `meeting.time` in the report: scheduled start or `evidence_at`?
  - `GET /reports` items carry no id or ordering key.
- **SM-05.11 (DD-8).** New-task visibility is "the source meeting's visibility". Is it read at resolve time? A concurrent `PATCH meeting visibility` races with it.
- **SM-05.12 (§4.7.5).** In Skeletal there is no endpoint to list a meeting's chunks. Unresolved chunks cannot be discovered, and the `Chunk` shape for `task_id = null` is undefined. "Readable only under the visibility rules" (Sprint 3 done-check) needs a listing. (G8-11/12)
- **SM-05.13 (§4.7.5 vs §4.7.0).** Pre-SM-10 tasks return "only id, name, visibility" (list text) or "null/[]" (Task object). Which?
- **SM-05.14.** The summary `body` shape for `people` and `departments` (LLM names) versus meeting descriptive arrays. Is there any merge?
- **SM-05.15 (§4.9.D).** Two extracted tasks with the same name in one extraction are not merged outside windowing. Skeletal then produces duplicates. Accepted?

---

## SM-06 Role-based visibility (§4.4 memberships, 4.5, 4.7.4–4.7.6)

**Build order**
1. organizations and memberships with constraints (composite-FK target `UNIQUE (org_id, user_id)`, the leader partial index).
2. `authz.py` functions and `*_visible_clause`.
3. Org endpoints (create, get, add, list).
4. Read endpoints for meetings, tasks and chunks.
5. The generated role-matrix test.

**Gaps**
- **SM-06.1 (§4.4 preamble vs card map).** "Create all tables in the first migration set for the tier you are building, but add later-tier tables only when their card starts" is self-contradictory. The role matrix over {meeting, task, chunk, unresolved chunk} needs meetings, tasks and task_chunks. Those are SM-02/05 tables, but SM-06 is built first. Q: which tables exist in Sprint 1? (G8-05)
- **SM-06.2 (card map).** SM-06 lists only memberships. §4.4.3 tags organizations as SM-06, and §4.7.3's create, get, add and list are tagged SM-06 but are not in SM-06's section list.
- **SM-06.3 (§4.12.1).** SM-06 is built before SM-01, yet `POST /organizations` "requires an active account". The matrix must use factories that set `active` directly. Confirm?
- **SM-06.4 (§4.3 "never 403" vs org paths).** Organization endpoints return 403 `NOT_A_MEMBER`. A nonexistent org also returns 403, so there is no leak. Confirm the specific rule wins.
- **SM-06.5 (§4.5.3).** Matrix expected values per cell are not given for list endpoints: empty list, 403 or 404? "Assert exactly the §4.5 rule" is insufficient for HTTP expectations.
- **SM-06.6 (§4.7.3).** `POST members {"user_id","role"}`. (G8-15)
  - If an executive (not leader) sends `role:"executive"`, is that 403 `LEADER_REQUIRED` or 422?
  - There is no user lookup endpoint, so how does an executive learn a UUID?
  - There is no error code for target-not-found or target-not-active (DD-15 says "existing active user").
  - Nothing sets `memberships.department`.
- **SM-06.7 (§4.5.3 last paragraph).** Lock rules are inconsistent. Demotion locks the org row, while visibility change and assignment lock only the task row. (G8-08)
- **SM-06.8 (§4.5.2 `get_visible_chunk`).** Unresolved chunks resolve via the meeting, but there is no listing and the Chunk object assumes a task. Is it dead code in practice?
- **SM-06.9 (§4.7.0 Chunk).** `source_meeting` is "null unless the caller can ALSO view that meeting", but its non-null shape is not given (id only, or the full Meeting?).

---

## SM-07 Resilient processing (§4.8.4–4.8.6, 4.6.1 refresh, 4.9.B–C)

**Build order**
1. Harden `claim_job` and `finish_attempt` (lease, countdown, `ATTEMPTS_EXHAUSTED`).
2. Refresh path plus `app_deauthorized` handling.
3. Failure-injection harness (kill worker, broker up and down, clock control).
4. Tests.

**Gaps**
- **SM-07.1 (§4.8.5 claim vs §4.8.4/4.11) [critical].** After a worker is killed, RabbitMQ redelivers immediately, but the lease (hard limit plus 30 s, up to 690 s) is still live. The claim logic says "running and `locked_until > now()` → ACK, do nothing". The message is dropped, nobody retries, and the job is stranded in `running`. This contradicts the SM-07 test "kill the worker mid-attempt → redelivery resumes". Q: on a live lease should the task re-send itself with `countdown = remaining lease` instead of ACK? (G8-01)
- **SM-07.2 (§4.8.2 `task_acks_late`, time limits).** On a hard-limit kill, Celery's `acks_on_failure_or_timeout` default acks the message. The job is left `running`, with no redelivery. Nothing re-drives it, because workers never poll the DB. Q: is a lease reaper (publishing through the outbox) allowed? (G8-02)
- **SM-07.3 (§4.8.2).** "A retry with countdown is held by the worker unacked" is contradicted by Celery 5.5 native delayed delivery under quorum queues. Q: pin classic queues? (G8-14)
- **SM-07.4 (§4.8.5).** "Re-send self with countdown": `self.retry` or `apply_async`? Does it keep the task ID? Does `max_retries=None` apply?
- **SM-07.5 (§4.8.5 vs §4.3 "Clock injected").** `now()` is written everywhere in SQL and pseudocode. Time-controlled tests ("failure at t → eligible at t+5 s") need the injected clock. (G8-09)
- **SM-07.6 (§4.4.3/4.8.5).** `coalesce(job.final_error_code,'ATTEMPTS_EXHAUSTED')` is moot: no column stores non-final errors. Do I add `last_error_*`? What does `/jobs` show during `retry_wait`?
- **SM-07.7 (§4.8.4 diagram).** Missing transitions: `running→running` (lease reclaim) and `queued/retry_wait→failed` (exhaustion at claim).
- **SM-07.8 (§4.8.2 limits vs §4.9.C).** Summarize is 600/660 s. MVP adds per-chunk match and track LLM calls (up to 100 tasks, 90 s timeout each) plus embeddings. A large meeting times out every attempt even though each attempt makes progress. Q: does a progress-making attempt count? Are limits configurable? (G8-10)
- **SM-07.9 (§4.9.G/DD-14).** Agent jobs have no attempt counter. `reject_on_worker_lost` plus lease reclaim means a crashing job loops forever (RabbitMQ 3.13 has no default delivery limit). Q: cap at N claims?
- **SM-07.10 (§4.6.1).** Concurrent refresh holds a `FOR UPDATE` lock across an HTTP call (up to 15 s). Accept?
- **SM-07.11.** After reauthorization, nothing re-drives jobs that failed with `ZOOM_CONNECTION_UNUSABLE`, and a repeated notice is deduped. Is recovery automatic only? (G8-12)
- **SM-07.12.** In a worker with a dead DB, `finish_attempt` cannot commit. Is the message left unacked and then redelivered?
- **SM-07.13 (§4.4.3).** `max_attempts` default 3 versus `JOB_MAX_ATTEMPTS`: which is authoritative?

---

## SM-08 Task matching (§4.9.E)

**Build order**
1. Candidate query.
2. Match prompt and schema.
3. Validation.
4. Apply transaction (lock chunk).
5. Resolver switch.
6. Tests with a fake LLM.

**Gaps**
- **SM-08.1 (SQL).**
  - The query LEFT JOINs `task_versions`, which is an SM-10 table built later. Does the table exist by SM-08? (G8-05)
  - Pre-SM-10, `completion_state` and `overview` are NULL. What does the prompt show?
  - The GIN `gin_trgm_ops` index does not serve `ORDER BY similarity(...)`. That needs GiST `<->`, or accept a seq scan.
  - DD-16 says "name similarity plus recency" but recency is only a tiebreak.
  - D18 says "by name and existing records". Is name-only trigram acceptable when an org has more than 10 tasks and the wording differs ("reserve the hall")? Recall will be poor.
- **SM-08.2 (§4.9.E step 2).** The matcher prompt and schema are not defined. What to show (todos, assignees, due date)? Is `reason` stored (where)? Prompt injection from chunk text? The `fake_llm` "prompt marker" strings for every call kind (extract, match, track, answer, history summary) are not defined.
- **SM-08.3.** Candidates ignore visibility, so an everyone-visible meeting's chunk can match an executive-only task and become executive-only, and the reverse also happens. Intended (D5/F17)?
- **SM-08.4 (§4.9.C step 5).** Unresolved chunks stay unresolved forever. They are re-sent to the LLM on each retry, with duplicate `unresolved_task` problems. Is there any later re-resolution? (G8-12)
- **SM-08.5.** Two concurrent workers or chunks creating the same new task (each `new`) produce duplicates. The chunk lock only protects the same chunk. Accepted?
- **SM-08.6.** How is `MatchingResolver` selected over `AlwaysNewResolver`? There is no config variable in §4.2.
- **SM-08.7.** Two chunks in one meeting matching the same task: see SM-10.2.

---

## SM-09 Executive controls (§4.5, 4.9.H, 4.7.3–4.7.6)

**Build order**
1. Meeting and task visibility PATCH.
2. Assign and unassign.
3. Promote and demote with cleanup.
4. Manual-version hook (needs SM-10 tables).
5. Atomicity and concurrency tests.

**Gaps**
- **SM-09.1 (card map).** The map omits §4.7.3 (executive endpoints) and §4.9.F (manual versions). It also omits the `task_versions` and `task_assignees` tables, which are SM-10-tagged. SM-09 cannot be built before SM-10. Q: build SM-10 tables first?
- **SM-09.2 (§4.9.F manual versions).** With no current version, what are `completion_state` (NOT NULL), `overview`, `todos` and `due_date`? The `evidence_at` fallback is given. The content defaults are not.
- **SM-09.3 (§4.9.H).** Do no-op operations create a manual version: assign an already-assigned user, unassign a non-assignee, visibility to the same value, visibility to `everyone`? Are PUT and DELETE assignees idempotent (200, 404 or 409)? The 404 versus 422 for a user who is not a member (`NOT_AN_ORG_MEMBER`) versus a missing user is also unclear.
- **SM-09.4 (§4.5.3 vs §4.9.H).** The race: demotion locks the org row; visibility change locks the task row. T1 demotes while T2 makes the task executive-only. Each sees the other's old state, and an ordinary user can end up on an executive-only task. The same race appears in §4.9.F step 3 vs 5. (G8-08)
- **SM-09.5 (§4.7.3 DELETE executives).** Demoting a user who is already ordinary or is not a member: 200 no-op, or an error? PUT for a non-member? PUT for an existing executive? The response key `removed_assignments` (task ids) differs from `removed_assignees` (user ids) in §4.7.5. Intentional?
- **SM-09.6 (§4.7.5 DELETE assignee).** "Promotion/reopening later does not restore it": "reopening" is undefined anywhere in the doc.
- **SM-09.7 (§4.4.3 `task_assignees`).** Nothing records who assigned (`assigned_by` is only `executive`/`automatic`). Add `assigned_by_user_id`?
- **SM-09.8 (Stretch SM-16 cascade).** Member removal cascades `task_assignees` with no manual version, so `task_versions.assignees` snapshots drift from current assignment. Intended? (Also affects demotion if the snapshot is the source of truth.)

---

## SM-10 Task tracking (§4.4 task_versions/task_assignees, 4.9.F)

**Build order**
1. Migrations (sequence for `processing_seq`, deferrable FK).
2. `tracking.apply_meeting_change` with the seam for the LLM.
3. The `tracked` step.
4. Versions endpoint and Task current-state fields.
5. The ordering property test.

**Gaps**
- **SM-10.1 (§4.9.F step 2).** The tracking prompt and schema are only summarized. DD-9 says `unknown` means "leave unchanged", but a brand-new task with `base=None` and status `unknown` has no value for a NOT NULL `completion_state`. Q: default `open`?
- **SM-10.2 (§4.9.F step 5).** `change_key = sha256(summarization_job_id ‖ task_id)`. Two chunks of the same job matched to the same task collide, so the second change is silently dropped as "already applied". Q: include the chunk id? (G8-07)
- **SM-10.3 (§4.9.F step 5 pseudocode).** `MAX(processing_seq) <> :base_seq` with no versions (NULL base) evaluates NULL, so the check never fires. Use `IS DISTINCT FROM`.
- **SM-10.4 (§4.9.F step 3 vs 5).** Eligibility is checked before the lock and not re-checked inside it. A visibility change or demotion between steps 3 and 5 yields an invalid automatic assignment. (G8-08)
- **SM-10.5 (§4.9.F step 3).** `new_assignees = base.assignees ∪ valid proposals` is union-only, so a meeting can never remove an assignee, yet step 5 says "sync (delete removed, insert added)". Can an LLM-proposed change ever remove an assignee? And how does the LLM's `assignee_member_ids[]` relate to the chunk's `extracted.assignees[].commitment`?
- **SM-10.6 (§4.9.F step 5).** Redo up to 3 times re-calls the LLM each time. Does a redo count as an attempt? What does "else retriable failure" fail with?
- **SM-10.7 (§4.9.F).** Skipped tracking (missing evidence) and skeletal-era tasks leave versions permanently absent. Is there any backfill? (G8-12)
- **SM-10.8 (§4.7.5 versions).** The shape of `assignees` in `/versions` (ids or `{user_id, display_name}`) is not given. The Task `assignees` is the latter. Is a deleted or removed user shown?
- **SM-10.9 (§4.4.3).** `processing_seq` uses an unnamed sequence ("default nextval"). `processed_at default now()` uses DB time versus the injected clock (SM-07.5). The ordering test with random processing order needs the LLM state function as an injectable seam, which is unspecified.
- **SM-10.10 (§4.7.0 vs §4.6.3).** Example dates are inconsistent: `due_date: "2026-10-24"` is a Saturday, while the sample says "by Friday" for a Wednesday (2026-10-21) meeting (Friday is 10-23). Cosmetic, but a test author could copy it.
- **SM-10.11 (DD-8 location).** "An ordinary proposed assignee on a new executive-only task is not applied" appears under §4.9.C/E, but it is only implementable in §4.9.F.

---

## SM-11 Embedding (§4.4 chunk_embeddings, 4.6.4, 4.9.C step 7)

**Build order**
1. Alembic migration reading `EMBEDDING_DIM`.
2. `EmbeddingClient` adapter plus fake.
3. The `embedded` step (batches, dimension check).
4. Tests.

**Gaps**
- **SM-11.1.** Provider unnamed, as for the LLM. The `pgvector` Python package, and how it is registered with SQLAlchemy 2 and psycopg3 (`register_vector`), is not in the §4.1 library table. Batch size, per-text token limit, and any query/document prefix are unspecified.
- **SM-11.2 (§4.12.2/§4.1).** `alembic/env.py` reads `EMBEDDING_DIM`. In Skeletal it is unset, so does the migration fail? Q: only the SM-11 migration needs it?
- **SM-11.3 (§4.9.C step 7).** After the final failure (attempt 3) of the `embedded` step, the job is `failed`, the report is never written, and chunks are never embedded later. `embedding_pending` as a problem kind: when emitted, if the job fails? (G8-12)
- **SM-11.4.** Backfill for skeletal-era chunks (resolved but not embedded) is not defined.
- **SM-11.5 (DD-11).** "Changing models means a new migration and re-embedding": there is no procedure or script.
- **SM-11.6.** Batch partial success: are rows inserted per batch? What if the provider returns fewer vectors than texts (error raised, but is the batch atomic)?
- **SM-11.7 (§2.4 diagram vs §4.9.C).** The diagram saves the report before embedding. The algorithm embeds first, then reports.

---

## SM-12 Filtered exact retrieval (§4.9.G steps 3–5, SQL)

**Build order**
1. `retrieval.search(user, org, query_vector)`.
2. Operator mapping from `EMBEDDING_DISTANCE`.
3. Token-budget trim.
4. The brute-force property test.

**Gaps**
- **SM-12.1 (§4.9.G SQL).** `<=>` is hard-coded while the comment says "operator matches `EMBEDDING_DISTANCE`". The mapping is cosine `<=>`, l2 `<->`, ip `<#>`, and ip returns a negative value. `RETRIEVAL_MAX_DISTANCE` semantics for ip are undefined. Is the cutoff applied before or after the LIMIT 20? (The text applies it after.)
- **SM-12.2 (step 5 "De-duplicate by chunk_id").** `chunk_embeddings.chunk_id` is the PK and each chunk joins to one task and one membership row. The SQL can never return a repeated `chunk_id`, so this step is vacuous, and the SM-12 test "repeated chunk IDs collapse" is untestable. Q: what are the "repeats"? (G8-13)
- **SM-12.3 (§4.5 vs §4.9.G SQL).** §4.5 says no service decides access itself, yet the SQL inlines `m.role='executive' OR t.visibility='everyone'`. Do I use `task_visible_clause` instead, and is it the same rule?
- **SM-12.4.** "Settings are read from configuration on every request": settings are loaded once at process start. What does that mean for tests?
- **SM-12.5.** Token counting for the budget needs `LLMClient.count_tokens` from inside `retrieval.py`.
- **SM-12.6.** If the filter on `embedding_model` and `embedding_dim` excludes everything (after a model change), the result is silently "insufficient evidence". Log or error?
- **SM-12.7.** Query embeddings must use the same normalization, and the query vector length must be checked before the SQL (pgvector raises on a dimension mismatch).

---

## SM-13 Grounded answering (§4.7.7, 4.8, 4.9.G, agent worker)

**Build order**
1. Agent-job and outbox transaction (`POST /questions`).
2. `GET /questions/{job_id}`.
3. `agent.answer_question` task: claim, permission, embed, retrieve, prompt, validate, save.
4. Compose service `agent-worker`.
5. Tests, including the busy-transcript-worker scenario.

**Gaps**
- **SM-13.1 (§4.9.G step 1).** Same stranded-job bug as SM-07.1. Redelivery after a crash finds a live lease and ACKs, so the job stays `running` forever and the member's poll never completes. (G8-01)
- **SM-13.2 (steps 7–8).** There is no JSON Schema for `{answer, insufficient_evidence, cited}`, and `extract_json` versus `complete` is not specified. The "data not instructions" wrapper rule exists only for extraction, not for chunk text in the answer prompt. What is the exact system prompt?
- **SM-13.3 (steps 7–9).** When the LLM returns `insufficient_evidence:true`:
  - Is `answer` the LLM's text or the canned string?
  - Is `evidence` empty, or the cited chunks?
  - Is `cited` ignored?
  - A cited label that was not supplied: reject and re-ask once, then `LLM_INVALID_OUTPUT`, as §4.9.G step 8 says?
- **SM-13.4 (§4.10).** The soft-limit (`SoftTimeLimitExceeded`) and embedding-failure error codes for an agent job: `LLM_FAILED`, `EMBEDDING_FAILED`? Not stated. Nothing writes `failed` with a code when the worker is hard-killed.
- **SM-13.5 (§4.7.7).** Whitespace-only questions, trimming, and the 4000-char limit counted in characters or bytes. A supplied `conversation_id: null` should be accepted, but the text says "if it is supplied → 422".
- **SM-13.6 (D17.4/§4.7.7).** A demoted executive or departed member (owner) can still read their saved answers with executive-only task names and chunk ids. Accepted for MVP answers, not only for Stretch conversations? (G8-11)
- **SM-13.7 (§4.7.7).** There is no "list my questions" endpoint, no expiry (DD-14), and nothing limits queued jobs. Unbounded overlapping jobs are allowed by DD-14. Fine?
- **SM-13.8 (§2.5 diagram).** The diagram calls the LLM before the "enough evidence?" decision and has no zero-chunk shortcut or `NOT_A_MEMBER` failure branch. §4.9.G skips the LLM when no chunks remain.
- **SM-13.9.** The evidence-label date format and a null `evidence_at` ("unknown") are not specified.

---

## Consistency audit

### Card-to-section map (top of Part 4)
- **SM-11–13 cite §4.6.5, which does not exist.** The LLM/embedding interfaces are §4.6.4.
- SM-11–13 also omit §4.8 (agent queue and task), §4.9.C step 7 (embedding step) and the retrieval variables in §4.2.
- SM-06 omits organizations and §4.7.3 (tagged SM-06 in §4.4.3 and §4.7.3).
- SM-09 omits §4.7.3, §4.9.F and the `task_versions` and `task_assignees` tables, which are SM-10-tagged but required.
- SM-08 omits `task_versions` (its SQL joins it) and the `tasks` pg_trgm index.
- SM-03 omits §4.7.6.
- SM-04 uses refresh (map puts it in SM-07). SM-04's "4.8" and SM-07's "4.8.4–4.8.6" overlap.
- SM-14–16 cite only §4.9.I and omit the stretch rows of §4.5.3, §4.7.3, §4.7.7 and the stretch tables in §4.4.3.
- §4.1 layout: "wiki page 6" (AGENTS.md) is a dangling reference.

### Tables and columns (§4.4 vs §4.7/4.9)
- All columns used in §4.9.A/B/E/F/G/H SQL exist in §4.4.3 with the right names.
- **`zoom_notices.org_id`** has no FK.
- **`created_at`** has a DB default on some tables (users, zoom_notices.received_at) and not on others (organizations, memberships.joined_at, meetings, meeting_summaries, tasks, task_chunks, agent_jobs). The mix of defaults versus injected clock is inconsistent.
- **`memberships`**: partial unique index is `UNIQUE (org_id) WHERE is_leader`, valid only as `CREATE UNIQUE INDEX … WHERE`, not as a table constraint.
- **`task_chunks`**: the CHECK is one-directional (`task_id NOT NULL` with `unresolved` is allowed).
- **`meeting_summaries`**: CHECK does not enforce `transcript_id NOT NULL` for `structured`.
- **`tasks.current_version_id`** FK is to a table created later (SM-10) while the column exists from SM-05.
- **`task_versions.processing_seq`**: unnamed sequence.
- **Report** (§4.7.0): `problems` use `{kind, detail}` with no `reason` field. `new_task_count` and `origin_chunk_id` are consistent. §4.7.4 `/reports` items carry no id.
- **ER diagram:** missing `zoom_notices`, `oauth_states`, `outbox`, `organizations→agent_jobs`, `task_chunks→transcripts`, `transcript_jobs→zoom_notices`. `transcripts ||--|| summarization_jobs` implies mandatory on both sides, but a `duplicate`-path transcript never gets one (the second copy is not stored, so OK) and the summarization job is created with the transcript. Acceptable.
- **`created_by` and `host_user_id`** are always equal.

### Enum values
- `job_status`, `agent_job_status`, `summary_kind`, `visibility`, `member_role`, `outbox_status`, `version_source` are consistent across §4.4.1, §4.4.3 and §4.7.
- `assigned_by` (`executive|automatic`), `commitment`, `source`, problem `kind`s and their `reason`s are not in §4.4.1. The DD-9 `unknown` mapping is the only place an extraction `status` enum differs from `completion_state`.
- `zoom.status` in `/me` adds `none`, which has no table counterpart.

### Job step names
- `completed_steps` list (§4.4.3) matches §4.9.C step names exactly. §4.9.C step 8 never says "append `reported`" (SM-05.9).
- The Skeletal handling of `tracked` and `embedded` is undefined.

### Queue, task and message names
- Queues (`transcript.download`, `transcript.summarize`, `agent.answer`) agree across §2.2, §4.4.3, §4.8.1, §4.9.A/B and §4.7.7.
- Celery task names agree where stated (§4.8.1, §4.9.A). The names for summarize and agent are only in §4.8.1; §4.9.B and §4.7.7 omit `task_name`.
- Queue names are singular (`transcript.download`) while the task prefix is plural (`transcripts.`). Easy to mistype; no automated check described.
- `job_id` in message kwargs means three different tables.
- Exchange `jobs` routing keys are not defined (SM-03.1).
- "Exactly three queues" is not literally true at the broker (pidbox, celeryev, native delayed delivery queues).

### Config variables (§4.2)
- Used and defined: `JOB_*`, `RETRIEVAL_*`, `CONTEXT_CHUNK_TOKEN_BUDGET`, `MATCH_CANDIDATE_LIMIT`, `OUTBOX_POLL_INTERVAL_SECONDS`, `TIMEOUT_*`, `WEBHOOK_TIMESTAMP_TOLERANCE_SECONDS`, `ZOOM_*`.
- **`ZOOM_OAUTH_BASE` is not used by the authorize URL.**
- **Used in the doc but not in §4.2:**
  - task time limits (120/150, 600/660, 180/210 s);
  - refresh skew (120 s);
  - state TTL (10 min);
  - outbox batch size (50);
  - the 60% and 5% windowing values;
  - the 100-task cap;
  - the 4000-char question limit;
  - the 3-redo cap;
  - the agent lease.
  
  §4.1 says `config.py` holds "every value in §4.2".
- **Required but unspecified:** a resolver selector (SM-08.6), `LLM_BASE_URL` / `LLM_MAX_OUTPUT_TOKENS`, a batch size for embeddings, and `LLM_MAX_INPUT_TOKENS` without a default.
- `LLM_PROVIDER` and `EMBEDDING_PROVIDER` are defined but no allowed values or dispatch mechanism is given.

### Error codes (§4.10 vs §4.7/4.9)
- All HTTP codes named in §4.7 exist in §4.10.
- **`ACCOUNT_NOT_ACTIVE`** is never named in §4.7.
- **`UNAUTHENTICATED`** is implicit.
- **Missing codes:** add-member target not found or inactive, the 5xx body from the webhook, VTT empty or invalid, and DB failure in the summarize stage.
- **No agent soft-limit code.**
- **`NOT_A_MEMBER` vs `NOT_AN_ORG_MEMBER`:** easy to confuse (403 versus 422).
- 2.7/DD-6 vs §4.6.3: HTTP 401 → non-retriable, but a 401 might be a clock skew case.
- `LLM_INVALID_OUTPUT` for unparseable JSON conflicts with the `LLMError` class in §4.6.4.

### Endpoint paths
- §4.11 cites no endpoint paths, so path mismatches between §4.7 and §4.11 cannot occur. The tests are behavior-based. That also means a test author must infer endpoints from the F-numbers, which are unavailable.
- All endpoints in §4.7 are consistent with §4.3's auth exceptions. `/healthz` is outside `/v1`.
- **List response shape:** the §4.3 convention is `{items, next_cursor}`. `members`, `jobs`, `reports` and `versions` return `{items}` only. Which wins?

### Pagination and shapes
- `GET /meetings/{id}` has `"jobs": {…}` undefined.
- The Chunk `source_meeting` non-null shape is undefined.
- The pre-SM-10 Task shape conflicts (SM-05.13).

### SQL correctness (PG 16 + pgvector)
- §4.9.B INSERT … ON CONFLICT … RETURNING: valid; returns no row on conflict as the text claims.
- §4.9.A `ON CONFLICT (dedupe_key) DO NOTHING RETURNING id`: valid.
- §4.9.E candidates: valid with `pg_trgm`. The GIN index is not usable for this ORDER BY. "Recency" is only a tiebreak, so the text is overstated. It also depends on `task_versions` existing.
- §4.9.G retrieval: valid if the bound parameter is a `vector` (needs pgvector adapter). It is an exact scan since no index exists. `<=>` is hard-coded. The dedupe step is vacuous.
- §4.9.H DELETE … RETURNING and DELETE … USING: valid and match the text. The locking they depend on is inconsistent (SM-09.4).
- §4.9.F pseudocode: `<>` against a NULL base is a defect (SM-10.3); `change_key` collides (SM-10.2).
- §4.8.3 publisher: `FOR UPDATE SKIP LOCKED LIMIT 50` is valid; the "stop batch on error" is a head-of-line risk.
- §4.4.3 DDL fragments are valid. Composite FKs have their `UNIQUE (id, org_id)` targets. `task_chunks` composite FK with NULL `task_id` is unenforced (MATCH SIMPLE), which is the intent. `pgcrypto` is unnecessary for `gen_random_uuid()` on PG16.

### Mermaid diagrams
- §2.2 flowchart: renders; `DB --> PUB` should be bidirectional since the publisher marks rows published.
- §2.4 sequence: renders; saves the report before embedding, contradicting §4.9.C order.
- §2.5 flowchart: LLM is called before "Enough evidence?" and there is no zero-chunk shortcut or failure branch (SM-13.8).
- §4.4.2 ER: missing entities (above).
- §4.8.4 state diagram: missing `running→running` and the exhaustion transitions from `queued` and `retry_wait`.

---

## Parts 1–3 vs Part 4

1. **Part 1 pitch:** "connects to an organization's Zoom account". Part 4 is per-member user-managed OAuth (§4.4.3 `zoom_connections` one per user, §4.6.1, DD-3).
2. **§2.3 #3 and §2.6 worked example** have an executive-only meeting producing an everyone-visible task. Under DD-8 a new task starts with its meeting's visibility, so no pipeline path produces that without a match to an existing task or a manual PATCH.
3. **§2.7** says the final error is "available to the person who added the meeting". §4.7.4 `/jobs` and DD-17 make it meeting-governed (visible to anyone who can see the meeting, not only the creator).
4. **§2.7 and §2.4** say missing or denied content becomes a source-error. §4.6.3/4.9.B retries 403/404 up to 3 times first and writes the entry only at the end.
5. **D11/§2.4 step 4** versus §4.9.D: chunk "built from extracted facts" versus an LLM-written `chunk_text`.
6. **D18** (candidates "by name and existing records") versus §4.9.E (name similarity only).
7. **§2.4 sequence** (report before embedding) versus §4.9.C.
8. **§2.5 diagram** versus §4.9.G (SM-13.8).
9. **§2.6 table** lists saved conversations as owner-only but omits MVP saved answers, which §4.7.7 also makes owner-only.
10. **D6** rejects DB polling, while the outbox publisher polls Postgres every second. Not a strict contradiction, but the stated reason ("polling adds latency and lock contention") applies to it.
11. **Header labels:** "Proposed" is defined as Stretch-tier, but DD-8 is E-I's proposal and is needed in Skeletal.
12. **D10 "any route":** only the webhook route exists.

---

## Verdicts

| Card | Verdict | One-line reason |
|---|---|---|
| SM-01 | Needs minor clarification | Reauth upsert, state consumption, callback response and JWT details missing |
| SM-02 | Needs minor clarification | Zoom meeting-lookup fields and errors, no unregister, org prerequisite ordering |
| SM-03 | Needs minor clarification | Celery topology and quorum facts, publisher poison-row, deauth payload |
| SM-04 | Needs minor clarification | Skeletal/MVP machinery boundary, refresh placement, VTT rules, empty-transcript code |
| SM-05 | Blocked | No provider or structured-output contract, chunk-text semantics, output-size budget, problems persistence |
| SM-06 | Needs minor clarification | Table-staging contradiction, 404/403 matrix expectations, lock rule |
| SM-07 | Blocked | Claim logic strands redelivered jobs, contradicting its own tests; no reaper; time-source ambiguity |
| SM-08 | Needs minor clarification | Prompt/schema absent, SQL depends on SM-10 table, candidate ranking weak |
| SM-09 | Needs minor clarification | Depends on SM-10 tables, lock-order race, no-op/idempotency undefined |
| SM-10 | Needs minor clarification | `change_key` collision, NULL comparison, TOCTOU, no tracking prompt; fixes have safe defaults |
| SM-11 | Needs minor clarification | Provider and pgvector wiring, dimension at migration, no backfill/re-embed procedure |
| SM-12 | Needs minor clarification | Dedupe step vacuous, operator mapping, inline permission rule |
| SM-13 | Needs minor clarification | Stranded `running` job, answer schema/prompt, no claim cap, evidence semantics on insufficient |

No card is Ready as written. SM-03 and SM-06 are the closest.

---

## Top 15 gaps (ranked by rework risk)

**G8-01. Redelivery after a crash is dropped while the lease is live (§4.8.5, §4.9.G step 1).**
- Q: the claim logic says "running + live lease → ACK, do nothing", but RabbitMQ redelivers immediately after a kill, while the lease still has up to 690 s left. The job is stranded in `running`. Should it re-send itself instead?
- Default: on a live lease, do not ACK. Re-send self with `countdown = remaining lease + 1 s`, consuming no attempt. When the lease has expired, reclaim and consume an attempt.

**G8-02. Nothing re-drives a job whose message is gone (§4.8.2, §4.8.5, §4.4.3 locks).**
- Q: after a hard time-limit kill, Celery's default `acks_on_failure_or_timeout` acks the message, and the job stays `running` because workers never poll the DB. Is a lease reaper that publishes through the outbox allowed?
- Default: add a reaper inside the publisher process. It finds `running` rows with an expired lease and re-enqueues via the outbox, with the same attempt accounting.

**G8-03. The LLM contract is incomplete (§4.6.4, §4.9.D, §4.9.E, §4.9.F, §4.9.G).**
- Q: which provider adapter, how is JSON obtained, what are the real JSON Schemas and prompts for the match, track and answer calls, which exception maps unparseable JSON to `LLM_INVALID_OUTPUT`, and what are the `fake_llm` prompt markers?
- Default: one adapter for an OpenAI-compatible HTTP endpoint (`LLM_BASE_URL`), JSON-schema response format, add an `LLMInvalidOutput` exception, and define markers as a leading `[[KIND:extract|match|track|answer]]` line.

**G8-04. Skeletal versus MVP boundary for job machinery and token refresh (card map; §4.9.B step 1; §4.6.1).**
- Q: SM-04 calls `claim_job` and needs refresh, but both are mapped to SM-07. What does Skeletal ship?
- Default: build the full §4.8.5 claim, `finish_attempt` and token refresh in SM-04. SM-07 becomes the failure-injection suite plus deauthorization.

**G8-05. Table and migration staging (§4.4 preamble; SM-06/08/09 dependencies).**
- Q: which tables exist per sprint? The preamble contradicts itself, the role matrix needs meetings/tasks/chunks in Sprint 1, and SM-08 and SM-09 depend on `task_versions` and `task_assignees`.
- Default: create all non-stretch tables except `chunk_embeddings` in migration 001. Add `chunk_embeddings` when SM-11 starts, because it needs `EMBEDDING_DIM`.

**G8-06. What a chunk is (D11, §4.4.3 `extracted`, §4.9.D, output size).**
- Q: is `chunk_text` backend-templated from structured facts or LLM-written? Up to 100 tasks times 2000 chars exceeds typical output limits. What is the output-token budget?
- Default: LLM writes `chunk_text` per §4.9.D. Add `LLM_MAX_OUTPUT_TOKENS`, cap tasks to what fits, treat truncated JSON as `LLM_INVALID_OUTPUT`, and store `extracted` as the source of truth.

**G8-07. Task-version semantics (§4.9.F).**
- Q: `change_key` collides for two chunks of one job on the same task, the NULL base comparison never fires, `unknown` status on a first version has no NOT NULL value, and assignees are union-only.
- Default: `change_key = sha256(chunk_id ‖ task_id)`. Use `IS DISTINCT FROM`. A first-version `unknown` maps to `open`. Automatic assignment is add-only, and executives remove assignees.

**G8-08. Concurrency and lock ordering (§4.5.3, §4.9.H, §4.9.F step 3 vs 5).**
- Q: demotion locks the org row, while visibility change and assign lock only the task row. Eligibility is checked outside the task lock in tracking.
- Default: every role, visibility, assignment and tracking transaction locks the org row first, then the task row. Re-check `assignment_eligible` inside the lock.

**G8-09. Clock source (§4.3 vs §4.8.5, §4.9.G claim, `processed_at`).**
- Q: do lease, retry-eligibility and ordering use the injected `Clock` or the DB `now()`?
- Default: bind `clock.now()` as a parameter in every comparison. DB `now()` only as an unused column default. Tests control the clock.

**G8-10. Summarize time budget and attempt semantics (§4.8.2, §4.9.C).**
- Q: 600/660 s cannot cover up to 100 tasks times (match + track LLM calls) plus embeddings. Does a progress-making attempt count? Are limits configurable?
- Default: make all time limits config variables, raise summarize to 1800/1860 s, persist progress per chunk, and keep 3 attempts regardless of progress.

**G8-11. Authorization seams for derived objects (§4.7.0 report, §4.7.4 `/jobs`, §2.7/DD-17, §4.7.5 Chunk, D17.4).**
- Q: meeting-governed reports and summaries may name task-governed detail. Who can read job errors (creator or meeting-governed)? Can a demoted owner still read saved answers? What does `source_meeting` contain?
- Default: report `problems` carry only kind plus chunk/task IDs and a generic reason, with no names. Job errors are meeting-governed (DD-17). Owner-only answers stay readable. `source_meeting` is the meeting id when visible.

**G8-12. No lifecycle for partial results (§4.9.C, §4.9.E, §4.9.F, §4.4.3).**
- Q: is there ever a re-resolution of unresolved chunks, an embedding backfill, a tracking backfill for skeletal-era tasks, or a re-drive after reauthorization or terminal failure? Where are problems persisted between attempts?
- Default: automatic only. Add a `problems` jsonb on `summarization_jobs` and log gaps in the report. No manual re-drive in this scope, documented as a known limitation.

**G8-13. Retrieval "de-duplicate" is vacuous and the operator is hard-coded (§4.9.G step 4–5, SQL).**
- Q: what does "remove repeats" mean when `chunk_id` is the embeddings PK? How should `EMBEDDING_DISTANCE` map to the operator, and does retrieval use `task_visible_clause`?
- Default: dedupe by `chunk_id` only, as a harmless guard. Map cosine to `<=>`, l2 to `<->`, ip to `<#>`. Build the query from `task_visible_clause` semantics.

**G8-14. Celery and RabbitMQ facts the doc asserts incorrectly or incompletely (§4.8.1–4.8.2).**
- Q: Celery 5.5 enables native delayed delivery with quorum queues, so countdown is not worker-held and extra queues appear. What are the exchange routing keys? How is a quorum queue declared? Does the Queues test scope to application queues?
- Default: use durable classic queues with persistent messages (the DD-13 fallback). Use direct exchange `jobs` with routing key equal to the queue name. Scope queue tests to the three named queues.

**G8-15. Organization onboarding API holes (§4.7.3, §4.5.3, DD-15).**
- Q: how does an executive learn a `user_id`? What if `role:"executive"` is sent to add-member? What are the errors for a non-existent or inactive target? How does `department` get set? Are PUT/DELETE on executives and assignees idempotent?
- Default: add `GET /v1/users/lookup?email=` (member-of-any-org only), accept only `role:"ordinary"` on add (else 422), 404 `NOT_FOUND` for a missing or inactive target, `department` writable by executives, and no-op PUT/DELETE return 200 without creating a version.