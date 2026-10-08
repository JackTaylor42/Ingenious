# Goldfish 7 — Round 2 critique of "Project Architecture and Features" (expert technical review)

*Raw report from a fresh, isolated sub-agent session (it had not seen round 1). It was given the revised page (asyncio / psycopg / bare-metal stack) plus Exhibits E-H, E-I, E-J and the course `AGENTS.md`. Overall verdict: **Substantial** (down from Critical in round 1). See `Review Audit.md` for the disposition of each finding.*

---

## Findings (most severe first)

**R2-01. Critical. The `-infinity` sentinel for manual task versions will crash psycopg 3.**
- Where: DD-10, §4.9.F "Manual versions", `task_versions.evidence_at timestamptz NOT NULL`.
- Problem: A manual version on a task with no versions gets `evidence_at = '-infinity'`. psycopg 3 raises `DataError` when it loads infinity timestamps into Python `datetime`.
- Scenario:
  1. A task exists but has no version. That is normal: tasks created before SM-10 have none, and any transcript without `recording_start` yields none.
  2. An executive assigns a member. A manual version with `-infinity` is written.
  3. `GET /v1/tasks/{id}/versions` returns 500.
  4. The next meeting mentioning that task builds the `[[KIND:track]]` prompt, which must read the base version's evidence date. That read raises `DataError`. Every attempt fails, so the whole summarization job fails after 3 attempts and tracking is blocked for that task permanently.
- Fix:
  - Make `task_versions.evidence_at` nullable for manual versions with no predecessor.
  - Compare with `COALESCE(evidence_at, 'epoch'::timestamptz)` in SQL, or use a fixed finite sentinel such as `0001-01-01`, and map it to `null` in the API.
  - Add a test that assigns on a version-less task and then runs tracking and the versions endpoint.

