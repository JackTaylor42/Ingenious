# Goldfish 8 — Round 2 critique of "Project Architecture and Features" (implementation readiness)

*Raw report from a fresh, isolated sub-agent session (a senior software engineer who had not seen round 1), given only the revised page. Verdict: **no card Blocked** (SM-02, SM-08, SM-11, SM-12, SM-13 Ready; the rest Needs minor clarification). See `Review Audit.md` for dispositions.*

---

## Per-card findings (gaps only)

### SM-06 Role-based visibility
1. `get_visible_chunk` serves an unresolved chunk via its meeting; §4.7.5 says `GET /v1/chunks/{id}` uses it; §4.7.4 said `/meetings/{id}/chunks` was "the only place unresolved chunks can be read". Does `/v1/chunks/{unresolved}` return 200 (meeting-governed) or 404? The role-matrix test needs an exact answer.
2. §4.3 gives no behavior for `limit` above 200, `limit` of 0, or a malformed cursor, nor a cursor encoding.
3. `users/lookup`: the status and code for a caller who is an executive of no organization is not given.
4. The Report has `created_at`, but no column supplies it; "newest first" has no sort key.
5. `GET /meetings/{id}/jobs` merges `transcript_jobs` and `summarization_jobs`: how a `job_id` resolves across tables, what `kind` is for summarization, how a cursor works over a merged list.
6. `GET /v1/meetings/{id}` embeds `transcripts[]` and `jobs[]`: unpaged, while §4.3 says every list is paged?
7. The creator exception for `/jobs` contradicts "sub-resource of an invisible meeting → 404"; does the matrix need a creator dimension?
8. No secondary indexes are given for the list queries (minor).

### SM-01 Zoom account connection
1. §4.6.1's last paragraph says jobs that failed `ZOOM_CONNECTION_UNUSABLE` are NOT re-driven after re-authorization; §4.7.2 step 7, §4.9.J, §4.10, §4.11.2, DD-22 and §2.7 say they ARE. Which is right?
2. The SM-01 tests require the re-drive, but the card map omits §4.9.J, and no jobs or outbox pipeline exist in Sprint 1.
3. `get_valid_access_token(user_id)` has no `force` parameter although §4.6.3 and §4.7.4 need a forced refresh on a 401; the lock-timeout error (SQLSTATE 55P03) has no mapped outcome.
4. With `ZOOM_CALLBACK_REDIRECT_URL` set: which failures redirect with `status=denied` and which with `status=error`? Do `INVALID_STATE` and `ZOOM_ACCOUNT_*` redirect at all?
5. "Mark consumed whatever happens next" needs its own committed atomic statement (`UPDATE … WHERE consumed_at IS NULL AND expires_at > now() RETURNING user_id`?).
6. `ON CONFLICT (user_id)` does not cover the `zoom_user_id` UNIQUE violation; assumed caught and mapped to `ZOOM_ACCOUNT_IN_USE`.
7. `expires_in: 3600` is hard-coded while §4.2 has `JWT_EXPIRES_MINUTES`; `/me.zoom.connected` is undefined.
8. `display_name` allows "letters, combining marks, digits"; Python `re` has no `\p{}` — `unicodedata` categories?
9. The required-scope list has no config variable.

### SM-02 Meeting registration
1. A Zoom 403 (for example a missing scope) is unmapped; would use 502 `ZOOM_LOOKUP_FAILED`.
2. `DELETE /meetings/{id}`: the failure code for a visible meeting when the caller is neither executive nor creator is not stated; whether a demoted creator of an executive-only meeting gets 404 or is allowed.
3. Does the 200-character title limit apply to Zoom's `topic`? Over-limit: 422 or truncation? Is de-duplication case-sensitive?
4. The card map for SM-02 omits `memberships`, `MEETING_VISIBLE_SQL` and `get_valid_access_token`.

### SM-03 Zoom notice intake
1. The pseudocode embeds the stuck-job sweep, but the card map assigns the sweep to SM-07.
2. §4.9.A step 2 permits an unsigned `endpoint.url_validation` fallback "if the spike shows" it is unsigned; the SM-03 test says an unsigned request must be 401. Zoom's docs show it is signed, so ship strict-401 only.
3. No code for the 400 invalid-JSON case; the 500 body is not problem+json, contradicting §4.3.
4. A candidate file with no `id`, or a payload missing `object`: skip with 204?
5. The 3-second guarantee depends on pool acquisition time; no pool size or timeout variable.
6. Could not confirm that a `connect_robust` publish raises rather than blocks while disconnected; a per-publish timeout is needed.
7. `LIMIT 50` is hard-coded while §4.2 has `OUTBOX_BATCH_SIZE`.

