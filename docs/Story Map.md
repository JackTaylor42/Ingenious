# Story Map — Meeting-to-Task Assistant for Student Organizations

**Status: v1.** Built from [Exhibit E-H](Exhibit%20E-H.md) (scope), [Exhibit E-I](Exhibit%20E-I.md) (technical proposal), and [Exhibit E-J](Exhibit%20E-J.md) (acceptance criteria, 73 features / 147 scenarios). Tier placement (Skeletal / MVP / Stretch) and sprint dates are *proposals* — the assignment requires the team to make these calls.

Per the assignment, this map **excludes UI** (no screens, buttons, navigation) and starts **after sign-in**, except Zoom authorization, which is inextricable from the value proposition (it is the data source and a scoped feature, `zoom_oauth`). Visual version for the Trello cover: [story-map.png](story-map.png).

**Value proposition (one line):** a student-organization member's Zoom meetings automatically become permission-aware summaries, tracked tasks, and grounded answers — so nobody misses what was decided or who owes what.

---

## 1. The map at a glance

The **backbone** is the journey of one meeting through the system, left to right. Features hang under the stage they serve; rows are release slices. Everything **above the MVP line is the contract** (13 features).

| | 1 · Connect | 2 · Register | 3 · Capture | 4 · Digest | 5 · Govern | 6 · Track | 7 · Ask |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **User's goal** | "Link my Zoom" | "Tell the app which meeting is the club's" | "Transcript arrives on its own" | "Know what was decided and who owes what" | "Right people see the right things" | "See each task's current state and history" | "Ask what happened, get cited answers" |
| **SKELETAL PRODUCT** (~6 wks) | **SM-01** Zoom account connection | **SM-02** Meeting registration & org routing | **SM-03** Zoom notice intake · **SM-04** Transcript download & duplicate-safe storage | **SM-05** Structured summary & task chunks | **SM-06** Role-based visibility | — | — |
| **MVP** (end of term) | — | — | **SM-07** Resilient processing & recovery | **SM-08** Cross-meeting task matching | **SM-09** Executive controls & assignment rules | **SM-10** Task tracking with dated versions | **SM-11** Chunk embedding · **SM-12** Permission-filtered semantic search · **SM-13** Grounded answering |
| ━━ **MVP LINE** ━━ | | | | | | | |
| **STRETCH GOALS** | — | — | — | — | **SM-16** Leadership transfer & member removal | **SM-15** Current-task enrichment | **SM-14** Conversation history & budgeting |

### Dependency order (why the Skeletal Product is these six)

`SM-06 + SM-01 → SM-02 → SM-03 → SM-04 → SM-05` — one real meeting flows from a registered Zoom connection to a stored, structured, permission-filtered summary. That is the walking skeleton; every MVP feature extends it. Per E-I, the first technical checkpoint is a real Zoom authorization → registered meeting → ready notice → successful transcript retrieval, *before* extensive AI work.

### Proposed sprints (confirm against the syllabus — Skeletal code drop is "~6 weeks")

| Sprint | Dates (proposed) | Cards |
| --- | --- | --- |
| Sprint 1 | Oct 9 – Oct 22 | SM-06, SM-01, SM-02 |
| Sprint 2 | Oct 23 – Nov 5 | SM-03, SM-04 |
| Sprint 3 | Nov 6 – Nov 18 | SM-05 + end-to-end integration |

---

## 2. Feature cards

Each card below is formatted for Trello. **Put the tier, sprint, and assignee in Trello labels/members, not in the description** (the assignment withholds credit otherwise). Description = acceptance criteria + implementation steps. Scenario IDs in parentheses point back to E-J. `[Assignee: ___]` = assign in Trello; **every team member must hold at least one card or gets 0.**

### — SKELETAL PRODUCT —

---

