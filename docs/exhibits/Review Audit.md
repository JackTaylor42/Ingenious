# Review Audit — "Project Architecture and Features"

How the architecture page was critiqued and revised. Raw critiques: [Goldfish 7 — Round 1](Goldfish%207%20-%20Round%201.md), [Goldfish 8 — Round 1](Goldfish%208%20-%20Round%201.md), [Goldfish 7 — Round 2](Goldfish%207%20-%20Round%202.md), [Goldfish 8 — Round 2](Goldfish%208%20-%20Round%202.md). Round 3: [Goldfish 7](Goldfish%207%20-%20Round%203.md), [Goldfish 8](Goldfish%208%20-%20Round%203.md).

**Process.** Each Goldfish was a fresh, isolated sub-agent session given only the files named for it — Goldfish 7 (expert technical reviewer): the page plus Exhibits E-H, E-I, E-J; Goldfish 8 (senior software engineer): the page alone, to test whether it is self-sufficient. Neither was told how the page was produced. All prompts carried the course rule *no code* for the earlier proposal stage; Part 4 includes schemas and API contracts because the assignment requires them.

## Summary

| Round | Reviewer | Verdict | Findings |
| --- | --- | --- | --- |
| 1 | Goldfish 7 | **Critical** | 29 (3 Critical, 17 Substantial, 9 Minor) |
| 1 | Goldfish 8 | **Blocked** (2 of 13 cards Blocked, 11 Needs minor clarification) | ~120 card-level gaps, 15 ranked, plus a consistency audit and 12 Parts 1–3 contradictions |
| 2 | Goldfish 7 (fresh) | **Substantial** | 20 (2 Critical, 13 Substantial, 5 Minor) |
| 2 | Goldfish 8 (fresh) | **No card Blocked** (5 Ready, 8 Needs minor clarification) | ~75 card-level gaps, 10 ranked, plus 10 hard contradictions to fix |
| 3 | Goldfish 7 (fresh) | **Substantial, but no Critical** — Skeletal tier "YES"; MVP "NO as written" with three small named blockers | 15 (0 Critical, 7 Substantial, 8 Minor) |
| 3 | Goldfish 8 (fresh) | **No card Blocked** (7 Ready, 6 Needs minor clarification); Sprints 1–2 startable "with the stated safe defaults" | 8 ranked gaps + per-card items |

**One change was not a critique response.** While the round-1 reviews ran, the instructor's `AGENTS.md` template was found to forbid containers, ORMs, DTOs and dependency injection and to require native async. The first draft used Docker Compose, SQLAlchemy and Celery, so the stack was replaced (bare-metal Ubuntu + systemd, `psycopg` + plain SQL, asyncio workers on `aio-pika`). That change also removed a number of Celery-specific findings by construction.

## Goldfish 7 — Round 1

Disposition key: **Fixed** = text/schema/algorithm changed; **Mitigated** = a different fix than suggested, with the reason; **Accepted** = recorded as a documented default or known limitation.