### SM-04 Transcript download and storage
1. The Part 4 intro says SM-04 ships `claim_job` "with terminal-status handling and one attempt", yet §4.8.5 is one algorithm. With `JOB_MAX_ATTEMPTS=1`, a duplicate delivery of a running job satisfies `attempt_count >= max_attempts`; without the live-lease branch, the job is marked `failed` while worker A is still running it.
2. `JobFailure(code, retriable=True)` for a whole-attempt timeout or unexpected exception has no code; §4.10 has no generic code.
3. Any unexpected exception, including bad JSON in the message body, runs `sleep 1; nack(requeue=True)`; a deterministic exception loops forever at 1 Hz and consumes no attempt.
4. `finish_attempt` and the success-path terminal write do not say they are fenced by `locked_by = me`; a zombie worker could overwrite a running job's state.
5. The source-error message list has no text for an oversized transcript ("no speech" would be false).
6. If a stored transcript exists and a second file's job finally fails, a `source_error` row is still inserted, so `source_status` derives `error` for a meeting that has a transcript.
7. VTT cue settings after the end time and non-numeric cue identifiers are unspecified.
8. `worker_id` format is unspecified (trivial).

### SM-05 Structured summary and task chunks
1. The wire contract for the LLM adapter is not given (endpoint paths, `response_format` object, auth header, `max_tokens` vs `max_completion_tokens`, embedding result order).
2. The full JSON Schema "sent to the provider": strict structured-output modes commonly reject `format`, `minLength`, `maxItems`; send a reduced schema and validate the full one locally?
3. Which library validates? None listed (`jsonschema` absent; Pydantic is restricted to request bodies).
4. Problem shape: §4.4.3 says `{…, detail}`; §4.9.C step 9 says `{…, code?}`; §4.7.0 says "no free text".
5. Problems found at the `extracted` step occur before any chunk or task exists and have no ID; the de-duplication key is undefined for them; redaction is keyed on `task_id`.
6. §4.9.D validation and §4.9.F step 5 both claim to emit `assignment_not_applied` for tentative and ambiguous cases. Which stage emits it?
7. The intro says a step with its flag off, including `MATCHING_ENABLED`, "is recorded as complete without doing anything"; step 5 says `MATCHING_ENABLED=false` runs `resolve_as_new`.
8. `LLM_MAX_*` are required "once SM-05 is enabled", but there is no SM-05 flag.
9. The prompt gives `recording_start` as a date, but `transcripts.evidence_at` may be NULL — what is sent then?
10. Windowing: an utterance larger than a window is unhandled; where is the halved size persisted?
11. Merge: `chunk_text` comes from the later entry only while `todos` and `assignees` are unioned.
12. In Skeletal, the Task object's `due_date`, `todos` and `assignees` come only from SM-10 versions (read as intentional).

### SM-07 Resilient processing
1. The `claim_job` exhaustion path bypasses `finish_attempt`: no `final_error_detail`, no lease clearing, no source-error entry, no report or `job_failed` problem — contradicting "a report always exists".
2. Sweep (a): a `queued` job older than 60 s with no pending outbox row is re-published every 30 s; under a long backlog each queued job gets a duplicate every 30 s, and each duplicate of a running job starts its own re-check chain. The query for "no pending outbox row" is unindexed and the timestamp for "queued for more than 60 s" is undefined.
3. `app_deauthorized` is compared to `authorized_at` with "newer than", but which event field is not stated.
4. Re-drive resets `attempt_count`, but `max_attempts` is fixed at insert; jobs created under a different `JOB_MAX_ATTEMPTS` keep the old value.
5. The delay queue's `x-message-ttl` is baked at declare time; how do tests that set `JOB_RETRY_DELAY_SECONDS` to a fraction of a second avoid PRECONDITION_FAILED? Is it an int or a float?
6. Where does the heartbeat's "cancel the attempt" mechanism live relative to `asyncio.timeout`?
7. A lost-lease attempt that gets cancelled calls no `finish_attempt` — intended?
8. `duplicate_transcript_ignored` appended to a job already `succeeded` never reaches the report; is the report rebuilt?
9. Concurrent appends to `problems` need an atomic concatenation or a row lock.

### SM-08 Task matching
1. No lock timeout for the advisory wait; a hung holder blocks the whole organization; each match holds two pool connections; pool sizing undefined.
2. With zero candidates, do we still call the LLM?
3. For `decision: new`, a non-null `task_id` is unaddressed.
4. The meeting's visibility is read "inside the transaction" for new tasks, but no `FOR SHARE` is specified and the meeting visibility change takes no lock; a flip racing with `resolve_as_new` can leave a new everyone-visible task.
5. The card map omits `task_versions`, the flags and the prompt-safety rules.

