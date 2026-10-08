# Goldfish 7 — Round 3 critique of "Project Architecture and Features" (expert technical review)

*Raw report from a fresh, isolated sub-agent session (it had seen neither earlier round). It was given the page after two rounds of revision, plus Exhibits E-H, E-I, E-J and the course `AGENTS.md`. Overall verdict: **Substantial**, with **no Critical defects**: "no unbuildable construct and no direct cross-tenant leak". Skeletal tier: ready (YES). MVP tier: not as written, with three small blockers (R3-04, R3-05, R3-02). See `Review Audit.md` for dispositions.*

---

## Findings (most severe first)

**R3-01 · Substantial · known limitations, `meetings`, registration. Understated impact: a personal meeting ID (PMI) registration silently ingests every meeting held on that ID.**
- **Problem:** The document lists "shared PMIs unsupported" as a known limitation. It implements no guard, and it describes the registration as "one registration with many instances". Registering a host's PMI therefore routes every later recorded and transcribed meeting on that ID to the club. That includes class meetings and 1:1s.
- **Scenario:** A treasurer uses her PMI for club meetings and office hours. She registers it as `everyone`. Next week's recorded 1:1 with a professor is transcribed and stored with everyone visibility. Because DD-8 gives new tasks the meeting's visibility, its tasks are everyone-visible too. This is a disclosure of unrelated private content, not just a routing quirk. PMI is the default link for many student hosts.
- **Fix:** The registration check already holds the connection. Store `pmi` from `/users/me` (the `user:read:user` scope is already requested) in `zoom_connections`. Reject a registration where `zoom_meeting_id == pmi` with a new 422 `PMI_NOT_SUPPORTED`. PLAUSIBLE: the Get-a-meeting `type` field is not a reliable PMI marker, so use `/users/me.pmi`. Confirm the field in the real-host spike.

**R3-02 · Substantial · DD-3, D3, registration step 6, §4.5.3, §4.9.B step 2. The DD-3 deviation is partly justified, but its rationale is wrong for this design and its cost is not stated.**
- **Rationale problem:** DD-3 says that without the host check "the host's later transcript would be routed there". In this design the worker fetches with `meeting.created_by`'s token and only the non-admin recording scope. A non-host registrant therefore gets only a retriable `ZOOM_CONTENT_UNAVAILABLE` and then a source-error entry, never content.
- **The real benefits** are different. `zoom_meeting_id` is globally unique, so the host check prevents squatting (a non-host registering your meeting ID and blocking you). It also gives host consent and a fail-fast error at registration. Those benefits are legitimate, and the deviation is flagged "needs sign-off", but the stated reason is wrong.
- **Undisclosed cost:** An executive-only meeting hosted by an ordinary member cannot be registered as executive-only by anyone. The host gets 403 `EXECUTIVE_REQUIRED`. A non-host executive gets 422 `ZOOM_NOT_HOST`. F10-S01 is therefore unreachable in the common student-org case (secretary or chair hosts).
- **Scenario and leak path:** The host registers the meeting as `everyone`. If an executive does not PATCH it to `executive_only` before the transcript is summarized, every new task is created `everyone` (DD-8). Flipping the meeting later cannot repair those tasks, because task visibility is independent (F17-S02).
- **Fix:** (a) Restate the rationale as squat prevention plus consent. (b) Document the workflow trap and the required order. (c) Add an explicit, executive-initiated option on `PATCH /meetings/{id}/visibility`, for example `apply_to_origin_tasks=true`. It would flip the tasks whose `origin_meeting_id` is this meeting. It is not automatic, so it does not violate F17-S02. (d) Optionally record `host_user_id` separately from `created_by`, so an executive can register on behalf of a consenting member-host.