| ID | Sev. | Finding (short) | Disposition | Where |
| --- | --- | --- | --- | --- |
| G7-01 | Critical | URL-validation handshake answered before signature check (signing oracle); response bodies leak registrations | **Fixed** — signature verified first for every request; identical empty 204 for all non-error outcomes; fallback rule if Zoom does not sign validation requests | §4.9.A, §4.6.2, §4.7.6; tests SM-03 |
| G7-02 | Critical | Redelivery dropped while a dead worker's lease is live; hard-timeout ack; no reaper | **Fixed** — worker runtime rewritten: lease + 20 s heartbeat, live-lease/early deliveries re-checked through a delay queue (never dropped), stuck-job sweep covering queued / retry_wait / running / agent jobs, in-process `asyncio.timeout`; `kill -9` test | §4.8.1–4.8.5, §4.9.G; tests SM-07 |
| G7-03 | Critical | Meeting-governed reports/errors expose task-governed facts via free text | **Fixed** — structured problems only (no free text); task-referencing problems redacted unless the viewer may see the task; error text is templated, never provider text | §4.7.0, §4.9.B step 6, §4.9.C, DD-17 |
| G7-04 | Subst. | Org-row vs task-row locks race (lost update, write skew, stale eligibility) | **Fixed** — one global lock order (org row `FOR SHARE` / `FOR UPDATE`, then tasks by ID); eligibility re-read inside the locks | §4.5.3, §4.9.F, §4.9.H; tests SM-09 interleavings |
| G7-05 | Subst. | OAuth `state` not bound to the browser; victim's Zoom linked to attacker's account | **Mitigated** — PKCE or a two-step completion would not stop this (the attacker is the initiator), so the Zoom account's email must match the app account's (DD-20, switchable); upsert and `authorized_at` specified | §4.6.1, §4.7.2, DD-20 |
| G7-06 | Subst. | Tracking runs before embedding in one budget; one tracking failure leaves chunks unsearchable | **Fixed** — step order now `…resolved → embedded → tracked → reported`; per-chunk `tracked_at`; transient tracking failures retry, non-transient ones are recorded and skipped | §4.9.C, §4.4.3 |
| G7-07 | Subst. | Assignee snapshots diverge from live rows; FK failure after a member leaves | **Fixed** — live `task_assignees` is the source of truth; current-version snapshots start from it; automation is add-only; removals write manual versions | §4.9.F, §4.7.0, §4.9.I |
| G7-08 | Subst. | No way to recover a failed job or a mistaken registration | **Fixed** — human re-drive endpoint, automatic re-drive after re-authorization, delete-while-empty | §4.9.J, §4.7.4, DD-22 |
| G7-09 | Subst. | HTTP 401 treated as permanent connection failure | **Fixed** — force one refresh and retry; permanent only if the refresh itself fails; persistent 401 after a good refresh is temporary | §4.6.3, DD-6 |
| G7-10 | Subst. | `change_key` collides for two chunks on one task; NULL comparison skips the redo | **Fixed** — key is `sha256(chunk_id ‖ task_id)`; `COALESCE` and `IS DISTINCT FROM` | §4.4.3, §4.9.F |
| G7-11 | Subst. | Matching recall weak; parallel jobs create duplicates; index claim wrong | **Fixed** — up to 40 candidates plus 5 most recent (similarity only orders); per-organization advisory lock; trigram index claim removed | §4.9.E, DD-16 |
| G7-12 | Subst. | Bad transcripts stored irreversibly; second file silently dropped | **Fixed** — non-empty and size-capped transcripts only (`TRANSCRIPT_INVALID`); `duplicate_transcript_ignored` problem. *Not adopted:* checking `file_size` equality (Zoom's reported size is not guaranteed to equal the decoded text) | §4.6.3, §4.9.B |
| G7-13 | Subst. | No procedure for changing the embedding model; silent failure | **Fixed** — undimensioned vector column keyed `(chunk_id, embedding_model)`, `app.reembed`, `EMBEDDING_INDEX_STALE` guard, rehearsal checkpoint | §4.4.3, §4.9.G, §4.12.4, DD-11 |
| G7-14 | Subst. | Payload parse could silently drop every notice | **Fixed** — missing file `status` treated as completed; one job per transcript file; outbox row only when the job row was inserted. *Not implemented:* a transcript-failed event (its existence is unverified) — noted for the spike | §4.9.A |
| G7-15 | Subst. | Settled features placed under "build only if time remains" | **Accepted** as an explicit, labeled variance (DD-21); leadership invariants still tested in the MVP | §2.1, DD-21, §4.11.2 |
| G7-16 | Subst. | Nested-resource IDOR; missing composite FKs | **Fixed** — every sub-resource read is scoped by its parent; composite FKs for summary/transcript/current-version | §4.5.2, §4.4.3; tests SM-02/06 |
| G7-17 | Subst. | Quorum-queue default conflicts with Celery behavior; no benefit on one node | **Fixed** — Celery removed; durable classic queues by default | §4.8.1, DD-13 |
| G7-18 | Subst. | 300 s tolerance may reject Zoom's own retries | **Fixed** — no replay window; deauthorization guarded by `authorized_at` | §4.6.2, §4.9.A, DD-2 |
| G7-19 | Subst. | Sequential LLM calls exceed time limits; merge discards later windows | **Fixed** — per-chunk progress markers, 1800 s ceiling (configurable), per-field window merge (later wins) | §4.2, §4.9.C, §4.9.D, DD-7 |
| G7-20 | Subst. | Prompt-injection fencing only on the transcript; roster names unsanitized | **Fixed** — fencing rules for every prompt; display-name charset/length; a `member_id` is honored only if the spoken name occurs in the transcript | §4.9.D, §4.4.3 |
| G7-21 | Minor | Error exposure vs E-I; departed registrant's grant | **Fixed / Accepted** — creator may read their meeting's jobs; departed-registrant ingestion noted | §4.5.2, §4.9.I |
| G7-22 | Minor | Refresh lock without `lock_timeout`; lost-rotation risk | **Fixed / Accepted** — `lock_timeout`, callback upsert takes the same lock; rotation-loss risk documented | §4.6.1 |
| G7-23 | Minor | Publisher transaction; unroutable publish confirmed; `/healthz` takes webhook offline; no purge | **Fixed** — `mandatory` publish; poison-row handling; liveness (`/healthz`) split from readiness (`/readyz`); purge in the sweep | §4.8.3, §4.7.8 |
| G7-24 | Minor | Evidence-time ties within a meeting; fallback uses processing time; NOT NULL state | **Fixed / Accepted** — fallback is `-infinity`; first-version state defaults to `open`; the same-meeting tie documented | §4.9.F, DD-10 |
| G7-25 | Minor | No relevance cutoff; vacuous de-dup; cutoff after LIMIT; no expiry | **Fixed / Accepted** — de-dup reworded as a guard; cutoff rules per operator; `EXPIRED` and claim cap added; "no cutoff by default" is an explicit DD-12 | §4.9.G, DD-12, DD-14 |
| G7-26 | Minor | Host-only registration stricter than F09; no unregister | **Accepted** as DD-3 variance; delete-while-empty added; PMI behavior left to the real-host spike | DD-3, §4.7.4 |
| G7-27 | Minor | Test plan gaps | **Fixed** — tests added for each listed case | §4.11.2 |
| G7-28 | Minor | Consistency nits (dead problem kind, `source_meeting` shape, source status, re-select after conflict, leader-transfer order, publisher claim, role field) | **Fixed** | various |
| G7-29 | Minor | Account enumeration, rate limits, JWT pinning, key rotation, `last_error` text | **Fixed / Accepted** — JWT algorithm pinned; `last_error` is a code only; the rest listed as unspecified non-functional items (course rule) | DD-1, §4.10 |

## Goldfish 8 — Round 1 (top-15 list; card-level gaps were worked through card by card)

| ID | Gap | Disposition | Where |
| --- | --- | --- | --- |
| G8-01 | Redelivery dropped on a live lease | **Fixed** (see G7-02) | §4.8.5 |
| G8-02 | Nothing re-drives a job whose message is gone | **Fixed** — stuck-job sweep | §4.8.3 |
| G8-03 | LLM contract incomplete (provider, JSON, schemas, prompts, exceptions, fake markers) | **Fixed** — one `openai_compatible` adapter by API shape (no model named), real JSON Schemas, `LLMInvalidOutput`, `[[KIND:…]]` markers, match/track/answer schemas | §4.6.4, §4.9.D–G, §4.2 |
| G8-04 | Skeletal vs MVP boundary for job machinery and token refresh | **Fixed** — refresh in SM-01; Skeletal runs one attempt; SM-07 adds lease/retry/sweep/re-drive; Story Map updated | Part 4 intro, §4.12.1, Story Map |
| G8-05 | Table/migration staging | **Fixed** — migration `0001` creates all non-Stretch tables | Part 4 intro |
| G8-06 | What a chunk is; output-size budget | **Fixed** — LLM-written restatement of its own extracted facts, facts stored as source of truth; `LLM_MAX_OUTPUT_TOKENS`, task/chunk caps, truncation → `LLM_INVALID_OUTPUT` | §4.4.3, §4.9.D, D11 |
| G8-07 | Task-version semantics | **Fixed** (see G7-10); first state `open`; add-only automation | §4.9.F |
| G8-08 | Lock ordering and eligibility TOCTOU | **Fixed** (see G7-04) | §4.5.3 |
| G8-09 | Clock source | **Fixed** — database time everywhere; tests use short delays instead of an injected clock | §4.3 |
| G8-10 | Summarize time budget and progress | **Fixed** (see G7-19) | §4.2, DD-7 |
| G8-11 | Authorization seams for derived objects | **Fixed** — redaction, owner-only answers stated, `source_meeting` shape | §4.7.0, §4.7.7 |
| G8-12 | No lifecycle for partial results | **Fixed / Accepted** — persisted problems, re-drive, `reembed`; remaining items listed as known limitations | §4.9.C, §4.12.4, §4.13 |
| G8-13 | De-dup vacuous; operator hard-coded; inline permission rule | **Fixed** — operator mapped from `EMBEDDING_DISTANCE`; query uses the shared `TASK_VISIBLE_SQL` | §4.9.G |
| G8-14 | Celery/RabbitMQ facts wrong or incomplete | **Moot / Fixed** — Celery removed; topology and routing keys specified | §4.8.1 |
| G8-15 | Organization onboarding API holes | **Fixed** — user lookup, ordinary-only add, `USER_NOT_FOUND`, department at add time, idempotent PUT/DELETE | §4.7.3 |

Also resolved from Goldfish 8's consistency audit: the card-to-section map; the ER diagram's missing entities; one-directional and missing `CHECK`s; `created_at` defaults; unnamed sequence; list-response shapes; missing config variables and error codes; step names and enum lists; and the Part 1–3 versus Part 4 contradictions (pitch wording, worked example, final-error wording, source-error timing, report-before-embedding order, the question-flow diagram, saved-answer ownership, candidate selection).

## Round 2

Round 2 used **fresh** sessions that had not seen round 1, on the revised page (asyncio / psycopg / bare-metal stack, redesigned worker, structured reports). Several round-1 defects did not reappear; the new findings were mostly subtle interactions and a few errors introduced by the revision itself.

### Goldfish 7 — Round 2

| ID | Sev. | Finding (short) | Disposition | Where |
| --- | --- | --- | --- | --- |
| R2-01 | Critical | `-infinity` sentinel crashes psycopg 3 | **Fixed** — finite `'epoch'` sentinel, rendered `null`; new test (assign on a version-less task, then track, then read versions) | §4.9.F, §4.4.3, DD-10 |
| R2-02 | Critical | `/meetings/{id}/chunks` lists chunks of tasks the caller may not see (introduced when that endpoint was added) | **Fixed** — resolved chunks filtered by task visibility, `task_id` only when visible; chunk-bearing problems redacted like task problems; role-matrix case added | §4.7.4, §4.7.0, §4.11.2 |
| R2-03 | Subst. | aio-pika `mandatory` publish does not raise unless `on_return_raises=True` | **Fixed** — channel opened with `on_return_raises=True`, publish timeout | §4.8.3 |
| R2-04 | Subst. | Sweep and re-check chains multiply messages | **Fixed** — `last_enqueued_at` on every job table; sweep re-publishes at most once per 120 s; duplicate re-checks collapse into one chain | §4.8.3, §4.8.5, §4.4.3 |
| R2-05 | Subst. | State writes not fenced by lease ownership | **Fixed** — per-claim `claim_token`; every attempt write fenced `WHERE locked_by = token AND status = 'running'` | §4.8.5 |
| R2-06 | Subst. | Poison messages, cancellation slot leak, ack failure aborting the TaskGroup | **Fixed** — malformed messages acknowledged and dropped; cancelled messages always ack/nack; ack failures ignored; `handle` never raises | §4.8.2 |
| R2-07 | Subst. | Stale-index guard catches only total staleness | **Fixed** — fraction-based guard (`EMBEDDING_STALE_FRACTION`, default 0.2, ignoring chunks younger than 10 min) | §4.9.G, §4.12.4 |
| R2-08 | Subst. | Empty transcript fails at once and is permanent, against Zoom's observed behavior and F31 | **Fixed** — retriable `TRANSCRIPT_EMPTY`; oversize alone is non-retriable | §4.6.3, §4.9.B, §4.10 |
| R2-09 | Subst. | One attempt in Skeletal makes the real-host checkpoint flaky | **Fixed** — SM-04 ships the whole job machinery with the full 3-attempt policy; SM-07 re-scoped to recovery layers; Story Map updated | Part 4 intro, §4.12.1, Story Map |
| R2-10 | Subst. | DD-20 email match only holds if app emails are verified | **Accepted with explicit residual risk** — email verification is a non-functional extra the course excludes; the limit is stated in §4.6.1, DD-20 and the known limitations. A session-bound completion step would *not* close this (the attacker is the initiator) | §4.6.1, DD-20 |
| R2-11 | Subst. | `mention` check does not bind the mention to the member | **Fixed** — the mention must share a whole word with the member's name and be unambiguous among the roster | §4.9.D |
| R2-12 | Subst. | Report coverage gaps (no report for a download failure; exhaustion path; late problems; lost updates) | **Fixed** — source-failure report at read time; exhaustion via `fail_job` writes the report; report rebuilt on late append; atomic problem append | §4.7.4, §4.8.5, §4.9.C |
| R2-13 | Subst. | DD-3 (host-only registration) deviates from F09/F10 | **Accepted as a labeled deviation** — the host check is what stops someone registering another person's meeting ID; tests use host-registered meetings; needs team sign-off | DD-3 |
| R2-14 | Subst. | Re-drive on re-authorization both denied and required; variance from F31/F36 unstated | **Fixed** — contradiction removed; bounded to 7 days; recorded as a user-triggered variance and DD-6 as a deliberate deviation | §4.6.1, §4.9.J, DD-6, DD-22 |
| R2-15 | Subst. | Advisory lock / connection / pool / transaction-across-LLM hazards | **Fixed** — dedicated connection closed on error; transaction only for the apply step; publish timeout; pool sizing rule | §4.9.E, §4.2 |
| R2-16 | Minor | Personal meeting IDs; unchecked `download_url` host; size check after download | **Fixed / Accepted** — `*.zoom.us` host check and streamed size cap added; shared PMIs listed as unsupported | §4.6.3, §4.13 |
| R2-17 | Minor | Same-name merge, window timing, token estimate, candidate cap | **Fixed / Accepted** — no merge within a window; per-window saves; conservative estimate; 2 MiB cap; the 45-task candidate limit documented | §4.9.D, §4.9.E |
| R2-18 | Minor | AGENTS.md compliance (DI via `Depends`, argon2 on the event loop, provider switches, container wording) | **Fixed** | §4.1, §4.6.4 |
| R2-19 | Minor | Saved single answers outlive access (tension with E-H §2) | **Recorded** as DD-23 needing a team ruling | DD-23 |
| R2-20 | Minor | Consistency nits | **Fixed** (all listed items) except the account-probing observation, which is accepted | various |

### Goldfish 8 — Round 2 (top-10 list)

| ID | Gap | Disposition | Where |
| --- | --- | --- | --- |
| 1 | `-infinity` sentinel | **Fixed** (see R2-01) | §4.9.F |
| 2 | Failure paths in the job runtime (timeout code, exhaustion path, fencing, poison cap) | **Fixed** — `INTERNAL_ERROR`, one `fail_job`, fenced writes, malformed-message handling | §4.8.2, §4.8.5, §4.10 |
| 3 | SM-04 versus SM-07 boundary | **Fixed** — SM-04 ships the whole machinery with the full policy | Part 4 intro |
| 4 | Re-drive on re-authorization in or out | **Fixed** — in, bounded, SQL shipped in SM-01 | §4.9.J |
| 5 | Unresolved chunks over `/chunks/{id}` | **Fixed** — meeting-governed by ID too; listing filtered by task for resolved chunks | §4.7.4 |
| 6 | Problems data model | **Fixed** — one record shape, emission stage per problem, `ordinal` for id-less problems, rebuild on late append | §4.4.3, §4.9.C |
| 7 | LLM wire contract and validation library | **Fixed** — OpenAI-style shapes, reduced provider schema, local `jsonschema` validation | §4.6.4, §4.9.D |
| 8 | Stuck-job sweep definitions | **Fixed** (see R2-04) | §4.8.3 |
| 9 | Feature flags and config semantics | **Fixed** — skip vs switch defined; required-at-start variables; re-drive refreshes `max_attempts` | §4.2, §4.9.C, §4.9.J |
| 10 | Test infrastructure and pgvector parameters | **Fixed** — fresh vhost per test session; float delay; `pgvector.Vector` and `register_vector_async` | §4.11.1, §4.1.2 |

The card-level gaps and the ten hard contradictions from this round were worked through card by card; the contradictions between §4.6.1 and §4.7.2, between the chunk routes, and between the problem-record shapes are resolved.

## Round 3

Round 3 used two more **fresh** sessions on the page as revised after round 2. **No Critical findings were reported**; Goldfish 7 called the permissions, locking, ordering and idempotency mechanisms "sound and consistent", having traced the lock order, the optimistic-concurrency redo, the fenced writes, the re-check chain and the sweep. The remaining findings were subtle: contradictions between stated intent and written parameters, two policy traps, and interactions with the broker and with Zoom's real behavior.

### Goldfish 7 — Round 3

| ID | Sev. | Finding (short) | Disposition | Where |
| --- | --- | --- | --- | --- |
| R3-01 | Subst. | A registered personal meeting ID silently ingests every meeting on that ID | **Fixed** — `pmi` stored from `/users/me`; registering it is 422 `PMI_NOT_SUPPORTED`; limitation restated | §4.7.4, §4.4.3, §4.10, §4.13 |
| R3-02 | Subst. | DD-3's rationale wrong; undisclosed cost (executive-only meeting hosted by a member) | **Fixed** — rationale restated (squatting, consent, fail-fast); workflow documented; optional executive-initiated `apply_to_origin_tasks` repair on the meeting visibility change; still **needs team sign-off** | DD-3, §4.7.4, §4.9.H |
| R3-03 | Subst. | Schema limits make the "drop the task" policy unreachable; `format: date` conflict | **Fixed** — two-layer validation (strict envelope, then per-task drop/truncate); dates parsed in code; `"type":"string"` added to enums | §4.9.D |
| R3-04 | Subst. | `MATCH_CANDIDATE_LIMIT` 40 contradicts the stated scale | **Fixed** — 300 names, detail for the top 20; limitation restated with the real threshold | §4.2, §4.9.E, DD-16 |
| R3-05 | Subst. | Attempt ceiling equals RabbitMQ's default `consumer_timeout` | **Fixed** — `consumer_timeout` set in `rabbitmq.conf`; startup assertion; one channel per consumed queue | §4.8.2, §4.12.2, §4.2 |
| R3-06 | Subst. | Forced refresh on every 401 rotates the refresh token routinely | **Fixed** — branch on Zoom's code (124 refreshes; 300 and others are temporary, no refresh) | §4.6.3 |
| R3-07 | Subst. | Publisher timeout classification; sweep piles duplicates during an outage | **Fixed** — timeouts and non-routing AMQP errors are broker-level (back off, never increment); sweep skips jobs with a pending outbox row (partial index) | §4.8.3, §4.4.3 |
| R3-08 | Minor | Meeting-row lock mode and overstated serialization | **Fixed** — plain `UPDATE`; prose corrected | §4.9.H, §4.9.E |
| R3-09 | Minor | Redaction placeholder leaks; `new_task_count`; lookup enumeration | **Fixed / Accepted** — redacted entries omitted; count computed at read time; lookup enumeration listed as a limitation | §4.7.0, §4.13 |
| R3-10 | Minor | `max_tokens`; enums without `type`; meeting title unfenced | **Fixed** | §4.6.4, §4.9.D |
| R3-11 | Minor | Window resume by index vs a size that changes per attempt | **Fixed** — windows saved with spans, resumed by offset; shrink only on invalid output | §4.9.C, §4.9.D, DD-19 |
| R3-12 | Minor | Stale guard has no floor; table text contradicts | **Fixed** | §4.9.G, §4.10 |
| R3-13 | Minor | No graceful shutdown (a deploy burns attempts) | **Fixed** — SIGTERM releases the lease and gives the attempt back; `TimeoutStopSec` | §4.8.2, §4.12.2, DD-5 |
| R3-14 | Minor | Job identity across the two tables; source-failure report ambiguity | **Fixed** | §4.7.4 |
| R3-15 | Minor | Header, wording and consistency nits | **Fixed** | various |

Deviations assessed by this reviewer: DD-6 and DD-22 **justified and honestly stated**; DD-23 **honest and consistent** with the settled history rule (a cheap alternative is recorded); DD-3 **partly justified** — addressed above.

### Goldfish 8 — Round 3 (top-8 list)

| ID | Gap | Disposition | Where |
| --- | --- | --- | --- |
| R3G8-01 | Windowed extraction cannot resume safely | **Fixed** (see R3-11) | §4.9.C, §4.9.D |
| R3G8-02 | Schema vs per-task drop vs date format | **Fixed** (see R3-03) | §4.9.D |
| R3G8-03 | No `ordinal` column | **Fixed** — `task_chunks.ordinal`, unique per summary, defined over the merged pre-drop list | §4.4.3, §4.9.D |
| R3G8-04 | `last_enqueued_at` initialization and NULL semantics | **Fixed** — set at every job INSERT with its outbox row; sweep treats NULL as stale; grace configurable | §4.4.3, §4.8.3, §4.9.A–B |
| R3G8-05 | Download host allowlist rejects Zoom's own example host | **Fixed** — host equals or is a subdomain of `ZOOM_DOWNLOAD_ALLOWED_HOSTS`; test-only `ALLOW_INSECURE_DOWNLOAD` | §4.6.3, §4.2 |
| R3G8-06 | Non-member error code on guarded org routes | **Fixed** — `require_executive` / `require_leader` call `require_member` first | §4.5.2 |
| R3G8-07 | Report leakage of hidden-task existence | **Fixed** (see R3-09) | §4.7.0 |
| R3G8-08 | By-ID child routes referenced but undefined | **Fixed** — no new routes; the IDOR tests target the routes that exist plus list filters | §4.5.2, §4.11.2 |

Per-card items from this round (the 401 conflict at registration, the callback transaction, publisher timeouts, worker start-up staging, SIGTERM behavior, the source-error race, `count_tokens`, metadata on both summary kinds, the `max_tokens` constant, the sweep SQL semantics, `RESET lock_timeout`, `FOR SHARE` in both resolvers, the agent cap path, the question fence, the per-process startup variables, the card-map omissions, and the diagram labels) were each fixed.

## Where the review stopped, and what that means

**The review was stopped after round 3 because each round's remaining findings were smaller and more local, not because the page was declared flawless.** The last round's verdicts were: Goldfish 8 — no card Blocked; Goldfish 7 — no Critical findings, Substantial findings that were all small edits, Skeletal tier ready and MVP tier ready once three named items were fixed.

**The final round-3 fixes were applied but not re-reviewed by a fourth round.** Everything above marked Fixed was checked mechanically (all section and DD cross-references resolve, all tables are well-formed, all five diagrams parse, no stale terms remain) but not independently re-read. Three items still **need a team decision**, not more review: DD-3 (host-only registration, a deviation from F09/F10), DD-22 (bounded automatic re-drive after re-authorization, a variance from F31/F36) and DD-23 (saved answers outliving access). The **real-host checkpoint** (§4.11.3) remains the one thing no reviewer could verify: Zoom's actual payload fields, scope names, the `app_deauthorized` shape, and the `/users/me` `pmi` field.

---

# Goldfish 6 — critique of Exhibit E-J (Phase 3)

Raw report: [Goldfish 6 — Round 1](Goldfish%206%20-%20Round%201.md). A fresh, isolated Senior QA Lead session was given **only** E-I and E-J.

| Measure | Result |
| --- | --- |
| Verdict | **Critical** — "curable by targeted amendment, not a rewrite"; E-J is **not yet ready** to serve as the acceptance contract for the Story Map |
| Findings | 45 numbered: 21 coverage gaps (3 Critical) and 24 defects in existing scenarios (2 Critical) |
| Suite | 73 features, 147 scenarios; about 98 of ~160 E-I requirements firmly covered, ~32 weakly, ~30 not at all |
| Passed | No code in E-J; no hard-coded datasets; Proposed items F66–F70 labeled |

**The five Critical items:** F72-S02 lets leadership and membership operations be omitted (D01); F71-S01 weakens E-I's "no transcript content in routine logs" (D02); no failure or concurrency tests for permission-linked changes (C01); nothing constrains what the LLM may receive as fresh evidence or that filtering happens before ranking (C02); no tests of lists, search or immediacy of access changes for executive-only records (C03).

**Status: applied as amendments, 8 October.** The team chose "amendments only": [Exhibit E-J Amendments](../Exhibit%20E-J%20Amendments.md) sits beside E-J, which is **unchanged**, and no F-number was renumbered (the Story Map and architecture page still cite them). Where the amendments conflict with E-J's wording, the amendments win.

| Goldfish 6 item | Disposition | Where |
| --- | --- | --- |
| D01 (F72-S02 lets leadership and membership operations be omitted) | **Amended** — the operations are named as required; only the excluded capabilities are optional | Amendments §5.1 |
| D02 (F71-S01 weaker than E-I on transcript content in logs) | **Amended** — marker-phrase check on captured diagnostics, plus no credential values | §5.1 |
| C01 (no atomicity or concurrency tests) | **Added** F74 | §6 |
| C02 (fresh evidence not constrained; filter before ranking) | **Added** F75 | §6 |
| C03 (enumeration, existence and immediacy) | **Added** F76 | §6 |
| D04–D07, D16 (vague words, undefined terms) | **Amended** — observation points OP1–OP6 and defined terms | §1, §2, §5.2 |
| D05, D08, D09 (AI oracle, Proposed gating, no status) | **Amended** — Part A/Part B rule; Proposed = conditional and non-gating; status ledger | §4 |
| D03, D10, D12–D15, D18, D19, D21–D24 (upper-bound-only scenarios, permissive wording, actions in Given, untestable statements) | **Amended** | §5.3, §5.5 |
| D17 (roles and relationships not general enough) | **Added** — a coverage matrix of requester × record × visibility × operation | §7 |
| D11, D20 (bundled and redundant scenarios) | **Amended** — split and merge lists | §5.4 |
| C04, C06–C13, C15–C17, C19–C21 (gaps and boundaries) | **Added** F77–F92 | §6 |
| C09, C16, C19 (the three team decisions) | **Applied** — crash counts as an attempt (D-1); evidence time is one value per meeting (D-2); one registration per recurring series, duplicate registration rejected (D-3) | §3, F78-S05, F81-S04, F92-S01 |
| C05, C18, and the open halves of C14 | **Left open on purpose**, with the invariant that is safe under every answer (O-1 to O-8); the safe parts of C14 became F86 | §3, F86 |

**Not done:** the amendments have not been re-reviewed by a second Goldfish 6 session. The Story Map and Trello cards still carry E-J's original F-numbers; the amendments' §9 maps each new feature to a card, but the cards' acceptance criteria were not rewritten. **Two decisions still block full sign-off:** O-1 (default visibility of new tasks, treated as a gate) and O-2 (who receives final errors and reports).

---

# Consistency check: architecture page against the E-J v2 Amendments (8 October)

The page was written before [Exhibit E-J Amendments](../Exhibit%20E-J%20Amendments.md) existed. I read §2.6–2.7, the first tables of §4.4.3 (users through the Zoom notices), §4.4.4, §4.5–§4.13 (all of it) against them, scenario by scenario. I did **not** re-read §4.1–§4.3 or the later §4.4.3 tables (transcripts, jobs, chunks, task versions, outbox, conversations) line by line; they were only searched for the terms the amendments touch. **This was a single author's read, not a Goldfish review; no fresh reviewer has seen the result.** The page was edited in its part files and re-assembled; tables, section references and DD references were re-linted (0 issues). Diagrams were not touched.

**Where the page was wrong or silent (fixed in the page)**

| Amendment | Gap | Fix |
| --- | --- | --- |
| F74-S04 (two simultaneous transfers) | The transfer outline checked leadership *before* taking the organization lock, so the loser would have hit the unique-index error instead of a clean refusal | Lock first, re-read leadership inside the lock, loser gets 403 `LEADER_REQUIRED` (§4.9.I) |
| F72-S02 as amended (every leadership and membership operation must exist) | No "leave an organization" operation was specified | `POST /v1/organizations/{org_id}/leave` added (§4.7.3, §4.9.I) |
| F89-S01, S02 (a chunk naming two tasks, or none) | Said only "enforced by construction" | The per-task check now states that both cases are dropped with `task_dropped_invalid`, the rest are saved and the report lists the problem (§4.9.D) |
| F80-S04, F90-S03 (recurring meetings, source status) | `source_status` was derived from "any" error or transcript, so one failed instance would mask later ones | Derived from the most recent source outcome (§4.7.4); schema note that one registration covers every instance (§4.4.3) |
| F88-S01, S02 (removed members, cross-organization conversations) | Not stated | Added to the SM-14 outline (§4.9.I) |
| Amendments §1–§2 (observation points, declared bounds, failure injection) | The test section named fakes but not how a failure between two saved steps, a purged message or an interleaving is produced | New paragraphs in §4.11.1: observation points, "lost worker = `kill -9`", failure and interleaving points by patching the second step's function, and the declared bounds (publication within 45 s of the broker returning; acknowledgement independent of stalled calls; sweep recovery after 120 s) |
| All new features | No test rows | One "E-J v2 additions" row in §4.11.2, by card |
| F71-S01 as amended | Leakage audit had no marker phrase | Marker-phrase check, and logs must still identify each failed job (§4.11.3) |
| D-1, D-2, O-1 to O-8 | Defaults were scattered | Notes on DD-4, DD-5, DD-8 and a new DD-24 mapping each decision and each open item to the page's default |
| Minor | `SUCCESSOR_NOT_MEMBER` did not cover a self-transfer; §2.7 did not say a crashed attempt counts | Wording fixed |

**Where the amendments were wrong or ambiguous (fixed in the amendments)**

| Item | Problem | Fix |
| --- | --- | --- |
| F78-S05 | "A worker that is lost" collided with the page's graceful-shutdown rule (SIGTERM gives the attempt back, DD-5) | "Lost" now means killed without warning or host lost; D-1 says so |
| F26-S01 | "The worker does not start a job whose message was purged" contradicted the stuck-job sweep, which re-publishes after its interval | Reworded: not started from the record alone; recovery may re-publish after its declared interval |
| OP4 | Asked for a controllable clock, but the page takes time from PostgreSQL | Allows shortened delays plus one real-time check at the production value |

**Checked and consistent, no change needed:** D-1 and D-2; F75; F76 (404 for restricted, filtered lists, read-time counts, nothing cached); F77; F78-S01 to S04; F79 (eligibility is five seconds after each failure); F81-S01 to S04 (timestamps compare as instants; ties go to the later-processed change); F82 (20/5 boundaries, ties broken by chunk ID, ranking by distance only, zero permitted chunks); F84 and F85 (organization-scoped cleanup); F86 and the open O-2; F87; F90; F91; F92 and D-3; F45.

**Not done:** no Goldfish 7 or 8 round on the edited page; the Trello cards and Story Map were written before these page edits and were not re-synced (their text still agrees in substance); the three team decisions (DD-3, DD-22, DD-23) and the open items O-1 to O-8 are unchanged.
