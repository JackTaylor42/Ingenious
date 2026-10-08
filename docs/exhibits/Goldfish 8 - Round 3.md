# Goldfish 8 — Round 3 critique of "Project Architecture and Features" (implementation readiness)

*Raw report from a fresh, isolated sub-agent session (a senior software engineer who had seen neither earlier round), given only the page. Verdict: **no card Blocked**; SM-02, SM-03, SM-08, SM-09, SM-11, SM-12 and SM-13 Ready; SM-01, SM-04, SM-05, SM-06, SM-07 and SM-10 Needs minor clarification. Sprint 1 and Sprint 2: "Yes, with the stated safe defaults". See `Review Audit.md` for dispositions.*

---

## Per-card gaps

**SM-01.** (1) `ZOOM_REQUIRED_SCOPES`: the callback hard-fails if any required scope is missing, and the three listed scopes may not include whatever authorizes the file download — safe default: require exactly the three, ignore extras, amend after the spike. (2) §4.7.2 steps 6–7: are the upsert, user→`active` and re-drive one transaction? Safe default: one transaction after the HTTP calls.

**SM-02.** (1) A 401 that persists after a forced refresh returns 409 `ZOOM_CONNECTION_UNUSABLE` at registration while DD-6 and §4.6.3 call the same situation temporary — safe default: 502 `ZOOM_LOOKUP_FAILED`. (2) The request body shows `visibility` without `?`: required? Safe default: required, else 422.

**SM-03.** (1) `last_enqueued_at`: the text says every outbox row sets it, but the job INSERT never says so, and NULL is never defined (see R3G8-04). (2) `asyncio.timeout` expiry in the publisher is neither "connection error" nor a listed per-message error; a long broker memory alarm could push healthy rows to `failed` after 10 attempts — safe default: treat a timeout as connection-level.

**SM-04.** (1) The host rule "ends in `.zoom.us`" rejects the document's own example `https://zoom.us/rec/download/…` and gives `fake_zoom` (local http) no way through (R3G8-05). (2) The transcript worker "refuses to start" without `LLM_MAX_*`, but it consumes `transcript.summarize`, which has no handler until Sprint 3 — register only handlers that exist and validate `LLM_*` only then. (3) What does a cancelled in-flight message do on SIGTERM, ack or nack? Safe default: `nack(requeue=True)`. (4) The source-error insert is a read-then-insert ("unless a transcript is stored") under READ COMMITTED; it can race the store transaction that deletes source errors, and `source_status` gives `error` precedence over `stored` — safe default: `pg_advisory_xact_lock(hashtextextended(uuid,0))` in both transactions.

**SM-05.** (1) Window size depends on the attempt number but saved windows are "indexed by window" and resume at the first unsaved index; after a shrink, or after a re-drive resets `attempt_count`, saved indices point at different text spans (R3G8-01). (2) The schema carries `minLength`/`maxLength`/`maxItems` and any violation fails the whole attempt, while the validation table says an over-limit or empty task is dropped; `format: date` has the same conflict (R3G8-02). (3) There is no ordinal column, yet ordering by "extraction index" and `problems.ordinal` need a defined space (R3G8-03). (4) The `count_tokens` fallback is `len/4` in one place and `len/3` in the other — safe default `/3`. (5) `meeting_summaries.metadata` is specified only for `source_error`; populate the registration keys on both kinds. (6) `max_tokens` is rejected by some "OpenAI-style" models, which want `max_completion_tokens` — send `max_tokens` behind one constant. (7) `task_chunks.extracted` has no schema — store the validated extraction task object minus `chunk_text`.

**SM-06.** (1) `require_executive` / `require_leader` return `EXECUTIVE_REQUIRED` / `LEADER_REQUIRED` for a non-member, but org-path routes must give `NOT_A_MEMBER` (R3G8-06). (2) The nested-IDOR test needs by-ID child routes for summaries, jobs, reports, chunks and versions, but only `transcripts/{id}` and `jobs/{id}/retry` exist (R3G8-08). (3) The SM-06 card map omits `authenticate()`, JWT and the login, and the §4.3 conventions.

**SM-07.** (1) The sweep has no SQL; `last_enqueued_at < now() − 120 s` is NULL for never-stamped rows; the 60 s grace is hard-coded; `agent_jobs` has no `retry_wait` or `next_eligible_at`, so predicate (b) does not apply to them (R3G8-04). (2) The re-drive path has no `kind`, but job IDs are said to be unique only together with `kind` — look the ID up in both tables scoped by `meeting_id`. (3) The deauthorization payload field and signature are unverified; `event_ts` is ms and `authorized_at` is `timestamptz`; if `payload.user_id` is absent, log and return 204. (4) `fail_job` builds the report with a `job_failed` entry; a later problem append "rebuilds from `problems`", which has no `job_failed`, so the rebuild drops it — rebuild as problems plus `job_failed` while the status is `failed`.