#### SM-01 · Zoom account connection
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · **Scoping feature:** `zoom_oauth` · **E-J:** F03, F04, F05, F06 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a person whose app identity is established but Zoom authorization is incomplete **When** Zoom authorization succeeds **Then** account creation can complete and the Zoom connection is associated with that identity. (F04-S01)
- **Given** authorization is omitted, cancelled, or fails **When** account creation is attempted **Then** the account does not become active, and app sign-in alone is not treated as Zoom authorization. (F04-S02)
- **Given** the person grants Zoom's consent **When** the backend completes the authorization exchange **Then** credentials are retained securely on the backend, never appear in client responses or queue messages, and authorization alone creates no organization membership or meeting access. (F05-S01, F03-S01)
- **Given** a Zoom connection needs renewal and renewal is permitted **When** the backend renews it **Then** later content requests use the renewed connection; if renewal or authorization becomes unusable, an identifiable connection problem is reported and no success is fabricated. (F06-S01, F06-S02) — *Skeletal needs this: a meeting ends hours after the member authorized.*

**Implementation steps**
1. Register the Zoom OAuth app; configure scopes for transcript download and meeting read; load client ID/secret from protected environment config.
2. Schema: `users` (app identity, status) and `zoom_connections` (user, encrypted access/refresh tokens, expiry, scopes, status).
3. Authorization-start operation: create a one-time `state` bound to the pending user; hand back Zoom's consent target.
4. Callback operation: verify `state`, exchange the code for tokens server-side, store them encrypted.
5. Activation gate: a user stays *incomplete* until a successful connection exists (optionally retain the incomplete record while consent is in progress — F66, *proposed*).
6. Guarantee tokens/secrets are excluded from all serialized responses, queue payloads, and routine logs.
7. Token refresh: renew before expiry under a row lock (Zoom rotates refresh tokens), mark the connection `needs_reauth` when renewal is permanently refused.
8. Bind the Zoom account to the app account (matching email) so a link cannot attach someone else's Zoom.
9. Validate the flow against one real, authorized Zoom host account.

---

#### SM-02 · Meeting registration & organization routing
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · **Scoping feature:** prerequisite for `zoom_webhook_ingestion` · **E-J:** F08, F09, F10 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a member of the selected organization **When** a valid registration is accepted **Then** the meeting has exactly one owning organization, its Zoom identity, its visibility, and available metadata — and later content is routed by this registration, not by all the member's organizations. (F08-S01)
- **Given** a person who is not a member of the selected organization **When** they try to register a meeting there **Then** registration is rejected and nothing is created. (F08-S02)
- **Given** an ordinary member **When** they request executive-only visibility **Then** the request is rejected without creating a registration and without silently downgrading to everyone-visible; executives can register either visibility. (F09-S01, F10-S01, F10-S02)
- **Confirmed October 13, 2026:** the registration UI starts with Everyone selected; audience is chosen while registering. Executives may retain Everyone or choose Executives only; members register Everyone. (E-J Amendments D-6; E-DA SCR-03)

**Implementation steps**
1. Schema: `organizations`, `memberships` (user, org, role = executive | ordinary), `meetings` (org, Zoom meeting identity, visibility, title/time/department/people metadata, created-by).
2. Registration operation taking the target organization explicitly.
3. Check current membership and role *in that organization only* (executive elsewhere grants nothing).
4. Validate visibility vs. role; reject rather than coerce.
5. Persist exactly one organization per meeting; enforce uniqueness on the Zoom identity.
6. Expose a lookup "Zoom meeting identity → registration → organization" for the webhook intake (SM-03).
7. Refuse the caller's own personal meeting ID (it is reused for every meeting a host holds), and a meeting the caller does not host.

---

#### SM-03 · Zoom notice intake
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · **Scoping feature:** `zoom_webhook_ingestion` (receive) · **E-J:** F07, F23, F24, F25 (first handoff) · `[Assignee: ___]`