**R3-03 · Substantial · §4.9.D schema, full-schema validation, validation table. Schema-level limits make the "drop the task" policy unreachable.**
- **Problem:** The full schema carries `minLength:1`, `maxLength:1200`, `maxItems:50/30/10` and so on, and the row "output matches the schema" (whole attempt fails) is checked first. The row "a task with empty name or over-long `chunk_text` is dropped with `task_dropped_invalid`" can therefore never fire. The provider receives the reduced schema without these limits, so nothing constrains the model.
- **Scenario:** A dense task yields a 1,300-character `chunk_text`, or the model emits a 51st task. The whole extraction is `LLM_INVALID_OUTPUT`. All three attempts can fail the same way. The meeting ends `failed`, and a human re-drive can repeat it.
- **Related contradiction:** `jsonschema` does not check `format: date` unless a `FormatChecker` is passed. The `due_date` row says "set to `null`", but a format-checked schema would fail the whole attempt instead.
- **Fix:** Validate only the envelope strictly (types, required keys, enums). Apply per-item limits afterwards. Drop the task and record `task_dropped_invalid`. Truncate or drop extra tasks, todos and assignees with a problem kind. Never fail the attempt for a size overrun. Also add `"type":"string"` beside the bare `{"enum":…}` schemas for strict-mode portability.

**R3-04 · Substantial · `MATCH_CANDIDATE_LIMIT` default 40 + 5. The default contradicts the document's own scale assumption.**
- **Problem:** The document assumes "hundreds of tasks per organization" (no trigram index needed), and also that a reworded task falls out of the candidate list beyond about 45 tasks. Both cannot hold. Trigram similarity is poor at ranking rewordings ("reserve the hall" for "book the venue"), so the top 40 are effectively arbitrary. Past roughly 45 tasks, the cut-off is arbitrary and the most similar candidate is often not offered.
- **Scenario:** An active club produces 10–20 tasks per meeting. After a month, most reworded tasks are not offered and become duplicates. SM-08/F42 degrade silently. The limitation is "accepted", but the stated default makes it the normal case.
- **Fix:** Default `MATCH_CANDIDATE_LIMIT` to a few hundred. Names are short; only send overviews for the top N by similarity. State the token cost. Re-state the limitation with the real threshold.

**R3-05 · Substantial · `ATTEMPT_TIMEOUT_SUMMARIZE_SECONDS=1800`, ack-after-handler, deployment. The attempt ceiling equals RabbitMQ's default `consumer_timeout`.**
- **Problem:** RabbitMQ's default `consumer_timeout` is 30 minutes, checked about every minute. A delivery not acked in time closes the channel with `PRECONDITION_FAILED`. The document acks only after the whole attempt, and the ceiling is exactly 1800 s. The config text also advises raising the ceiling for large meetings, and nothing mentions the broker setting.
- **Scenario:** A large meeting with a ceiling raised to 3,600 s. At 30 minutes the broker closes the worker's single shared channel, so every in-flight delivery on both transcript queues is requeued. Unrelated jobs get duplicate deliveries and recheck churn. Late `ack` calls fail (logged and ignored). Job state stays correct, but the disruption is silent and recurs.
- **Fix:** Put `consumer_timeout` well above the largest ceiling. Add a startup assertion: ceiling < `consumer_timeout`. Consider one channel per consumed queue. *(Simplification note: the DB lease plus sweep already make early-ack safe; F28 is what forces long-held deliveries.)*

**R3-06 · Substantial · §4.6.3 error table row 1, accepted risk. Forced refresh on every 401 rotates the refresh token needlessly.**
- **Problem:** "401 on a call made with a token we believed valid → force one refresh and retry". The document itself says Zoom answers 401 briefly right after the notice. Zoom community reports describe this as 401 with errorCode 300 "not yet available"; a retry after about 5 s succeeds. The token is fine in that case.
- **Scenario:** Nearly every first attempt on a fresh recording rotates the refresh token, and up to 3 times per notice. Each rotation is a chance of the "lost rotated token" failure, which forces re-authorization. That risk is labelled "rare", but this design makes it routine.
- **Fix:** Branch on Zoom's JSON `code`. Refresh only for an invalid or expired token (code 124). Treat code 300 or an unrecognized 401 as `ZOOM_TEMPORARY` with no refresh. Also skip the forced refresh if `access_expires_at` is far in the future.