### SM-09 Executive controls
1. A manual version for a task with no version carries `evidence_at = '-infinity'`; psycopg 3 raises `DataError` when loading it, and it breaks ISO-8601 serialization of `GET /tasks/{id}/versions` and the base query. **This is a defect.**
2. `PUT /executives/{user}` has no response body.
3. Meeting visibility change: no lock order stated although §4.5.3 says every visibility-touching transaction follows it.
4. Demotion cleanup: do tasks get locked in ascending ID order even though the org lock already excludes everything?
5. An org-row `FOR UPDATE` conflicts with the `FOR KEY SHARE` locks FK checks take on `organizations` for every insert referencing it; `FOR NO KEY UPDATE` would be preferable.
6. The map omits the meeting `PATCH /visibility`.
7. Before SM-10 is on, a manual version already sets `current_version_id`, conflicting with "tracking fields null before SM-10".

### SM-10 Task tracking
1. `-infinity` as above.
2. "The first version of a task is always written": if `base` is None because every existing version is newer than the chunk, is a history-only version written?
3. The "no valid new assignee" check runs before the lock; validity is only re-read inside it.
4. The track, match and answer response schemas are prose only.
5. The order in which chunks of one job are tracked matters for the same-task tie rule and is not stated.
6. Whether `todos` replaces or merges is not stated.
7. The `task_versions.assignees` element type is not stated.

### SM-11 Embedding
1. How a Python list becomes a `vector` parameter (wrap in `pgvector.Vector`; register the adapter in the pool configure hook).
2. `EMBEDDING_DIM` has no default; required whenever `EMBEDDING_ENABLED` is true or the agent worker starts?
3. `reembed` batching, ordering and concurrency with live workers are described only in prose.

### SM-12 Retrieval
1. The `ORDER BY` has no tie-breaker (add `, c.id`); the property test against brute force would be flaky.
2. The guard conditions are specified in prose only.
3. The stale-index error could reveal to an ordinary member that resolved chunks exist (acceptable).

### SM-13 Questions and answers
1. `ATTEMPT_TIMEOUT_ANSWER_SECONDS` expiring has no failure code.
2. Does the agent worker use `run_job`?
3. The success write clears `locked_until` but not `locked_by`.
4. An `answer` over 2,000 characters triggers the re-ask?
5. The agent job's failure write is not spelled out.
6. `retry_wait` does not exist for agent jobs, yet the sweep covers them.

---

## Consistency audit (summary)

**Hard contradictions found:** (1) §4.6.1 vs §4.7.2/§4.9.J/DD-22 on re-drive; (2) §4.5.2/§4.7.5 vs §4.7.4 on unresolved chunks by ID; (3) §4.9.C intro vs step 5 on `MATCHING_ENABLED`; (4) `problems` shape across §4.4.3, §4.9.C, §4.7.0; (5) `'-infinity'` vs psycopg `DataError` and the ISO-8601 API; (6) the outbox `routing_key` list omits `agent.answer.retry`; (7) §2.7 "after the attempts" vs `TRANSCRIPT_INVALID` non-retriable; (8) `JOB_MAX_ATTEMPTS` default 3 vs "Skeletal ships 1" with §2.4 and D9 stating three attempts; (9) `expires_in: 3600` vs `JWT_EXPIRES_MINUTES`; (10) the creator exception for `/jobs` vs "sub-resource → 404".

**Names, columns, enums, queues:** table and column names in SQL, pseudocode and API shapes match §4.4.3 apart from the two defects above; enums match; `completed_steps` identical in §4.4.3 and §4.9.C; queue names consistent across sections; the ER diagram omitted several FKs; the Job object showed `kind` only as `"download"`.

**Card-to-section map:** SM-11–13 cited "§4.9.C step 7" (embedding is step 6); SM-01 omitted §4.9.J; SM-02 omitted `memberships`, the token function and `MEETING_VISIBLE_SQL`; SM-03 included the SM-07 sweep; SM-04 omitted §4.6.1 and the read endpoints; SM-05 omitted `/chunks` and `/reports`; SM-08 omitted `task_versions` and the flags; SM-09 omitted the meeting `PATCH /visibility`.

**Config:** constants used but not in §4.2 (sweep period/threshold/purge age, `lock_timeout`, pool settings, publisher batch size, the scope list); `LLM_MAX_*` and `EMBEDDING_DIM` required-ness undefined; libraries used but unlisted (`pydantic-settings`, `email-validator`, a JSON-Schema validator).

**Error codes:** the webhook 400 had no code; `GET /zoom/connection` 404 unnamed; the whole-attempt timeout code missing; webhook 400/500 bodies not problem+json.