**R2-02. Critical. `GET /meetings/{id}/chunks` can expose chunks of tasks the caller may not see.**
- Where: §4.7.4 versus §4.5.1 and `get_visible_chunk`. Also E-H §2 ("chunk access follows the task") and F17-S02.
- Problem: The endpoint is "meeting-governed" and returns "every chunk the meeting produced". Nothing says to apply `TASK_VISIBLE_SQL` to resolved chunks. The Chunk object carries `task_id` and `text`.
- Scenario (the document's own §2.6 worked example):
  1. An executive-only meeting creates the executive-only task "Review sponsor contracts".
  2. The meeting is later made everyone-visible. The task stays executive-only.
  3. An ordinary member calls `GET /meetings/M/chunks` and receives the sponsor chunk text and `task_id`.
  4. `GET /v1/chunks/{id}` on that same chunk returns 404, so the two routes disagree.
  5. The same happens whenever an everyone-visible meeting's chunk was matched to an existing executive-only task.
- Fix:
  - In that endpoint, resolved chunks must pass `TASK_VISIBLE_SQL`; unresolved chunks are governed by the meeting.
  - Return `task_id` only when the task is visible.
  - Add the case to the §4.11 role matrix.
  - Apply the same rule to problems that carry a `chunk_id` of a resolved chunk. The redaction rule in §4.7.0 only covers entries that have a `task_id`.

**R2-03. Substantial. aio-pika does not raise on unroutable mandatory publishes with the document's channel setup.**
- Where: `connection.channel()`, "raises on nack / unroutable", "mandatory … fail loudly", the SM-07 poison-row test.
- Problem: `on_return_raises` defaults to `False`. With it off, an unroutable mandatory message is passed to `return_callbacks`, `publish()` returns normally, and the confirm acks.
- Scenario: An operator deletes `*.retry` to change the TTL, as §4.8.1 itself instructs. The publisher marks rows `published` while the broker drops the messages. Recovery then depends only on the sweep, which republishes to the work queue and not the delay queue. The "poison row becomes `failed`" test can never pass as written.
- Fix: Use `connection.channel(publisher_confirms=True, on_return_raises=True)` and pass `timeout=` to `publish`. Catch `PublishError` and `DeliveryError` separately from connection errors.

**R2-04. Substantial. The sweep and re-check chains can multiply messages without bound.**
- Where: §4.8.3 sweep, `schedule_recheck`.
- Problem: Condition (a) is "queued > 60 s, no pending outbox row". Nothing marks that the sweep already re-published the job, so it re-publishes every 30 s while the job waits. Each duplicate that later meets a `running` job with a live lease spawns a 5-second re-check chain that lasts for the whole run (up to 1800 s).
- Scenario: Two 20-minute summarization jobs occupy the worker and 10 more are queued. Each queued job accrues about 40 copies. When a job starts, its copies each re-check every 5 s, which is hundreds of outbox rows and messages per minute.
- Fix: Add a `last_published_at` (or touch `updated_at`) column that the sweep sets. Re-publish only if the job has not been published within N minutes, using the same interval for (a), (b) and (c). Cap re-check chains. Do not let a re-check re-publish while the lease is live and recently renewed.

**R2-05. Substantial. State changes are not fenced by lease ownership.**
- Where: §4.8.5 `finish_attempt`, `worker_id`.
- Problem: Only the heartbeat checks `locked_by`. `finish_attempt`, step transactions and `completed_steps` writes are unguarded, and `worker_id` is not defined as per-claim.
- Scenario:
  1. Worker A stalls for 70 s. Worker B reclaims the job as attempt 2.
  2. A resumes and writes `retry_wait` plus a retry outbox row over B's `running` state.
  3. B's next heartbeat updates 0 rows, so B cancels itself.
  4. A third delivery arrives. One slow run burns all three attempts.
- Fix: Use a per-claim `claim_token` uuid as `locked_by`. Add `WHERE id=? AND locked_by=:token AND status='running'` to every job-row UPDATE, and treat 0 rows as "lost lease, stop silently". Apply the same to the agent job completion UPDATE.

**R2-06. Substantial. The consumer loop has poison-message and cancellation holes.**
- Where: §4.8.2.
- Problems:
  1. `json.loads` failure or a missing key gives `nack(requeue=True)` after a 1 s sleep, forever. With prefetch 2, two bad messages stall a consumer.
  2. The lease-lost "attempt is cancelled" mechanism is unspecified. `CancelledError` is not an `Exception`, so the message is never acked or nacked, and its prefetch slot leaks.
  3. After a robust reconnect, `ack` and `nack` on the stale channel raise. The exception escapes `handle` and aborts the shared `TaskGroup`, killing every in-flight job.
- Fix:
  - Reject malformed messages without requeue so they go to a dead-letter queue.
  - Cap redeliveries using `message.redelivered` plus a counter in the DB.
  - Ignore and log ack/nack errors, since job state already guards redelivery.
  - Use a separate task per handler, or `except*`, so one failure cannot cancel its siblings.

**R2-07. Substantial. The `EMBEDDING_INDEX_STALE` guard only catches total staleness.**
- Where: §4.9.G step 4, §4.4.3, §4.12.4, DD-11.
- Problem: The guard fires only when no resolved chunk has an embedding for the configured model.
- Scenario:
  1. The model is swapped, the first re-embed batch commits (or one new meeting is processed), and the guard stops firing.
  2. Questions are then answered silently from a tiny subset of chunks.
  3. A mismatch between the agent worker's and transcript worker's environments gives the same result.
  4. The document claims "fail until step 2 finishes". That is false. It breaches E-H's "query and stored vectors compatible" and F03-S02.
- Fix: Store `active_embedding_model` and `active_dim` in a DB settings row that both workers read; or have the guard fail whenever any resolved chunk in the org lacks a vector for the configured model.

**R2-08. Substantial. Empty-transcript handling contradicts itself and Zoom's observed behavior.**
- Where: §2.7 ("after the attempts"), §4.6.3 step 4, §4.10 (TRANSCRIPT_INVALID non-retriable), DD-6, F31.
- Problem: A zero-utterance transcript fails at attempt 1 and permanently writes a "no speech" source-error. The Zoom developer forum reports intermittent empty transcript downloads right after the webhook.
- Scenario: A transient empty download at attempt 1 becomes a permanent source-error entry for a real meeting. E-J F31 requires three attempts for download/storage failures.
- Fix: Add a retriable `TRANSCRIPT_EMPTY`. Retry up to 3 times, and write the "no speech" source-error only on the last attempt. Keep non-retriable handling for oversize only.

**R2-09. Substantial. The Skeletal tier's single attempt will make the real-host checkpoint flaky.**
- Where: Part 4 intro, `JOB_MAX_ATTEMPTS=1`, §4.6.3 401 row.
- Problem: Recall.ai documents 401 (errorCode 300) immediately after `recording.transcript_completed`, and says a retry after about 5 s succeeds. With `JOB_MAX_ATTEMPTS=1`, that becomes `ZOOM_TEMPORARY`, then `failed`, then a source-error entry.
- Scenario: The end-of-Sprint-2 "real transcript lands" gate intermittently fails.
- Fix: Ship retry in SM-04, either by running the 3-attempt policy early or by one in-attempt retry on 401/403/404 after `JOB_RETRY_DELAY_SECONDS`. Also state what a Skeletal redelivery of a `running` job does when no lease or sweep exists.

**R2-10. Substantial. DD-20 only holds if emails are verified, and they are not.**
- Where: signup, DD-1, DD-20, callback.
- Problem: The callback is unauthenticated and bound only to the user who started the state. The email-equality check assumes the app email is genuine.
- Scenario:
  1. An attacker signs up as victim@school.edu, which has not yet registered. No verification exists.
  2. The attacker calls `/zoom/authorize` and sends the URL to the victim.
  3. The victim consents on the real zoom.us page. The emails match, so the connection is stored on the attacker's account.
  4. The attacker registers the victim's meetings as host (the `host_id` check passes) into the attacker's organization and receives the transcripts.
  5. With `ZOOM_REQUIRE_EMAIL_MATCH=false`, no attacker precondition is needed at all.
- Fix: Add email verification before `pending_zoom` can proceed. Better, bind the callback to the authenticated session: redirect to an app deep link and have the app `POST /v1/zoom/complete {code,state}` with its Bearer token. Optionally add PKCE.

**R2-11. Substantial. The assignee "mention" check does not bind the mention to the member.**
- Where: §4.9.D validation table, §4.11 SM-05.
- Problem: The check is only that `mention` occurs in the transcript text. It never checks that the mention matches the display name of the `member_id`. The roster fence only neutralizes `</`.
- Scenario: A participant's Zoom name (or any speech) is crafted. The model sets `member_id=Jordan` and `mention="Alex"` (present in the text), and Jordan is auto-assigned. F41 and F50-S02 call for unambiguous assignment.
- Fix: Require a case-folded name token of `roster[member_id].display_name` to appear in `mention`. Reject if two roster members share that token. Keep applying `commitment=clear`.

**R2-12. Substantial. Report coverage gaps against F45-S01 and E-H §3 "Processing result".**
- Problems:
  1. A download failure has no summarization job, so no report exists. `GET /meetings/{id}/reports` is empty for a source failure, although E-H requires "source … problems" in the result.
  2. `claim_job` marks the job `failed` with `ATTEMPTS_EXHAUSTED` without writing the report, contradicting §4.9.C step 10 "a report always exists". It also does not clear the lease.
  3. `duplicate_transcript_ignored` is appended to a summarization job that may already be `succeeded`. The report was built at step `reported`, so the problem never shows. A concurrent `problems` read-modify-write from two workers can also lose updates.
  4. The data model says problems carry `detail`, but the algorithm says "no free text, `code?`".
- Fix: Build the report at read time from `problems` plus job errors. Use atomic `problems = problems || …`. Add source-failure reporting backed by the transcript job. Write the report in the claim-time failure path too.

**R2-13. Substantial. DD-3 weakens F09 and F10 and is mislabelled as a "stricter default".**
- Problem: E-J says any approved member can register everyone-visible meetings, and any executive can register executive-only ones. DD-3 rejects with 422 `ZOOM_NOT_HOST` unless the registrant hosts the meeting. A club executive who is not the host cannot register at all.
- Scenario: An acceptance run with arbitrary valid executives fails F10-S01.
- Fix: Keep F09/F10 semantics and resolve the download connection by `payload.object.host_id`, falling back to the registrant. If DD-3 stays, list it as a deviation needing sign-off, and say which F09/F10 tests change.

**R2-14. Substantial. Re-drive on re-authorization is both denied and required.**
- Problem: A coder cannot tell which is intended (§4.6.1 says not re-driven; §4.7.2 step 7, §4.9.J, §4.10, DD-22, §4.11 say they are). Also, automatic re-drive resets `attempt_count=0`, which is an automatic restart after a final failure. DD-22's "none is automatic" is false. F31-S02 and F36-S02 say "automatic attempts stop". DD-6 also fails immediately with fewer than 3 attempts, whereas F31 says three attempts total.
- Fix: Delete the contradicting sentence. Document the automatic re-drive as a variance from F31/F36, and bound it (for example, only jobs failed within N days). Note that DD-6 is a deviation.

**R2-15. Substantial/Minor. Locks and connections are held across slow calls with gaps in the spec.**
- Problems:
  - Session-level `pg_advisory_lock` survives rollback. If a cancellation, timeout or pool return leaves the lock on a pooled session, matching for that org stops until the process restarts. Close the connection instead of returning it to the pool on any exception.
  - It is unclear whether the chunk `FOR UPDATE` shares a transaction with the LLM call. If it does, a transaction stays idle for up to 90 s.
  - The publisher holds row locks across up to 50 confirmed publishes with no timeout. A RabbitMQ memory alarm blocks publishers, so the publisher, and with it the sweep, stalls.
  - Pool sizing is unspecified. A task already holding a connection that calls `get_valid_access_token`, which takes its own connection, can deadlock a pool sized to the concurrency.
- Fix: Open the matching transaction only for the apply step; set `timeout=` on publish; size the pool at no less than `3 × concurrency + heartbeats + advisory`; use dedicated connections that are closed on error.

**R2-16. Minor/PLAUSIBLE. Personal meeting IDs, recurring meetings and download-host handling.**
- Problem: Explicit registration of a PMI routes every instance on that ID, including meetings of other clubs, to one organization. `download_url` comes from the API response, but the document does not require a `*.zoom.us` host check before the Bearer token is sent. The `TRANSCRIPT_MAX_BYTES` check happens after the full download.
- Fix: Reject type-4 meetings or require explicit instance registration. Validate the host of `download_url`, and stream with a size cap.

**R2-17. Minor. Extraction, windowing and matching limits that degrade quality or hit timeouts.**
- Problems: Same-name merging conflates distinct tasks ("Send follow-up email" for two people) and drops the earlier `chunk_text`. A 10 MiB transcript means roughly 50 windows at 90 s each, more than 1800 s, and the extraction is saved only after all windows finish, so each attempt repeats the work. `count_tokens = len/4` underestimates non-English text. Matching offers only 40+5 candidates, so in an organization with more than about 45 tasks a reworded task is dropped by trigram ranking and a duplicate task is created.
- Fix: Do not merge by name; let matching deduplicate. Save per-window results incrementally. Derive the max size from the token budget. Include all open tasks in the candidate list.

**R2-18. Minor. Compliance with AGENTS.md.**
- Problems: "Annotated dependencies for auth only" is FastAPI `Depends`, which is dependency injection. Docker Compose and Kubernetes are named in Part 3 and §4.1.1, even as rejected options. `argon2-cffi` hashing runs on the event loop unless wrapped in `asyncio.to_thread`. `LLM_PROVIDER` and `EMBEDDING_PROVIDER` switches with one adapter are speculative generality.
- Fix: Authenticate with an explicit `get_user(request)` call. Offload argon2 with `asyncio.to_thread`. Drop provider switches. Reword the container mentions.

**R2-19. Minor/PLAUSIBLE. Saved single answers stay readable after losing access.**
- Problem: F59-F65 cover conversations, not standalone MVP answers. The document extends F60 to answers; E-H §2 ("previously retrieved executive-only information cannot be reused to bypass current permissions") is in tension with that.
- Settle with: a team ruling on whether single saved answers follow F60.

**R2-20. Minor. Consistency and clarity items.**
- Outbox `routing_key` omits `agent.answer.retry`. The state diagram lacks `running → failed (attempts exhausted on reclaim)`. Cursor sort says `(created_at, id)` but memberships have `joined_at`, transcripts have `stored_at`. §2.7 says the registrant "can always read" jobs but §4.5.2 requires "while still a member". Circular FKs need an `ALTER TABLE` after both tables exist in migration `0001`. `set_qos` with `global_=False` is per consumer, so a worker with two consumers allows up to `2×concurrency` in flight. A history-only tracking version with no `base` has `base.assignees = None`. `X-Request-ID` is echoed without validation. The unsigned-`url_validation` fallback is dead code if Zoom signs the request. The `users/lookup` and `EMAIL_TAKEN` routes together let any executive probe which emails have accounts. `DELETE /meetings` can race a webhook insert and return 500 on an FK error instead of 409.

---

## External claims checked

| Claim | Verdict | Source |
|---|---|---|
| aio-pika `channel()` has `publisher_confirms=True` by default | CONFIRMED | github.com/mosquito/aio-pika (abc.py) |
| "`mandatory=True` raises on unroutable" | **WRONG as written.** `on_return_raises=False` is the default, so `publish` returns normally and the message goes to `return_callbacks` | aio_pika/abc.py and exchange.py |
| aio-pika `publish()` has `timeout`; `mandatory` defaults to True | CONFIRMED | aio_pika/exchange.py |
| `set_qos(prefetch_count, global_=False)`: per consumer, not per process | CONFIRMED | aio_pika/abc.py; rabbitmq.com/docs/consumer-prefetch |
| `connect_robust` reconnects and restores topology | UNVERIFIED (documented aio-pika feature, not fetched) | n/a |
| RabbitMQ per-queue `x-message-ttl`, `x-dead-letter-exchange`, `x-dead-letter-routing-key` | CONFIRMED | rabbitmq.com/docs/ttl; rabbitmq.com/docs/dlx |
| Expired messages dead-letter only at queue head | CONFIRMED (harmless with uniform TTL) | rabbitmq.com/docs/ttl |
| Classic-queue dead-lettering is at-most-once and can lose messages | CONFIRMED (the document compensates with the sweep) | rabbitmq.com/docs/dlx |
| Redeclaring a queue with different arguments fails | UNVERIFIED (well-known PRECONDITION_FAILED) | n/a |
| RabbitMQ 3.12+ on Ubuntu 24.04 | CONFIRMED (3.12.1) | packages.ubuntu.com/noble/rabbitmq-server |
| `postgresql-16-pgvector` on Ubuntu 24.04 | CONFIRMED (0.6.0, so no iterative scans; irrelevant for exact search) | packages.ubuntu.com/noble/postgresql-16-pgvector |
| pgvector `vector` without dimension; `vector_dims`; `<->`, `<#>` (negative inner product), `<=>`; exact search by default; iterative scans since 0.8.0 | CONFIRMED | github.com/pgvector/pgvector |
| `FOR SHARE` conflicts with `FOR UPDATE`; `FOR UPDATE` conflicts with `FOR KEY SHARE`; session advisory locks survive rollback | CONFIRMED | postgresql.org/docs/16/explicit-locking.html |
| `hashtextextended(text, bigint)` | UNVERIFIED (exists since PG 11 but is an internal function; use `hashtext` if portability matters) | n/a |
| psycopg 3 loads `'-infinity'` timestamptz | **WRONG for DD-10.** It raises `DataError` | psycopg.org/psycopg3/docs/basic/adapt.html |
| Zoom signature `v0=`+HMAC-SHA256 over `v0:{ts}:{body}`; headers | CONFIRMED | developers.zoom.us/docs/api/webhooks/ |
| `endpoint.url_validation` is signed (header present) | CONFIRMED | developers.zoom.us/docs/api/webhooks/ |
| Zoom retries only on ≥500 or timeout; 5/20/60 minutes; respond 200/204 within 3 s | CONFIRMED | developers.zoom.us/docs/api/webhooks/ |
| Zoom OAuth: Basic auth, access token 1 h, refresh token 90 days, always use the latest | CONFIRMED | developers.zoom.us/docs/integrations/oauth/ |
| Granular scope `cloud_recording:read:list_recording_files` | CONFIRMED | developers.zoom.us/docs/api/meetings/ |
| `meeting:read:meeting` and `user:read:user` scope names | UNVERIFIED (the document says to confirm in the spike) | n/a |
| Meeting UUID starting with `/` or containing `//` must be double-encoded | CONFIRMED | developers.zoom.us/docs/api/meetings/ |
| 401 right after the notice is transient; a 5 s retry helps | CONFIRMED (third party) | recall.ai/blog/resolving-intermittent-errors-while-downloading-zoom-transcripts |
| Intermittent empty transcript download after the webhook | CONFIRMED (forum report) | devforum.zoom.us |
| `app_deauthorized` payload `payload.user_id` | UNVERIFIED (the document says to verify) | n/a |

## What is solid

- The lock-order argument holds. Task-level work takes org `FOR SHARE` then the task `FOR UPDATE`; role changes take an org lock that conflicts with `FOR SHARE`, so a demotion excludes task-level work. No deadlock cycle found.
- The tracking write is sound: the optimistic `processing_seq` check under the task row lock, the explicit `current_version_id`, and the `change_key` unique constraint make the equal-timestamp rule and F44 achievable.
- The permission design is coherent where it is applied: `TASK_VISIBLE_SQL` is ANDed in the retrieval SQL; filter-before-rank is a plain `WHERE … ORDER BY … LIMIT`; embedding rows carry no authority; composite FKs enforce one organization and one task per chunk. R2-02 is the main place the rule is not applied.
- The webhook is verified before anything else, using raw bytes, constant-time comparison and a uniform 204; the 5xx-only retry semantics match Zoom's docs.
- The outbox-in-the-same-transaction pattern, the dedupe unique keys, and the DLX delay queue with TTL (with the at-most-once loss risk acknowledged and swept) are valid.

## Overall verdict: Substantial

The architecture is coherent and mostly implementable, and most invariants are enforced by schema constraints. Two defects needed correction: R2-01 breaks a documented flow in psycopg 3, and R2-02 contradicts the document's own rule that chunk access follows the task. The remaining findings are reliability gaps in queue and lease handling (R2-03 to R2-07, R2-15), requirement deviations (R2-08, R2-13, R2-14), and one account-linking weakness (R2-10). Each has a localized fix; none needs a redesign.

**Ready for a coding agent on a first pass?** Skeletal: not yet, but close (fix R2-03, R2-09, R2-10, the migration circular-FK note, and the Skeletal `claim_job` semantics). MVP: not yet (first fix R2-01, R2-02, R2-04 to R2-08, R2-11, R2-12, and settle R2-13 and R2-14).