**R3-07 · Substantial (PLAUSIBLE) · §4.8.3 publisher, `OUTBOX_MAX_PUBLISH_ATTEMPTS`. Publish-timeout classification is unspecified.**
- **Problem:** The pseudocode comment says the publish "raises on nack / unroutable / timeout". Only two except branches exist: connection error (break) and per-message error. With `connect_robust`, a publish during an outage commonly waits for reconnection and then hits the 10 s `asyncio.timeout`, which is neither branch.
- **Scenario:** If the timeout is treated as per-message, every pending row burns one attempt per loop, serially, while holding the batch transaction. A broker outage of a few minutes can drive rows to `failed`. The sweep eventually recovers them, but only after its stale windows. Separately, during an outage the sweep adds a duplicate outbox row per stale job every 120 s because it does not skip jobs that already have a pending row.
- **Fix:** Specify that `TimeoutError` and every `AMQPError` other than `PublishError` (unroutable) and `DeliveryError` (nack) are broker-level: break the batch, back off, and never increment `publish_attempts`. Make the sweep skip jobs with a `pending` outbox row. Decide explicitly whether `DeliveryError` is transient.

**R3-08 · Minor · meeting visibility, §4.5.3 rationale, §4.9.E step 6. Lock-mode inconsistencies.**
- The meeting visibility change takes `SELECT … FOR UPDATE` on the meeting row. This blocks the foreign-key `KEY SHARE` checks of webhook inserts and chunk and transcript inserts, which is the thing §4.5.3 avoids for the organization row. `UPDATE meetings SET visibility` already takes `FOR NO KEY UPDATE`, which conflicts with the `FOR SHARE` in matching. Use that, or no explicit lock.
- The `FOR SHARE` on the meeting during task creation does not change the outcome: either order is linearizable. The prose overstates it. Also, `resolve_as_new` says "read inside this transaction" but not `FOR SHARE`.

**R3-09 · Minor · report redaction, `new_task_count`, `users/lookup`, answers. Information-disclosure nits that contradict the stated guarantees.**
- A `restricted_problem` placeholder tells an ordinary reader of an everyone-visible meeting's report that this meeting touched a task they cannot see. §4.7.0 claims they "cannot learn that an executive-only task exists". Drop redacted entries instead of replacing them.
- `new_task_count` counts tasks created from this summary, including ones now executive-only. Count with `TASK_VISIBLE_SQL` at read time.
- `GET /users/lookup?email=` is open to any executive of any organization, and anyone with an active account can create an organization and so become an executive. That is an enumeration oracle for registered emails plus display names. Add a throttle, restrict it, or list it as a known limitation.
- `GET /questions/{id}` returns `evidence[].task_name` as a snapshot to an owner who may have lost access (part of DD-23).

**R3-10 · Minor · §4.6.4 wire contract, schemas. LLM adapter portability.**
- The request sends `max_tokens`. OpenAI-style reasoning models reject `max_tokens` and require `max_completion_tokens`. Make the parameter name configurable. Reasoning tokens count against it, so `finish_reason=="length"` with empty content must also map to `LLM_INVALID_OUTPUT`.
- Several enums are written as bare `{"enum":[…]}` without `"type":"string"`. Strict modes commonly require a `type`. The meeting title is interpolated into the user message outside a tagged block.

**R3-11 · Minor · long transcripts, §4.9.C step 3. Window index resume conflicts with a window size that changes per attempt.**
- Saved windows are "indexed by window", but window size is `base / 2^(n−1)`, so the boundaries change on every attempt. A retry resumes at the "first window not yet saved", which in the new sizing starts at an earlier offset. Coverage is still complete, but the overlapped span is double-extracted and merged only by exact normalized name. The same shrink also happens after a crash reclaim, not only after truncation. Store `{start_offset, end_offset}` per saved window and resume by offset. Do not re-window on crash retries.