**Acceptance criteria**
- **Given** an authentic Zoom notice for a registered meeting **When** the backend receives it **Then** it resolves the owning organization from the registration and prepares download/storage only for that meeting instance. (F23-S01)
- **Given** a notice fails sender verification or names an unregistered meeting **When** received **Then** no download job is accepted and no routing uses the sender's other organization memberships. (F23-S02)
- **Given** an eligible notice **When** received **Then** its receipt and publication instruction are saved together *before* Zoom is acknowledged, and acknowledgement does not wait for download or AI work; if they cannot both be saved, the notice is not acknowledged as accepted. (F24-S01, F24-S02)
- **Given** the queue is down **When** it later recovers **Then** the saved publication instruction is still published. (F25-S01)
- **Given** a registered meeting hosted by a real authorized account **When** Zoom announces transcript completion **Then** the backend receives the supported notice — OAuth success alone is not treated as proof a transcript exists. (F07-S01)

**Implementation steps**
1. Public HTTPS webhook endpoint; implement Zoom's endpoint-validation handshake.
2. Verify the request signature/timestamp against the webhook secret; reject on failure.
3. Accept only the cloud-recording transcript-completed event; ignore others.
4. Look up the registration and owning organization (SM-02); drop unregistered meetings.
5. In **one database transaction**, store the notice receipt and an outbox "publish download job" row; then return success to Zoom.
6. Outbox publisher: send pending rows to the RabbitMQ download/storage queue, record broker confirmation, retry when the broker is unavailable.
7. Run the real-host check: authorized account → registered meeting → ready notice received.

---

#### SM-04 · Transcript download & duplicate-safe storage
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · **Scoping feature:** `zoom_webhook_ingestion` (store) · **E-J:** F02, F26, F27, F29, F30, F31, F37-S01, F71, F73-S01 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a download/storage attempt fails with attempts remaining **When** recovery is scheduled **Then** the retry is eligible 5 seconds later on the same job with its attempt count preserved — three attempts total, then the final error is reported to whoever added the meeting. (F31-S01, F31-S02)
- **Given** a registered meeting with downloadable transcript content and an unseen meeting-instance UUID **When** download/storage succeeds **Then** the transcript is kept with its UUID, source, organization, and metadata, and one summarization job instruction is saved with it. (F29-S01)
- **Given** a transcript with that UUID is already stored **When** another automated copy arrives **Then** it is ignored — no replacement, no second summarization job. (F30-S01)
- **Given** several workers receive the same UUID at once **When** storage overlaps **Then** exactly one transcript is accepted and one summarization job exists. (F30-S02)
- **Given** the transcript is missing or denied **When** the attempt fails **Then** a source-error entry records the meeting metadata and the *actual* Zoom API error code, and no discussion, chunks, or tasks are invented from it. (F37-S01)
- **Given** a message is published **When** a worker receives it **Then** it carries IDs only — no transcript text or credentials — and routine logs contain neither. (F27-S01, F71-S01)

**Implementation steps**
1. asyncio **transcript worker** (`aio-pika`) consuming the download/storage queue; a separate service from the request API (F02, F73-S01). Skeletal ships the **complete job machinery and the full retry policy** (3 attempts, 5 s apart, lease, heartbeat) — Zoom is documented to answer 401 for a few seconds right after the transcript-ready notice, so one attempt would make the real-host checkpoint flaky.
2. Message contract: job ID, organization, meeting, Zoom source reference.
3. Fetch the transcript via the host's stored Zoom connection (SM-01).
4. Insert into `transcripts` with a **unique constraint on the meeting-instance UUID**; on conflict, treat as duplicate and stop.
5. In the same transaction, write the outbox row for the summarization job; publisher sends it to the summarization queue (second handoff — F25).
6. Write a source-error summary entry (metadata + API error code) on unavailable content; never route it to summarization.
7. Acknowledge only after the outcome is saved; keep transcript text and tokens out of logs.

---