**SM-08.** (1) A session-level `SET lock_timeout='120s'` stays on the pooled connection when it is returned on success (only the error path closes it) — `RESET lock_timeout` in the `finally`. (2) `resolve_as_new` reads the meeting visibility without the `FOR SHARE` that `match_chunk` uses, reopening the DD-8 race — `FOR SHARE` in both.

**SM-09.** Only R3G8-06 (non-member error code on org-path executive and leader routes).

**SM-10.** (1) "Ascending chunk order (their extraction index)" has no backing column (R3G8-03). (2) §4.9.F step 5 lists `ambiguous` and `tentative` as tracking-time `assignment_not_applied` reasons; §4.9.C step 9 says tracking emits only `ineligible_for_visibility` and `not_a_member`; the §4.7.0 example shows `tentative` with a `task_id` — safe default: follow step 9.

**SM-11.** (1) `EMBEDDING_INDEX_STALE` is "none has a vector" in §4.10 but a fraction rule in §4.9.G and §4.2 — fraction rule. (2) `EMBEDDING_DISTANCE` is not stored with the vectors, so a metric change without a model change is silent — document it as part of "same model".

**SM-12.** The stale guard has no SQL, the "10 minutes" grace is hard-coded and the denominator can be zero — add `EMBEDDING_STALE_GRACE_SECONDS`; a zero denominator means pass.

**SM-13.** (1) §4.7.7 does not say `agent_jobs.last_enqueued_at` is set at insert. (2) The "attempt cap reached and not terminal" failure has no claim token but the failure write is fenced on `locked_by = :claim_token` — use an unfenced `WHERE status IN ('queued','running')` update for this one path. (3) "Embed the question (fenced as `<question>`)" is ambiguous — embed the raw trimmed question and fence it only in the answer prompt. (4) What happens if the answer exceeds 2000 characters? Treat as `LLM_INVALID_OUTPUT` and re-ask once.

---

## Consistency audit (summary)

**Definite contradictions:** `EMBEDDING_INDEX_STALE` meaning (§4.10 vs §4.9.G/§4.2); `count_tokens` fallback `/4` vs `/3`; the SM-05 test "same-name tasks merged" vs §4.9.D "Not merged" within one extraction; the §4.9.D schema limits vs the per-task drop rule vs "bad date → null"; the §4.6.3 host rule vs the document's own example; `require_*` vs §4.3 rule 3; child-ID routes in the IDOR tests vs the routes that exist; DD-19 ("halves if output is truncated") vs §4.9.D (halves every attempt whatever the failure); DD-6 / §4.6.3 (a persistent 401 is temporary) vs registration step 6 (409 `ZOOM_CONNECTION_UNUSABLE`), with Part 2 and D9 saying "three attempts" without DD-6's immediate failures; which stage emits `tentative`; Part 2.6 "Reports never leak" vs `new_task_count` and ordinal-only problems; `ordinal` used by §4.9.F and `problems` but absent from §4.4.3.

**Names, enums, config:** enum values, step names, queue and routing-key names and delay-queue arguments are consistent. `ZOOM_REDIRECT_URI` and `ZOOM_CALLBACK_REDIRECT_URL` are different things with near-identical names. Used but not configurable: the sweep's 60 s grace, the stale guard's 10 minutes, the `lock_timeout` values, schema caps other than `EXTRACTION_*`. Startup-required variables are never tabulated per process. `HISTORY_*` is unused until Stretch.

**Error codes and endpoints:** every code used is in §4.10 apart from the `EMBEDDING_INDEX_STALE` meaning conflict; paths match across §4.7, §4.9.J, §4.6.1 and §4.12. §4.3 listed `/healthz` under the `/v1` exceptions though it lives outside `/v1`, and omitted `/readyz`.

**Card map:** omissions — SM-07: §4.7.4 (retry endpoint contract); SM-10 and SM-13: §4.9.D; SM-12 and SM-13: §4.5 (`TASK_VISIBLE_SQL`); SM-06: §4.3 and §4.7.1. The §4.9.J header said "SM-07 / SM-02" but the map also assigned it to SM-01.

**SQL:** all DDL and DML run on PostgreSQL 16 + pgvector via psycopg 3 (including composite and deferrable FKs with nullable columns, the partial unique index, the two-way CHECK, the unconstrained `vector` column with `vector_dims` CHECK, the `UNION` of parenthesized `ORDER BY … LIMIT` selects, `n * interval '1 second'`, `DELETE … USING … RETURNING`, `hashtextextended`). Cosmetic: some snippets use `:name` placeholders where psycopg needs `%(name)s`; jsonb parameters need the `Jsonb` wrapper.