**R3-12 · Minor · stale-index guard, error table, `reembed`. The stale-index guard is crude for small organizations.**
- A percentage threshold with no floor: an organization with 5 older chunks and 1 permanently unembeddable chunk (20%+) blocks every question in that organization. The error-code table says "none has a vector", which contradicts "more than 20%".
- A summarization job that fails permanently at `embedded` leaves its chunks unembedded and `tracked` never runs.
- Add an absolute floor (for example, fail only when missing > max(3, 20%)). Fix the table text.

**R3-13 · Minor · §4.8.2, DD-5, `Restart=always`. No graceful shutdown.**
- On SIGTERM the in-flight attempt is cancelled and nacked, but the lease stays live for 60 s. Redelivery enters the recheck chain until the lease expires, and the reclaim then consumes an attempt (DD-5). Three deploys in a row can fail a summarization job.
- On cancellation (not on crash), release the lease and give back the attempt. Set systemd `TimeoutStopSec` to cover a drain.

**R3-14 · Minor · §4.7.4. Job identity and report edge cases.**
- Job `id` is "unique only together with `kind`", yet `POST …/jobs/{job_id}/retry` identifies a job by `job_id` alone. The `/jobs` cursor holds `(created_at, kind, id)` while ordering is `(created_at, id)`.
- The read-time source-failure report is built for "each failed download job whose transcript was never stored". That is ambiguous when a second file's job failed but another file's transcript was stored.

**R3-15 · Minor · consistency nits.**
- Header says "DRAFT v1 — pre-review" after two review rounds. §4.9.J opens "none is automatic" and then lists an automatic re-drive. §4.9.F step 5 lists `ambiguous` and `tentative` as tracking-time reasons, but §4.9.C step 9 assigns those to validation. `display_name` rules claim "a name cannot carry prompt instructions", but letters and spaces up to 60 characters still can; the real protection is fencing plus mention validation. The question is "fenced as `<question>`" for embedding, so query and chunk vectors would come from differently formatted text. The report `people`/`departments` source is ambiguous. The card map's SM-01 row omits `transcript_jobs`/`outbox`.

---

## Deviation assessment (DD-3, DD-6, DD-22, DD-23)

- **DD-3:** Partly justified, with the cost not honestly stated (R3-02).
- **DD-6:** Justified and honestly stated. It covers permanent errors only; the final error is still exposed; empty transcripts and persistent 401 still retry. No change needed.
- **DD-22:** Justified and honestly stated. It is user-triggered, bounded to 7 days, and limited to one error code. It does reset attempts, so a literal reading of F31-S02 and F36-S02 is violated, which is acknowledged. Only the "none is automatic" wording needs fixing (R3-15).
- **DD-23:** Honest, and consistent with the settled F60 history rule. The cheap way to satisfy both E-H §2 and F60 is to keep the answer text readable and filter the `evidence` list (`task_id`, `task_name`) by current task visibility on read.

## F-number coverage

All F01–F73 map to behavior or a flagged deferral. Conditional, deferred or partial: F09-S01 and F10-S01 (DD-3, R3-02); F31 and F36 (DD-6, DD-22); F13–F15, F22, F59–F65 (DD-21, Stretch); F14-S01 "leave" (the endpoint exists only in Stretch; the MVP covers "relinquish executive status"); F68–F70 (Stretch, Proposed); F03-S02 (satisfied only for OpenAI-shaped endpoints, R3-10); F47-S01 and F49 with no evidence timestamp (DD-4); F07 (depends on the real-host spike). No F-number maps to nothing.

## External claims checked