#### SM-05 · Structured summary & task chunks
**Labels:** Skeletal Product · Sprint 3 (Nov 6–Nov 18) · **Scoping feature:** `zoom_webhook_ingestion` (summarize) · **E-J:** F03-S02, F32, F38, F39, F40, F41, F45, F67 (*proposed*) · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a stored transcript **When** summarization succeeds **Then** a meeting summary captures topics, decisions, and people, and task material is split into chunks without inventing tasks for non-task discussion — read from storage, not re-downloaded. (F32-S01, F38-S01)
- **Given** task facts mixed with other tasks or unneeded personal/confidential background **When** a chunk is produced **Then** it holds only that task's supported name, actions, assignees, status, deadlines, and necessary decisions; missing or uncertain facts are *not* invented. (F39-S01, F39-S02)
- **Given** proposed output **When** the backend validates it **Then** every chunk names exactly one task and one source meeting in the same organization; structurally invalid output is rejected and reported. (F40-S01, F40-S02)
- **Given** transcript text that tries to change permissions or processing rules **When** summarized **Then** it is treated as content, not authority. (F41-S01)
- **Given** a processing attempt **When** the report is produced **Then** it lists title, time, departments/people (when present), number of new tasks, and any problems — without inventing metadata. (F45-S01)

**Implementation steps**
1. Summarization worker consuming its queue; load the stored transcript by reference.
2. LLM connection behind a config interface (provider/model are open decisions); credentials stay server-side.
3. Prompt + JSON schema for: meeting summary, and a list of per-task facts (name, to-dos, assignees, status, deadlines, decisions).
4. Instructions to omit unrelated discussion/other tasks, and never invent missing facts; transcript is wrapped as untrusted data.
5. Backend validation: required fields, one-task-per-chunk, same-organization, member references.
6. Create a task identity record per extracted task (new ID + initial visibility; default rule is **F67, proposed**: inherit the meeting's visibility, then store independently). *No cross-meeting matching yet — that is SM-08.*
7. Persist summary + chunks + processing report; mark steps complete.

---

#### SM-06 · Role-based visibility
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · **Scoping feature:** `rbac_access_filtering` · **E-J:** F11, F16, F17 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** an executive of the owning organization **When** they read a meeting or task **Then** both executive-only and everyone-visible content is accessible. (F16-S01)
- **Given** an ordinary member **When** they read **Then** everyone-visible content is accessible and executive-only is denied; department labels, listed meeting people, and executive roles elsewhere grant nothing. (F16-S02)
- **Given** a person outside the owning organization **When** they request a record **Then** access is denied regardless of membership elsewhere, and no other organization's record is substituted. (F16-S03)
- **Given** an everyone-visible task from an executive-only meeting **When** an ordinary member reads the task, its history, or its chunks **Then** access is granted under the *task's* visibility — without exposing the full transcript, full summary, or unrelated chunks. (F17-S01)
- **Given** a task with its own visibility **When** another meeting mentions it or its source meeting's visibility changes **Then** the task keeps its visibility. (F17-S02)
- **Given** an organization is founded **When** creation completes **Then** the founder is its sole leader and an executive. (F11-S01)

**Implementation steps**
1. Schema fields: `meeting.visibility`, `task.visibility` (independent), `membership.role`, organization leader.
2. Organization creation sets founder = leader + executive.
3. One central authorization module: `can_view_meeting`, `can_view_task`, `can_view_chunk` — evaluated from **current** membership/role on every read.
4. Chunk access resolves through its task, never through its meeting.
5. Route every read (summary, transcript, task, chunk) through the module; cross-organization → deny.
6. Role-matrix tests: executive / ordinary / outsider / executive-elsewhere × both visibilities × meeting vs task.

---

### — MVP —

---

#### SM-07 · Resilient processing & recovery
**Labels:** MVP · **E-J:** F25-S02, F28, F33, F34, F35, F36, F37-S02 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a *summarization* job fails with attempts remaining **When** recovery is scheduled **Then** it retries 5 seconds later on the *same* job using the stored transcript and its saved steps (no second download, no second extraction call, no duplicate summaries) — three attempts total, then stop and report the final error to whoever added the meeting. (F33-S01, F33-S02)
- **Given** a worker dies before acknowledging **When** the queue redelivers **Then** the receiving worker resumes from saved state, never resets attempts, and never repeats completed effects. (F35-S02, F36-S01)
- **Given** a completed or finally-failed job **When** it is redelivered, or Zoom repeats its notice **Then** it is acknowledged without restarting and attempts are not reset. (F36-S02, F36-S03)
- **Given** an external call exceeds its timeout **When** the timeout fires **Then** the attempt counts as a failure. (F34-S01)
- **Given** a member removes the Zoom app **When** Zoom sends its deauthorization notice **Then** the connection is marked revoked (a replayed old notice cannot revoke a re-authorized member). (F06-S02)
- **Given** a job has finally failed **When** an executive or the registrant re-drives it, or the member re-authorizes Zoom **Then** it runs again with fresh attempts — redeliveries and repeated Zoom notices still never restart it. (F36-S02)

**Implementation steps**
1. Job tables for download/storage and summarization: status, attempt count, completed steps, final error.
2. Summarization-stage recovery: saved extraction and `completed_steps`, per-chunk progress markers, problems persisted between attempts, the report written even when a job finally fails.
3. Whole-attempt and per-call timeouts proven to become failed attempts (the worker runtime itself ships in SM-04).
4. Idempotent step execution proven under redelivery and fenced writes (per-claim token) so a stalled worker cannot overwrite its successor.
5. Distinguish storage / summarization / source-unavailable errors (F37-S02).
6. Outbox re-publish idempotency and poison-message handling (F25-S02).
7. Stuck-job sweep (re-publish lost jobs through the outbox) and the human re-drive action; Zoom deauthorization handling.
8. Failure-injection tests: `kill -9` a worker mid-job, broker outage, duplicate notices, a poison outbox message.

---

#### SM-08 · Cross-meeting task matching
**Labels:** MVP · **Scoping feature:** `llm_task_versioning` (identity) · **E-J:** F42, F43, F44 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** extracted evidence clearly matches an existing task in the same organization **When** matching completes **Then** the chunk uses that task's ID and *its* visibility. (F42-S01)
- **Given** evidence clearly describes a new task **When** resolution completes **Then** a permanent ID and explicit initial visibility exist before embedding. (F42-S02)
- **Given** similar tasks in another organization **When** matching runs **Then** they are never used. (F42-S03)
- **Given** identity or visibility is unresolved **When** processing reaches matching **Then** the material stays under its meeting's rules, is not embedded or retrievable by task, and no temporary everyone-visible task is created; resolved chunks proceed. (F43-S01, F43-S02)
- **Given** concurrent workers handle the same accepted extraction **When** they finish **Then** no duplicate task identities or versions result. (F44-S01)

**Implementation steps**
1. Narrow candidates from same-organization tasks using names and existing records.
2. LLM comparison step returns *match / new / unresolved* per extracted task.
3. Apply result: reuse task ID + visibility, mint new ID, or mark unresolved.
4. Save final task association + visibility + chunk together (single transaction).
5. Uniqueness constraints / row locks to prevent duplicate tasks under concurrency.
6. Tests: cross-org lookalikes, visibility mismatch (everyone meeting ↔ executive-only task).

---

#### SM-09 · Executive controls & assignment rules
**Labels:** MVP · **Scoping feature:** `rbac_access_filtering` (management) · **E-J:** F12, F18, F19, F20, F21 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** an executive **When** they change a meeting/task visibility **Then** it takes effect; an ordinary member's request is rejected, and being the registrant or assignee grants no such authority. (F18-S01, F18-S02)
- **Given** an executive-only task and an ordinary proposed assignee (human or automated) **When** assignment is proposed **Then** it is not applied and visibility is not auto-changed. (F19-S01)
- **Given** an everyone-visible task with ordinary assignees **When** an executive makes it executive-only **Then** ordinary assignees are removed in the same atomic change. (F20-S01)
- **Given** the leader withdraws a member's executive status **When** the change completes **Then** their executive-only assignments are removed, everyone-visible ones stay, and later promotion/reopening does not restore anything automatically. (F21-S01, F21-S02)
- **Given** a requester who is not the leader (even another executive) **When** they edit the executive list **Then** it is rejected. (F12-S02)

**Implementation steps**
1. Visibility-change operation, executive-only.
2. Assignment add/remove operations with one shared **eligibility validator** (member of org + eligible for the task's visibility) — reused by SM-10.
3. Transactional cleanup: executive-only change removes ordinary assignees; demotion removes executive-only assignments.
4. Leader-only executive-list add/remove (F12).
5. Tests for atomicity (no half-applied states) and no auto-restore.
6. Meeting visibility change with an optional, executive-initiated "also apply to the tasks this meeting created" choice (repairs tasks created under the wrong visibility when a member-hosted meeting was registered `everyone` first).

---

#### SM-10 · Task tracking with dated versions
**Labels:** MVP · **Scoping feature:** `llm_task_versioning` · **E-J:** F46, F47, F48, F49, F50, F51 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** resolved task IDs **When** tracking runs without RAG enabled **Then** it creates/updates task state under those IDs. (F46-S01)
- **Given** a task **When** it is recorded **Then** its record has ID, name, status, overview, assignees, to-dos, and any *stated* due date — none fabricated. (F47-S01)
- **Given** a clear valid change **When** tracking processes it **Then** it becomes a new dated version under the same ID and prior versions remain. (F48-S01, F51-S01)
- **Given** evidence timestamps **When** changes arrive in any order **Then** a newer-or-equal Zoom evidence timestamp becomes current (later-processed wins ties), a strictly older one is history only, and evidence time ≠ processing time. (F49-S01–S05, F44-S02, F44-S03)
- **Given** an unambiguous, eligible assignee **When** processed **Then** they are recorded without human confirmation; ambiguous, tentative, or ineligible ones are not applied as confirmed and are reported. (F50-S01, F50-S02)

**Implementation steps**
1. Schema: `tasks` (current-version pointer), `task_versions` (evidence timestamp, processing timestamp, processing order, status, overview, due date, to-dos, assignees).
2. LLM update step with the relevant evidence dates in context.
3. Save-and-compare in **one atomic operation** against the latest current version (no stale-worker overwrite).
4. Assignee resolution against organization members, reusing SM-09's validator.
5. Operations to read the current version and the full history (visibility-checked via SM-06).
6. Produce the summarized task list: ID, name, due date, assignees, to-dos.

---

#### SM-11 · Chunk embedding
**Labels:** MVP · **Scoping feature:** `task_chunk_embedding` · **E-J:** F52 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a valid chunk with a final task ID and resolved visibility **When** embedding succeeds **Then** the vector is stored with that chunk, task, and meeting, plus the configuration needed for compatible query vectors. (F52-S01)
- **Given** embedding failed after summary and matching were saved **When** it is retried **Then** it uses the saved chunk without regenerating the summary, rematching, or reapplying task changes. (F52-S02)

**Implementation steps**
1. Embedding connection behind a config interface (provider/model open).
2. pgvector column linked to chunk; store model name + dimension.
3. Embed only resolved chunks; exclude source-error entries.
4. Run as a transcript-worker step after matching; separately retryable.
5. Test that a compatible query vector can be produced from the stored configuration.

---

#### SM-12 · Permission-filtered semantic search
**Labels:** MVP · **Scoping feature:** `semantic_vector_search` (+ `rbac_access_filtering`) · **E-J:** F53, F54, F55 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a requester's current membership/role and chunks of differing task visibility **When** retrieval runs **Then** eligibility is applied *before* ranking and inaccessible chunks never reach the LLM. (F53-S01)
- **Given** a task's visibility changed after embedding **When** a later search runs **Then** the new visibility governs — no re-embedding, no stale copied visibility. (F53-S02)
- **Given** a query vector **When** exact search runs **Then** candidates come from the nearest vectors across the *whole* permitted set. (F54-S01)
- **Given** any number of eligible chunks **When** selection completes **Then** at most 20 candidates and 5 unique chunks are used; repeated chunk IDs collapse, distinct meetings about the same task do not. (F55-S01, F55-S02)

**Implementation steps**
1. Embed the query with the stored embedding configuration.
2. SQL: join chunk → task → organization membership and current task visibility; filter, *then* exact nearest-neighbor ordering.
3. Limit 20, de-duplicate by chunk ID, cap 5 (configurable — F55-S03).
4. Tests: permitted chunk from a restricted meeting is returned; unrelated restricted chunk never is.

---

#### SM-13 · Grounded answering
**Labels:** MVP · **Scoping feature:** `rag_context_answering` · **E-J:** F01, F56, F57, F58, F73 · `[Assignee: ___]`

**Acceptance criteria**
- **Given** a signed-in member's request **When** processed **Then** all AI work runs on the backend and the client receives the result through it. (F01-S01)
- **Given** retrieved chunks support an answer **When** the LLM answers **Then** claims rest on those chunks; prior chat messages are not treated as evidence of current task state. (F56-S01)
- **Given** no relevant or sufficient evidence **When** answering **Then** the response says so and invents nothing. (F56-S02)
- **Given** a cited chunk from a restricted meeting **When** the member follows the reference **Then** the chunk is reachable under task rules without opening the full meeting. (F57-S01)
- **Given** a request waits in the queue and permissions change **When** the agent prepares evidence **Then** current permissions apply; no extra recheck happens before returning. (F73-S06, F58-S01)
- **Given** the transcript worker is busy **When** an interactive job arrives **Then** the agent worker handles it independently, exactly once per job, with no second LLM call in the request service. (F73-S03, F73-S05, F73-S08, F73-S09)

**Implementation steps**
1. Question endpoint creates an interactive job on the **agent queue** and returns a job reference.
2. Separate asyncio **agent worker** (consumes only the agent queue; never transcript queues).
3. Worker: confirm current membership/role → embed query → SM-12 retrieval → assemble prompt.
4. Prompt: answer only from supplied chunks; report insufficient evidence otherwise.
5. Save answer with evidence references; idempotent on redelivery (one completed result per job).
6. Result-fetch operation returns the saved answer.

---

### — STRETCH GOALS (below the MVP line — not part of the contract) —

---

#### SM-14 · Conversation history & input budgeting
**Labels:** Stretch Goals · **E-J:** F59, F60, F61, F62, F63, F64, F65 · `[Assignee: ___]`

**Acceptance criteria (summary)** — owner-only persisted conversations (F59); history survives permission changes while new retrieval stays permission-checked (F60); recent exchanges chosen newest-first within 8,000 tokens, older history summarized within 1,000 tokens, complete exchanges only (F61–F62); combined input fits the model budget (F63); summary-failure fallback (F64); follow-ups resolved from conversation context (F65).

**Implementation steps:** conversation/message tables owned by user + organization → newest-first selection by token count → bounded summarizer → input-budget accounting → fallback path → follow-up query rewriting.

---

#### SM-15 · Current-task enrichment for answers
**Labels:** Stretch Goals · **E-J:** F68, F69, F70 (all *proposed* in E-I) · `[Assignee: ___]`

**Acceptance criteria (summary)** — retrieval determines the tasks used: append one current snapshot per distinct task represented by selected historical chunks (F68), with no fixed/default number of tasks and no padding when fewer tasks are found. The existing five-context-chunk ceiling bounds the possible distinct task count; it is a maximum, not a target. Historical chunks and snapshots come from one consistent view (F69); for present-state questions the identified current record outranks older chunks (F70). Confirmed October 13, 2026: the UI displays a current-state entry for every distinct permitted task used by the answer, with no separate three-entry cap. Long collections wrap/scroll; repeated task evidence is deduplicated.

**Implementation steps:** fetch current version by task ID → append deduplicated snapshots → single consistent read → prompt rule preferring current record. Requires SM-10.

---

#### SM-16 · Leadership transfer & member removal
**Labels:** Stretch Goals · **E-J:** F13, F14, F15, F22 · `[Assignee: ___]`

**Acceptance criteria (summary)** — atomic leadership transfer to an existing member with the previous leader remaining an executive (F13-S01–S06); leader cannot leave before transferring (F14); executives remove ordinary members only, with organization-scoped cleanup (F15, F22).

**Implementation steps:** transactional transfer (exactly one leader at all times) → guard rails on leave/relinquish → member-removal operation with access and assignment cleanup limited to that organization. *E-H states a full membership-management interface is out of scope, so these sit below the line.*

---

## 3. Coverage check — every E-J feature has a home

| E-J feature(s) | Card | | E-J feature(s) | Card |
| --- | --- | --- | --- | --- |
| F01 | SM-13 | | F42, F43, F44-S01 | SM-08 |
| F02 | SM-04 | | F45 | SM-05 |
| F03 | SM-01 (S01), SM-05 (S02) | | F44-S02, S03; F46–F51 | SM-10 |
| F04, F05 | SM-01 | | F52 | SM-11 |
| F06 | SM-01 (S01, S02 renewal), SM-07 (deauthorization) | | F53, F54, F55 | SM-12 |
| F07 | SM-03 | | F56, F57, F58 | SM-13 |
| F08, F09, F10 | SM-02 | | F59–F65 | SM-14 |
| F11 | SM-06 | | F66 *(proposed)* | SM-01 (optional step) |
| F12 | SM-09 | | F67 *(proposed)* | SM-05 |
| F13, F14, F15 | SM-16 | | F68, F69, F70 *(proposed)* | SM-15 |
| F16, F17 | SM-06 | | F71 | SM-04 |
| F18, F19, F20, F21 | SM-09 | | F72 *(scope boundaries — not a feature)* | all cards |
| F22 | SM-16 | | F73 | SM-04 (S01), SM-13 (S02–S09) |
| F23, F24 | SM-03 | | | |
| F25 | SM-03, SM-04, SM-07 | | | |
| F26, F27, F29, F30 | SM-04 | | | |
| F28, F33, F34, F35, F36 | SM-07 | | | |
| F31 | SM-04 | | | |
| F32, F38–F41 | SM-05 | | | |
| F37 | SM-04 (S01), SM-07 (S02) | | | |

**E-J v2 Amendments.** [Exhibit E-J Amendments](Exhibit%20E-J%20Amendments.md) adds F74–F92 and amends some existing scenarios; E-J's own F-numbers are unchanged. Its §9 maps each new feature to a card (for example F76 → SM-06, F81 → SM-10, F82 → SM-12, F92 → SM-02). When a card is posted to Trello, copy the amendment scenarios for its features into the acceptance criteria. User decisions of October 13, 2026 resolve O-1/O-2: new tasks inherit their creating meeting's audience; processing reports are available to people with current meeting access, while processing errors/source-error and failed-assignment diagnostic details are registrant-only subject to current access (D-4/D-5, F86-S01–S05). New registrations default to Everyone, with audience chosen during registration (D-6). Later task/meeting audiences remain independent. Product acceptance still requires the applicable technical and usability evidence.

---

## 4. Out of scope (carry over from E-H; do **not** appear as features)

All UI/UX (screens, navigation, chat presentation, mobile streaming); Google Calendar sync; availability heat maps; Zoom meeting creation/cancellation; standalone manual transcript upload; push notifications and reminders; group-management workflows; a full membership-management interface; cross-organization shared records; BM25 / hybrid / metadata ranking; approximate vector search.

## 5. Merge-risk notes (assignment: features sharing the same code are merged and counted once)

- **SM-11 / SM-12 / SM-13** are distinct code paths (ingestion embedding vs. retrieval SQL vs. agent worker + prompt) — keep them separate in the repo so they are not judged duplicates.
- **SM-09 and SM-10** share the assignment-eligibility validator. Keep it a small shared function; each card's own logic (cleanup transactions vs. versioned updates) must be substantial.
- **SM-03 / SM-04** both use the outbox publisher. Keep the publisher generic, but ensure each card has its own distinct logic (signature + registration lookup vs. UUID-deduplicated storage).

---