**Algorithms:** no non-terminating path (tracking redo capped at 3, outbox publish attempts at 10, windows finite, the re-check chain ends on a terminal state or an expired lease). Lock order consistent (organization row, then tasks ascending; matching takes chunk then meeting only). The §4.8.4 diagram matches the claim pseudocode. Pseudocode sloppiness: `run_job` takes `attempt` as a function while `Claimed(attempt=…)` is a number; the heartbeat's stop condition is not stated. The Skeletal `resolve_as_new` lacked the meeting `FOR SHARE`.

**Mermaid vs text:** §2.5 node Q12 is labeled "(no LLM call)" but the Q10→Q12 path did call the LLM; §4.4.2 `task_chunks ||--o| chunk_embeddings` should be one-to-many since the primary key includes the model; §2.2 shows three queues while Part 4 has six (cosmetic).

**Parts 1–3 vs Part 4:** §2.4 item 8 said reports hold "no names" but the report carries title, people and departments; DD-6 is not reflected in D9 or §2.7.

## Verdicts

| Card | Verdict | Reason |
| --- | --- | --- |
| SM-01 | Needs minor clarification | scope list unconfirmed; callback transaction boundary |
| SM-02 | Ready | 401 handling conflict has a one-line default |
| SM-03 | Ready | set `last_enqueued_at` at insert; classify publisher timeouts |
| SM-04 | Needs minor clarification | download-host rule; worker start-up/handler staging |
| SM-05 | Needs minor clarification | windowing, schema vs drop rules, ordinal (single-window defaults let work proceed) |
| SM-06 | Needs minor clarification | non-member error code; missing child routes |
| SM-07 | Needs minor clarification | sweep NULL semantics; re-drive route kind |
| SM-08 | Ready | two small lock hygiene fixes |
| SM-09 | Ready | only the non-member error code |
| SM-10 | Needs minor clarification | ordinal column; which stage emits which reason |
| SM-11 | Ready | the STALE definition conflict is resolvable from §4.9.G |
| SM-12 | Ready | constants for the stale-guard grace |
| SM-13 | Ready | small points on the fence for the cap path and question fencing |

None are Blocked.

## Top 8 gaps

1. **R3G8-01. Windowed extraction cannot resume safely** (§4.9.C step 3, §4.9.D, DD-19, §4.9.J). Safe default: store `{window_chars, spans, result}` per saved window; key the shrink level on a value stored in `extraction`, not `attempt_count`; on mismatch discard saved windows.
2. **R3G8-02. Schema vs per-task drop vs date format.** Safe default: validate only the envelope with `jsonschema` (no `FormatChecker`); validate each task individually and drop with `task_dropped_invalid`; parse dates in code; truncate to `EXTRACTION_MAX_TASKS` recording a problem.
3. **R3G8-03. `task_chunks.ordinal` missing.** Safe default: `ordinal int NOT NULL`, `UNIQUE (summary_id, ordinal)`, defined as the index in the merged, pre-drop list; run member and mention validation once on the merged list.
4. **R3G8-04. `last_enqueued_at` initialization and NULL semantics.** Safe default: every INSERT sets it to `now()` with its outbox row; sweep predicates use `IS NULL OR < now() − SWEEP_STALE`; make the 60 s grace a config value.
5. **R3G8-05. Download host allowlist.** Safe default: accept `host == "zoom.us" or host.endswith(".zoom.us")`, `https` required; add `ZOOM_DOWNLOAD_ALLOWED_HOSTS` and an `ALLOW_INSECURE_DOWNLOAD` flag for tests only.
6. **R3G8-06. Non-member error code on guarded org-path routes.** Safe default: `require_member` first, then the role check.
7. **R3G8-07. Report leakage of hidden-task existence** (`new_task_count` and ordinal-only problems shown unredacted). Safe default: compute `new_task_count` at read time over tasks the viewer may see; show ordinal-only problems as kind and reason only.
8. **R3G8-08. By-ID child routes referenced but not defined.** Safe default: no new routes; restrict the IDOR test to `transcripts/{id}` and `jobs/{id}/retry` plus list queries that filter by `meeting_id`.

## Closing

Could Sprint 1 (SM-06, SM-01, SM-02) and Sprint 2 (SM-03, SM-04) start now without asking anything? **Yes, with the stated safe defaults.** R3G8-04, R3G8-05, R3G8-06 and R3G8-08 should be written down and applied; R3G8-01, R3G8-02 and R3G8-03 only bite in Sprint 3 and later. The single item most likely to break a Sprint 2 deliverable as written is R3G8-05 (the `.zoom.us` host rule would reject Zoom's own example download URL, so the real-host checkpoint would fail, with no override for `fake_zoom`). R3G8-04 is the cross-cutting item most likely to cause silent stuck jobs once the sweep ships.