**SQL / algorithms:** the §4.9.B insert, §4.9.E candidate `UNION`, §4.9.G claim, §4.9.H `DELETE … USING … RETURNING`, publisher `SKIP LOCKED` and the partial unique index run as claimed; the DDL needs ordering care for the circular FKs and the sequence; `'-infinity'` fails at the Python layer; the search SQL needs a `pgvector.Vector`-wrapped parameter; `claim_job` terminates but its exhaustion path leaves a lease and no error detail; a poison message requeues forever; the lock order is consistent between §4.5.3, §4.9.F and §4.9.H; the state diagram lacked a `running → failed` edge.

**Diagrams vs text:** §2.5 "no → insufficient" saves canned text, but §4.9.G step 8 keeps the model's text; §2.2 shows three queues while the six-queue topology is in §4.8.1.

## Verdicts

| Card | Verdict | Reason |
| --- | --- | --- |
| SM-01 | Needs minor clarification | re-drive contradiction; `force` refresh; callback redirect mapping |
| SM-02 | Ready | unmapped Zoom 403; delete-permission edge |
| SM-03 | Needs minor clarification | sweep and topology scope; unsigned-validation fallback; 400 code; publish-while-down |
| SM-04 | Needs minor clarification | `claim_job` branch boundary; no timeout code; poison nack loop; fencing |
| SM-05 | Needs minor clarification | wire contract, schema subset, validator library, problem shape, flag semantics (all have safe defaults) |
| SM-06 | Needs minor clarification | `/chunks/{id}` unresolved contradiction; pagination edges |
| SM-07 | Needs minor clarification | exhaustion path, sweep storm, test queue arguments, deauth timestamp field |
| SM-08 | Ready | meeting-visibility lock and pool sizing |
| SM-09 | Needs minor clarification | `-infinity`, PUT response, meeting visibility lock |
| SM-10 | Needs minor clarification | `-infinity` defect; first-version ambiguity |
| SM-11 | Ready | pgvector parameter wrapping; `EMBEDDING_DIM` required-ness |
| SM-12 | Ready | add an `ORDER BY` tie-breaker |
| SM-13 | Ready | timeout failure code; `run_job` use |

No card is Blocked.

## Top 10 remaining gaps (by rework risk)

1. **`-infinity` evidence sentinel** — psycopg 3 raises `DataError`; default: store `'epoch'`, render as `null`, UTC session time zone. A defect, not taste.
2. **Failure paths in the job runtime** — missing code for timeout/unexpected exception; exhaustion path skips detail/lease/source-error/report; fencing by `locked_by`; poison-message cap.
3. **SM-04 versus SM-07 boundary** — which branches of `claim_job`, topology, `schedule_recheck`, heartbeat and sweep SM-04 ships; a wrong guess makes a duplicate delivery fail a live job.
4. **Re-drive on re-authorization** — in or out; SM-01 ships the SQL.
5. **Unresolved chunks over `/v1/chunks/{id}`** — default yes (meeting-governed); fix the §4.7.4 wording.
6. **Problems data model** — exact record shape, id-less problems, who emits `assignment_not_applied`, late appends, report `created_at`/sort key.
7. **LLM and embedding wire contract and validation library** — OpenAI-style shapes with a reduced provider schema and local full-schema validation via `jsonschema`.
8. **Stuck-job sweep** — define "no pending outbox row" and "queued for more than 60 s"; avoid the duplicate flood; bound re-check chains (add a `last_enqueued_at`).
9. **Feature flags and config semantics** — skip vs switch; when `LLM_*` and `EMBEDDING_DIM` are required; `JOB_MAX_ATTEMPTS` per tier; re-drive refreshes `max_attempts`.
10. **Test infrastructure and pgvector parameters** — fresh vhost per test session; float `JOB_RETRY_DELAY_SECONDS`; wrap embeddings in `pgvector.Vector` and register the adapter.

## Parts 1–3 against Part 4

1. §2.7 said an empty or denied transcript gets its source-error "after the attempts"; Part 4 made `TRANSCRIPT_INVALID` non-retriable.
2. §2.7 and §2.4 state three attempts; Skeletal shipped one and Part 2 did not say so.
3. D3 said "a member registers" a meeting; DD-3 restricted it to the Zoom host.
4. D6 said the chosen design polls PostgreSQL "in one place"; Part 4 adds a sweep inside the publisher that also scans job tables.
5. §2.7's re-authorization re-drive matched §4.7.2/§4.9.J/DD-22 but contradicted the stale §4.6.1 paragraph.

## Can I start Sprint 1 and Sprint 2 now?

Yes for Sprint 1 (SM-06, SM-01, SM-02) with about eight small defaults taken. Mostly yes for Sprint 2 (SM-03, SM-04), also on defaults, but one item would cost real rework if guessed wrong: the SM-04 versus SM-07 boundary for `claim_job`, the lease and the `.retry` topology (touching also the missing timeout/exception code). Everything else can be resolved with the listed safe defaults; `-infinity` will not bite until SM-09 but is a certain defect and should be fixed in the document before then.