| Claim | Verdict | Source |
| --- | --- | --- |
| aio-pika `publisher_confirms` is on by default | Correct | aio_pika/exchange.py (GitHub) |
| aio-pika `Exchange.publish(..., mandatory=True, timeout=…)` | Correct. `mandatory` defaults to True; `timeout` exists | aio_pika/exchange.py |
| aio-pika `on_return_raises=True` raises `PublishError` for unroutable; a broker nack raises `DeliveryError` | Correct | aio_pika/exchange.py |
| aio-pika `RobustQueue.iterator()` survives reconnect | Correct | aio_pika/robust_queue.py |
| RabbitMQ TTL + DLX delay queues on classic queues | Correct, with a caveat: classic-queue dead-lettering is at-most-once; the sweep compensates | rabbitmq.com/docs/dlx |
| RabbitMQ `consumer_timeout` | Default 30 min, checked every minute; channel closed and all its deliveries requeued; matches the 1800 s ceiling (R3-05) | rabbitmq.com/docs/consumers |
| PostgreSQL row-lock matrix: `FOR NO KEY UPDATE` vs `FOR SHARE` vs `FOR KEY SHARE` | Correct | postgresql.org/docs/16/explicit-locking.html |
| Foreign-key checks take `KEY SHARE` on the referenced row | Correct (from the RI trigger source; not re-fetched) | PostgreSQL source |
| Session advisory locks survive rollback | Correct | postgresql.org/docs/16/explicit-locking.html |
| `lock_timeout` applies to advisory-lock waits | Plausible; not separately fetched | PostgreSQL docs |
| pgvector `vector` without a dimension, `vector_dims`; operators `<->` / `<#>` / `<=>` | Correct | github.com/pgvector/pgvector |
| Different-dimension distance computation raises an error | Correct (from source); the `embedding_dim` filter keeps it safe | pgvector source |
| psycopg 3 raises `DataError` on `infinity` timestamps; `'epoch'` is loadable | Correct | psycopg.org (adapt) |
| Zoom validation request carries `x-zm-signature`; reply within 3 s; retries at 5/20/60 min; signature message `v0:{ts}:{body}` | Correct | developers.zoom.us/docs/api/webhooks |
| Right after the notice the download answers 401/errorCode 300; retry after about 5 s works | Correct; conflicts with forced refresh (R3-06) | recall.ai blog |
| Whether OAuth Bearer works on `download_url` within 24 h | Unverified (PLAUSIBLE); the real-host spike must confirm | developers.zoom.us blog |
| Zoom refresh tokens rotate, last 90 days; access tokens 1 hour | Correct | developers.zoom.us/docs/integrations/oauth |
| Granular scope names | Plausible; confirm in the spike | Zoom granular scopes docs |
| `app_deauthorized` payload shape | Unverified (already flagged for the spike) | n/a |
| OpenAI-style `max_tokens` | Rejected by reasoning models; `max_completion_tokens` required (R3-10) | help.openai.com |

## AGENTS.md compliance

No violations found. The only mentions of containers are rejections, and the stack follows the course rules. One "would a senior engineer say this is overcomplicated" note: the combination of lease + heartbeat + recheck chain + sweep + redelivery + human re-drive is heavy. It is forced largely by F28 (ack after saved results); R3-05 shows the simpler alternative.

## Overall verdict: Substantial

There are no Critical defects. Permissions, locking, ordering and idempotency mechanisms are sound and consistent with E-H/E-I/E-J. The reviewer traced the lock order, the optimistic-concurrency redo, the fenced writes, the recheck chain and the sweep and found no deadlock, no lost-update path and no SQL that would not run.

The Substantial items are contradictions between the stated intent and the written parameters or validation order (R3-03, R3-04), a policy trap created by a flagged deviation (R3-02), an understated privacy risk with a cheap guard (R3-01), a broker setting that silently caps the document's own tuning knob (R3-05), a Zoom token-handling choice that contradicts the document's own observation (R3-06), and an under-specified failure classification (R3-07). Each is a small edit; none needs a redesign.

**Ready for a coding agent to implement the Skeletal tier (SM-01..SM-06) on a first pass? YES.** Apply first: R3-03, R3-07, R3-06, R3-01 and R3-02.
**Ready for the MVP tier (SM-07..SM-13)? NO, as written.** Three small blockers: R3-04 (the `MATCH_CANDIDATE_LIMIT` default), R3-05 (the `consumer_timeout`/ceiling invariant), R3-02 (the executive-only-meeting-hosted-by-an-ordinary-member decision). With those edits it becomes YES.
