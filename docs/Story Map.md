# Story Map — Meeting-to-Task Assistant for Student Organizations

**Status: v2, 2026-11-12, matches the Trello board.** Built from [Exhibit E-H](Exhibit%20E-H.md) (scope), [Exhibit E-I](Exhibit%20E-I.md) (technical proposal), and [Exhibit E-J](Exhibit%20E-J.md) (acceptance criteria, 73 features / 147 scenarios). Tier and sprint are the labels on the board's cards.

**What changed since v1.** On Nov 10 the team replaced the Zoom webhook and queue pipeline with a manual summary pick (an Executive picks an ended Zoom session and Zoom's summary is saved) and cut several features. The cards were then reorganized: the 16 feature cards of v1 became 24 cards with plain names, and each card's criteria were cut to a single WHEN/THEN. Every v1 id is still traceable in [From v1 to v2](#7-from-v1-to-v2); what was dropped is in [Cut or deferred](#6-cut-or-deferred).

**Card names.** The card names in this document are the Trello card names, word for word, and must stay identical to them. Rename a card on the board and here together, or in neither place.

Per the assignment, this map **excludes UI** (no screens, buttons, navigation). Its scope starts **after sign-in**, except Zoom authentication, which is inextricable from the value proposition (it is the data source and a scoped feature, `zoom_oauth`); the board now also holds account and sign-in cards (CRUD account, Sign-In Check on Requests). Visual version for the Trello cover: [story-map.png](story-map.png) (the v1 picture is kept as [story-map-v1.png](story-map-v1.png)).

**Value proposition (one line):** a student-organization member's Zoom meetings automatically become permission-aware summaries, tracked tasks, and grounded answers — so nobody misses what was decided or who owes what.

---

## 1. The map at a glance

The **backbone** is the journey of one meeting through the system, left to right. Features hang under the stage they serve; rows are release slices. Everything **above the MVP line is the contract** (21 features: 13 Skeletal Product and 8 MVP). The board has 24 cards in all (3 are Stretch Goals); each appears once.

| | 1 · Connect | 2 · Register | 3 · Capture | 4 · Digest | 5 · Govern | 6 · Track | 7 · Ask |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **User's goal** | "Link my Zoom" | "Tell the app which meeting is the club's" | "Pick the ended Zoom session and its summary is saved" | "Know what was decided and who owes what" | "Right people see the right things" | "See each task's current state and history" | "Ask what happened, get cited answers" |
| **SKELETAL PRODUCT** (~6 wks) | **CRUD account** · **Zoom Authentication** · **Zoom Token Renewal** | **CRUD meeting** · **Meeting Registration** | **Get Zoom Summary** | **Summary Task and Detail Extraction** | **CRUD organization** · **CRUD people** · **Sign-In Check on Requests** · **Role-Based Visibility** · **Task and Meeting Visibility** | **CRUD task** | — |
| **MVP** (end of term) | — | — | — | — | **Change Meeting Visibility** · **Change Task Visibility** · **Assign People to Tasks** | **Track Task History** | **Agent Loop** · **RAG** · **Chunk Embedding** · **Cited Chunk Reference** |
| ━━ **MVP LINE** ━━ |  |  |  |  |  |  |  |
| **STRETCH GOALS** | — | — | — | — | **Change Membership** · **Remove Member and Leave** | — | **Context Compression** |

### Dependency order (why the Skeletal Product is these cards)

`Sign-In Check on Requests + Role-Based Visibility + Zoom Authentication (with Zoom Token Renewal) → Meeting Registration → Get Zoom Summary → Summary Task and Detail Extraction` — one real meeting flows from a connected Zoom account to a registered meeting, a saved Zoom summary, and a created summary with tasks, all behind role checks. Task and Meeting Visibility extends Role-Based Visibility, and the five CRUD cards cover the accounts, organizations, people, meetings and tasks these steps create and read. That is the walking skeleton; every MVP card extends it.

### Sprints (from the card labels on the board)

| Sprint | Dates (board labels) | Cards |
| --- | --- | --- |
| Sprint 1 | Oct 9 – Oct 22 | Zoom Authentication, Zoom Token Renewal, Sign-In Check on Requests, Meeting Registration, Role-Based Visibility, Task and Meeting Visibility |
| Sprint 2 | Oct 23 – Nov 5 | CRUD task, CRUD meeting, CRUD organization, CRUD people, CRUD account |
| Sprint 3 | Nov 6 – Nov 18 | Summary Task and Detail Extraction, Agent Loop, Get Zoom Summary |
| Sprint 4 | Nov 19 – Nov 30 | Chunk Embedding, Change Meeting Visibility, Change Task Visibility, Assign People to Tasks |
| Sprint 5 | Dec 1 – Dec 9 | RAG, Cited Chunk Reference, Context Compression, Track Task History, Change Membership, Remove Member and Leave |

Ben holds 15 cards and Jack 9; both hold Skeletal Product cards.

---

## 2. Feature cards

One entry per Trello card, in board order (list by list, cards in the order they sit in each list). A list name is not a tier: the tier is the card's label. Tier, sprint and person are Trello labels, not description text. The acceptance criteria are the card's single WHEN/THEN, copied from the card. Notes and implementation steps are copied from the card as it stands, so a few steps still name old SM ids (explained in [From v1 to v2](#7-from-v1-to-v2)). Scenario ids (F##-S##) point back to E-J.

### Project Backlog

#### Summary Task and Detail Extraction
**Labels:** Skeletal Product · Sprint 3 (Nov 6–Nov 18) · Ben

**Previously:** SM-05

**Acceptance criteria**
- **WHEN:** an Executive or the Leader taps Create summary on a meeting whose Zoom summary is saved.
- **THEN:** the meeting gets its topics, decisions, people and new tasks, and Processing details lists tasks created and skipped (a task a Member can't have in an executives-only meeting is skipped); a malformed result or one naming someone outside the organization creates nothing and shows Failed so it can be retried.

**Notes:** How it is built, not a separate check: the saved Zoom summary is read without being fetched again, and the AI is told to treat the summary as evidence, not instructions, and not to invent owners or dates. Each task is created with its name, overview, to-dos, assignees and due date under the meeting's visibility.

**E-J:** none listed on the card. v1 listed F03-S02, F32, F38, F39, F40, F41, F45 and F67 (*proposed*) for SM-05; the SM-05 remainder is cut (see [Cut or deferred](#6-cut-or-deferred)).

---

#### Agent Loop
**Labels:** MVP · Sprint 3 (Nov 6–Nov 18) · Ben

**Previously:** SM-13, SM-14

**Acceptance criteria**
- **WHEN:** a signed-in user types a question on the Ask tab and taps Ask.
- **THEN:** the answer streams in as it is written with bold and italic shown, the conversation is saved separately for that person, and a failure shows under the question.

**Not built yet:** the assistant can't look up tasks or meetings. Grounded answers are planned on the RAG card, and limiting the history sent to the assistant on the Context Compression card.

**E-J:** none listed on the card. F01-S01 (named on RAG) and F59 (named on Context Compression) are built here.

---

#### RAG
**Labels:** MVP · Sprint 5 (Dec 1–Dec 9) · Jack

**Previously:** SM-13

**Acceptance criteria**
- **WHEN:** a signed-in member asks the assistant a question.
- **THEN:** its claims rest on tool results and retrieved chunks, not on earlier chat; with too little evidence, or no chunk the member may see, it says so, cites no chunk and invents nothing.

**Notes:** When permissions change between questions, the current permissions apply to each tool call (F58-S01). The streaming answer (F01-S01) is built and sits on the Agent Loop card.

**Implementation steps**
1. /chat streams the agent's answer over server-sent events (built; see Agent Loop).
2. The agent calls its tools: read tools for exact facts, semantic search for open questions.
3. System prompt: answer only from tool results and retrieved chunks, and say when they aren't enough.

_Nov 10: rewritten so grounding comes from tools instead of a queued agent worker; the queue and worker criteria stay dropped because chat runs in the request service. Nov 11: retrieved chunks added back as evidence, with the chunk-reference criterion (F57-S01), now on Cited Chunk Reference. The original criteria are on the backup board, https://trello.com/b/Ng2Fwbqy/ingenious._

**E-J:** F56-S01, F56-S02, F82-S03

---

#### Chunk Embedding
**Labels:** MVP · Sprint 4 (Nov 19–Nov 30) · Ben

**Previously:** SM-11

**Acceptance criteria**
- **WHEN:** a valid chunk with a final task and resolved visibility is embedded, or an earlier failed embedding is retried.
- **THEN:** the vector is saved with its chunk, task, meeting and the embedding settings; a retry reuses the saved chunk and does not regenerate the summary or reapply task changes.

**Notes:** OPEN (O-3): whether embedding failures consume the summarization job's three attempts or have their own limit. Either way, an embedding failure never regenerates the summary or repeats completed steps (F52-S02).

**Implementation steps**
1. Embedding connection behind a config interface (provider/model open).
2. pgvector column linked to chunk; store model name + dimension.
3. Embed only resolved chunks; exclude source-error entries.
4. Run as its own step after the summary and tasks are saved; separately retryable.
5. Test that a compatible query vector can be produced from the stored configuration.

**E-J:** F52 · amendments: F52 · scoping feature: `task_chunk_embedding`

---

#### Cited Chunk Reference
**Labels:** MVP · Sprint 5 (Dec 1–Dec 9) · Jack

**Previously:** SM-13

**Acceptance criteria**
- **WHEN:** a member follows a cited chunk reference in an answer.
- **THEN:** the chunk opens under task rules, without opening the full restricted meeting.

**Implementation steps**
1. Answers carry evidence references so a cited chunk can be opened.

**E-J:** F57-S01

---

#### Context Compression
**Labels:** Stretch Goals · Sprint 5 (Dec 1–Dec 9) · Ben

**Previously:** SM-14

**Acceptance criteria**
- **WHEN:** a signed-in member asks a question in a conversation that already has earlier messages.
- **THEN:** the agent is given that member's own saved earlier messages, limited to the most recent N complete exchanges (N set in backend configuration, no exchange cut partway), so a follow-up is answered in context.

Built so far (Nov 11): each person's chat messages are saved and sent back to the agent as history; the recent-N limit is not built.

**Notes:** Saved history survives a later change to the owner's membership, role or a record's visibility, while any new tool call is permission-checked (F60). The conversation is stored complete, separately from tasks, and readable only by its owner (F59; built, and covered on the Agent Loop card).

**Implementation steps**
1. Messages are saved per user (built).
2. Limit the history passed to the agent to the last N complete exchanges.

_Simplified Nov 10: a fixed recent-history limit replaces token budgeting and older-history summaries. The original criteria are on the backup board, https://trello.com/b/Ng2Fwbqy/ingenious._

**E-J:** none listed on the card. Its notes cite F59 and F60; v1 listed F59 to F65 for SM-14.

---

### Skeletal Product Completed

#### CRUD task
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · Jack

**Acceptance criteria**
- **WHEN:** a member uses the Tasks tab to see tasks (All or My) and open one, or an Executive or the Leader creates, edits or deletes a task.
- **THEN:** they see the tasks they may see in Todo and Completed with overview, due date, to-dos and people; a new task is saved in Todo (an executives-only task only goes to Executives and the Leader); edits to overview, to-dos, due date and status are saved and recorded in the task's history; a deleted task is permanently removed and the app returns to the list.

**E-J:** none listed on the card.

---

#### CRUD meeting
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · Jack

**Acceptance criteria**
- **WHEN:** a member opens the Meetings tab, or an Executive or the Leader registers a Zoom meeting or deletes a meeting.
- **THEN:** the list shows each meeting they may see with title, time and status (Waiting, Fetching, Needs summary, Ready or Problem); a registered meeting is saved to the organization with its visibility; a deleted meeting is permanently removed and its tasks stay.

**Notes:** Registering a meeting does not save Zoom's summary; Get Zoom Summary saves it in a later step.

**E-J:** none listed on the card.

---

#### CRUD organization
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · Jack

**Previously:** SM-06

**Acceptance criteria**
- **WHEN:** a signed-in user creates, switches to or (as the Leader) deletes an organization from the Organization tab.
- **THEN:** a new organization (unique name; a taken name shows the server's error) makes them its Leader and the app switches to it; the screen lists their organizations with their role and the app switches to the one picked; deleting removes the organization with its meetings, tasks and history for everyone. Renaming is not built.

**E-J:** none listed on the card. Role-Based Visibility places F11-S01 (the founder becomes Leader) here.

---

#### CRUD people
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · Jack

**Previously:** SM-09, SM-16

**Acceptance criteria**
- **WHEN:** a signed-in user joins an organization, a member opens its People list, or the Leader or an Executive manages or removes people (or a Member or Executive leaves).
- **THEN:** a joiner is added as a Member; the list shows Leader, Executives and Members with (You) marked; the Leader can change a role (after a preview of the executives-only tasks a demoted person loses, which are then removed in that organization only and not restored if the person is promoted again; a request from anyone but the Leader, or for a person who is not a member, is rejected) or transfer leadership (the former Leader stays an Executive); a Member can be removed, an Executive must be set to Member first, and the Leader cannot leave before transferring.

**E-J:** none listed on the card.

---

#### CRUD account
**Labels:** Skeletal Product · Sprint 2 (Oct 23–Nov 5) · Jack

**Acceptance criteria**
- **WHEN:** a user creates an account, signs in, signs out or deletes their account.
- **THEN:** a valid sign-up creates the account and signs them in (invalid input shows the server's error); sign-in returns a ticket sent with every request, sign-out ends the session on the server, and a session the server ended returns the app to Welcome; deleting removes them from every organization and deletes their chat history, and is refused while they lead one.

**E-J:** none listed on the card.

---

#### Zoom Authentication
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-01

**Acceptance criteria**
- **WHEN:** a signed-in user taps Connect Zoom and approves access in Zoom.
- **THEN:** the server keeps the Zoom connection, its tokens never reach the phone or any response, and connecting grants no organization or meeting access.

*Built as Connect Zoom in the app (see the CRUD account card). Zoom authorization is separate from app sign-in here, so account creation is not gated on it.*

**Notes:** Account creation is not gated on Zoom (F04-S01 and F04-S02 are not built), as the note above says. Renewing the Zoom token (F06) is on Zoom Token Renewal, and the sign-in check on requests (F87-S01) is on Sign-In Check on Requests.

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

**E-J:** F03, F04, F05, F06 · amendments: F87 · scoping feature: `zoom_oauth`

---

#### Zoom Token Renewal
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-01

**Acceptance criteria**
- **WHEN:** a request needs Zoom and the saved access token is about to expire.
- **THEN:** the server renews it and the request uses the renewed connection; if Zoom refuses, a connection problem is reported and no success is faked.

**Notes:** Skeletal needs this: a meeting ends hours after the member authorized. Split from Zoom Authentication (F06-S01, F06-S02).

**E-J:** F06 · scoping feature: `zoom_oauth`

---

#### Sign-In Check on Requests
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-01

**Acceptance criteria**
- **WHEN:** a request carries no valid sign-in ticket.
- **THEN:** it is refused, no record is read and nothing is changed.

**Notes:** Split from Zoom Authentication (F87-S01). The app sending the ticket with each request, and signing out on a 401 response, are on the CRUD account card.

**E-J:** amendments: F87 · scoping feature: `zoom_oauth`

---

#### Meeting Registration
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-02

**Acceptance criteria**
- **WHEN:** an Executive or the Leader registers a Zoom meeting they host, by its number, for their organization.
- **THEN:** the meeting is saved once, owned only by that organization, with the visibility they chose; a request from a Member or a non-member, or for a Zoom number that already has a pending meeting in that organization, is rejected and nothing changes.

**Notes:** The old wording rejected a meeting already registered by any organization (F92-S01). The code only blocks a second pending meeting with the same Zoom number in the same organization, so the clause follows the code.

**Implementation steps**
1. Schema: `organizations`, `memberships` (user, org, role = executive | ordinary), `meetings` (org, Zoom meeting identity, visibility, title/time/department/people metadata, created-by).
2. Registration operation taking the target organization explicitly.
3. Check current membership and role *in that organization only* (executive elsewhere grants nothing).
4. Validate visibility vs. role; reject rather than coerce.
5. Persist exactly one organization per meeting; enforce uniqueness on the Zoom identity.
6. Expose a lookup "Zoom meeting identity → registration → organization" for the webhook intake (SM-03).
7. Refuse the caller's own personal meeting ID (it is reused for every meeting a host holds), and a meeting the caller does not host.

**E-J:** F08, F09, F10 · amendments: F92 · scoping feature: prerequisite for `zoom_webhook_ingestion`

---

#### Role-Based Visibility
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-06

**Acceptance criteria**
- **WHEN:** a member lists or opens meetings and tasks in an organization.
- **THEN:** they see only what their current role allows (Executives and the Leader both kinds, Members only everyone-visible ones, outsiders nothing), a change shows on the very next read, and a hidden record looks the same as one that does not exist.

**Notes:** Test matrix: access is exercised across requester (non-member, ordinary, executive, leader, executive-elsewhere-only, leader-elsewhere-only) × record type × visibility × operation (E-J Amendments §7). Department labels, listed meeting people and roles in other organizations grant nothing. Moved: a task and its meeting having different visibility (F17, F77-S02) is on Task and Meeting Visibility; the founder becomes Leader (F11-S01) is on CRUD organization; two members cannot read each other's conversations (F87-S02) is on Agent Loop.

**Implementation steps**
1. Schema fields: `meeting.visibility`, `task.visibility` (independent), `membership.role`, organization leader.
2. Organization creation sets founder = leader + executive.
3. One central authorization module: `can_view_meeting`, `can_view_task`, `can_view_chunk` — evaluated from **current** membership/role on every read.
4. Chunk access resolves through its task, never through its meeting.
5. Route every read (summary, transcript, task, chunk) through the module; cross-organization → deny.
6. Role-matrix tests: executive / ordinary / outsider / executive-elsewhere × both visibilities × meeting vs task.

**E-J:** F11, F16, F17 · amendments: F76, F77, F87 · scoping feature: `rbac_access_filtering`

---

#### Task and Meeting Visibility
**Labels:** Skeletal Product · Sprint 1 (Oct 9–Oct 22) · Ben

**Previously:** SM-06

**Acceptance criteria**
- **WHEN:** a task and the meeting it came from have different visibility.
- **THEN:** each follows its own: a Member can read an everyone-visible task from an executives-only meeting (not the meeting), and an everyone-visible meeting without its executives-only tasks.

**Notes:** Split from Role-Based Visibility (F17-S01, F77-S02). Chunk reads named in the old criteria are not built (no chunks exist yet).

**E-J:** F17 · amendments: F77 · scoping feature: `rbac_access_filtering`

---

#### Get Zoom Summary
**Labels:** Skeletal Product · Sprint 3 (Nov 6–Nov 18) · Ben

**Previously:** SM-04

**Acceptance criteria**
- **WHEN:** an Executive or the Leader taps Get Zoom summary on a registered meeting, sees its ended Zoom sessions from the past month, and picks one.
- **THEN:** Zoom's summary is saved for that meeting only and its status becomes ready; a session already used by another meeting, or a meeting whose summary is already ready, is rejected with nothing changed; a failed fetch shows an error that can be retried.

**Notes:** No secrets or summary text appear in routine logs (F71-S01).

**Implementation (built)**
1. POST /zoom/meeting/sessions lists ended sessions; POST /zoom/meeting/transcript links the chosen session and saves the summary (core/handlers/zoom.py).
2. App: "Get Zoom summary" on a meeting's screen.

_Rewritten Nov 10: an Executive picks the ended session by hand, replacing the webhook-driven transcript download, its queue and automatic retries (SM-03 and SM-07 were cut). The original criteria are on the backup board, https://trello.com/b/Ng2Fwbqy/ingenious._

**E-J:** none listed on the card. Its notes cite F71-S01; v1 listed F02, F26, F27, F29, F30, F31, F37-S01, F71 and F73-S01 for SM-04, and the rest is cut (see [Cut or deferred](#6-cut-or-deferred)).

---

### MVP Completed

#### Change Meeting Visibility
**Labels:** MVP · Sprint 4 (Nov 19–Nov 30) · Ben

**Previously:** SM-09

**Acceptance criteria**
- **WHEN:** an Executive or the Leader taps Who can see this on a meeting, picks Everyone or Executives only, optionally applies it to the meeting's tasks, and saves.
- **THEN:** the meeting's visibility changes, and before saving the app showed which tasks would change and who would be removed from them; a Member's request is rejected.

**Notes:** Test notes for Change Task Visibility (the card after this one), kept from the old criteria: a forced failure after the visibility is saved but before the assignees are removed leaves the task's visibility and assignees exactly as before (F74-S01); making a task executives-only while an eligible Member is being assigned never ends with a Member assigned to an executives-only task, and a demotion racing a visibility change behaves the same (F74-S02, F74-S03).

**Implementation steps**
1. Visibility-change operation, executive-only.
2. Assignment add/remove operations with one shared **eligibility validator** (member of org + eligible for the task's visibility) — reused by SM-10.
3. Transactional cleanup: executive-only change removes ordinary assignees; demotion removes executive-only assignments.
4. Leader-only executive-list add/remove (F12).
5. Tests for atomicity (no half-applied states) and no auto-restore.
6. Meeting visibility change with an optional, executive-initiated "also apply to the tasks this meeting created" choice (repairs tasks created under the wrong visibility when a member-hosted meeting was registered `everyone` first).

**E-J:** F12, F18, F19, F20, F21 · amendments: F74, F84, F85 · scoping feature: `rbac_access_filtering` (management)

---

#### Change Task Visibility
**Labels:** MVP · Sprint 4 (Nov 19–Nov 30) · Ben

**Previously:** SM-09

**Acceptance criteria**
- **WHEN:** an Executive or the Leader changes who can see a task.
- **THEN:** the change takes effect, a task made executives-only loses its Member assignees in the same change (the app lists them before saving), and a Member's request is rejected.

**Notes:** Test notes: a forced failure after the visibility is saved but before the assignees are removed leaves the task's visibility and assignees exactly as before (F74-S01); making a task executives-only while an eligible Member is being assigned never ends with a Member assigned to an executives-only task, and a demotion racing a visibility change behaves the same (F74-S02, F74-S03).

**Implementation steps**
1. Visibility-change operation, executive-only.
2. Transactional cleanup: executive-only change removes ordinary assignees; demotion removes executive-only assignments.
3. Tests for atomicity (no half-applied states) and no auto-restore.

**E-J:** F18, F20 · amendments: F74 · scoping feature: `rbac_access_filtering` (management)

---

#### Assign People to Tasks
**Labels:** MVP · Sprint 4 (Nov 19–Nov 30) · Ben

**Previously:** SM-09

**Acceptance criteria**
- **WHEN:** an Executive or the Leader adds or removes people on a task.
- **THEN:** the assignees change; assigning a Member to an executives-only task is refused and the task's visibility stays as it was.

**Implementation steps**
1. Assignment add/remove operations with one shared **eligibility validator** (member of org + eligible for the task's visibility) — reused by SM-10.

**E-J:** F19 · scoping feature: `rbac_access_filtering` (management)

---

#### Track Task History
**Labels:** MVP · Sprint 5 (Dec 1–Dec 9) · Ben

**Previously:** SM-10

**Acceptance criteria**
- **WHEN:** a task is created from a meeting's summary, or changed by an Executive or the Leader.
- **THEN:** the task's History screen shows a new entry with what it became, its source (the meeting or the editor) and the time; earlier entries stay, and the latest is the task's current state.

**Notes:** Not built, so not part of the clause: a later meeting changing an existing task (every summary task is saved as a new task), evidence-time ordering and equal-time rules (the highest history entry is current regardless of its timestamp), and the open decision O-4 on a change with no usable evidence timestamp. The implementation steps below are the original plan; steps 2 and 3 (updating a task from a later meeting) are not built, and the built version stores complete snapshots in tasks_history.

**Implementation steps**
1. Schema: `tasks` (current-version pointer), `task_versions` (evidence timestamp, processing timestamp, processing order, status, overview, due date, to-dos, assignees).
2. LLM update step with the relevant evidence dates in context.
3. Save-and-compare in **one atomic operation** against the latest current version (no stale-worker overwrite).
4. Assignee resolution against organization members, reusing SM-09's validator.
5. Operations to read the current version and the full history (visibility-checked via SM-06).
6. Produce the summarized task list: ID, name, due date, assignees, to-dos.

**E-J:** F46, F47, F48, F49, F50, F51 · amendments: F81 · scoping feature: `llm_task_versioning`

---

### Stretch Completed

#### Change Membership
**Labels:** Stretch Goals · Sprint 5 (Dec 1–Dec 9) · Jack

**Previously:** SM-16

**Acceptance criteria**
- **WHEN:** the Leader picks another member and confirms Transfer leadership.
- **THEN:** that member becomes the only Leader and an Executive and the former Leader stays an Executive; a request from anyone else, a transfer to oneself or an outside successor is rejected and nothing changes.

**Notes:** Test notes: two leadership transfers submitted at the same moment end with exactly one succeeding, exactly one Leader who is an Executive, and the former Leader still an Executive (F74-S04); a transfer with a failure forced between ending the old leadership and starting the new fails and the original Leader is still Leader and Executive (F74-S05). A transfer in a one-member organization is rejected and the founder stays Leader (F84-S01). The Leader removing their own executive status is rejected and the Leader is unchanged (F84-S06). Removing and leaving are on Remove Member and Leave, the card after this one.

**Implementation steps**
1. Transactional leadership transfer — exactly one leader at all times.
2. *E-H states a full membership-management interface is out of scope, so these sit below the MVP line.*

**E-J:** F13 · amendments: F74, F84

---

#### Remove Member and Leave
**Labels:** Stretch Goals · Sprint 5 (Dec 1–Dec 9) · Jack

**Previously:** SM-16

**Acceptance criteria**
- **WHEN:** an Executive or the Leader removes a Member, or a Member or Executive taps Leave.
- **THEN:** the person's access and assignments in that organization are removed and other organizations are unchanged; an Executive must be set to Member first, the Leader cannot be removed, and the Leader cannot leave before transferring.

**Implementation steps**
1. Guard rails on leave / relinquish.
2. Member-removal operation with access and assignment cleanup limited to that organization.
3. *E-H states a full membership-management interface is out of scope, so these sit below the MVP line.*

**E-J:** F14, F15, F22 · amendments: F85

---

## 3. Coverage check — every E-J feature has a home

| E-J feature(s) | v1 card | Home in v2 |
| --- | --- | --- |
| F01 | SM-13 | Agent Loop (F01-S01, the streaming answer) |
| F02 | SM-04 | cut (SM-04 remainder, see [Cut or deferred](#6-cut-or-deferred)) |
| F03 | SM-01 (S01), SM-05 (S02) | Zoom Authentication (S01); Summary Task and Detail Extraction (S02) |
| F04, F05 | SM-01 | Zoom Authentication (F04-S01 and F04-S02 are not built: account creation is not gated on Zoom) |
| F06 | SM-01 (S01, S02 renewal), SM-07 (deauthorization) | Zoom Token Renewal (renewal); deauthorization: cut (SM-07) |
| F07 | SM-03 | cut (SM-03) |
| F08, F09, F10 | SM-02 | Meeting Registration |
| F11 | SM-06 | CRUD organization (F11-S01; Role-Based Visibility's trace line also lists F11) |
| F12 | SM-09 | CRUD people (Leader-only role change; Change Meeting Visibility's trace line also lists F12) |
| F13, F14, F15 | SM-16 | F13: Change Membership; F14, F15: Remove Member and Leave |
| F16, F17 | SM-06 | F16: Role-Based Visibility; F17: Task and Meeting Visibility (Role-Based Visibility's trace line also lists F17) |
| F18, F19, F20, F21 | SM-09 | F18: Change Meeting Visibility (meeting) and Change Task Visibility (task); F19: Assign People to Tasks; F20: Change Task Visibility; F21: CRUD people (demotion cleanup; Change Meeting Visibility's trace line also lists F21) |
| F22 | SM-16 | Remove Member and Leave |
| F23, F24 | SM-03 | cut (SM-03) |
| F25 | SM-03, SM-04, SM-07 | cut (SM-03, SM-07 and the SM-04 remainder) |
| F26, F27, F29, F30 | SM-04 | cut (SM-04 remainder) |
| F28, F33, F34, F35, F36 | SM-07 | cut (SM-07) |
| F31 | SM-04 | cut (SM-04 remainder) |
| F32, F38–F41 | SM-05 | Summary Task and Detail Extraction (the SM-05 remainder is cut; the card lists no F numbers, so this follows its Story map line) |
| F37 | SM-04 (S01), SM-07 (S02) | cut (SM-04 remainder, SM-07) |
| F42, F43, F44-S01 | SM-08 | cut (SM-08) |
| F45 | SM-05 | Summary Task and Detail Extraction (Processing details) |
| F44-S02, S03; F46–F51 | SM-10 | Track Task History (built part only; see its Notes for what is not built) |
| F52 | SM-11 | Chunk Embedding |
| F53, F54, F55 | SM-12 | cut (SM-12) |
| F56, F57, F58 | SM-13 | F56: RAG; F57: Cited Chunk Reference; F58-S01: RAG (Notes) |
| F59–F65 | SM-14 | F59: Agent Loop; F60, F65: Context Compression; F61–F64: replaced by Context Compression's fixed recent-N limit (token budgeting and summaries cut) |
| F66 *(proposed)* | SM-01 (optional step) | Zoom Authentication (optional step 5; not built) |
| F67 *(proposed)* | SM-05 | Summary Task and Detail Extraction (Notes: tasks are created under the meeting's visibility) |
| F68, F69, F70 *(proposed)* | SM-15 | cut (SM-15) |
| F71 | SM-04 | Get Zoom Summary (F71-S01) |
| F72 *(scope boundaries — not a feature)* | all cards | all cards |
| F73 | SM-04 (S01), SM-13 (S02–S09) | cut (queued agent worker dropped: chat runs in the request service, see Agent Loop and RAG) |

**E-J v2 Amendments.** [Exhibit E-J Amendments](Exhibit%20E-J%20Amendments.md) adds F74–F92 and amends some existing scenarios; E-J's own F-numbers are unchanged. Each card's E-J line above lists the amendment features it carries (for example F92 on Meeting Registration, F77 on Task and Meeting Visibility, F81 on Track Task History, F87 on Sign-In Check on Requests); amendment scenarios on cut cards (F24, F26, F78, F80) have no card. Its §9 maps each new feature to a v1 card; use [From v1 to v2](#7-from-v1-to-v2) to find the current card. User decisions of October 13, 2026 resolve O-1/O-2: new tasks inherit their creating meeting's audience; processing reports are available to people with current meeting access, while processing errors/source-error and failed-assignment diagnostic details are registrant-only subject to current access (D-4/D-5, F86-S01–S05). New registrations default to Everyone, with audience chosen during registration (D-6). Later task/meeting audiences remain independent. Product acceptance still requires the applicable technical and usability evidence.

---

## 4. Out of scope (carry over from E-H; do **not** appear as features)

All UI/UX (screens, navigation, chat presentation, mobile streaming); Google Calendar sync; availability heat maps; Zoom meeting creation/cancellation; standalone manual transcript upload; push notifications and reminders; group-management workflows; a full membership-management interface; cross-organization shared records; BM25 / hybrid / metadata ranking; approximate vector search.

## 5. Merge-risk notes (assignment: features sharing the same code are merged and counted once)

**Merged on the board.** Under the course rule, the five CRUD cards each hold what were separate create, view, modify and delete cards for one area: CRUD task (4 cards), CRUD meeting (4), CRUD organization (3), CRUD people (4) and CRUD account (4), 19 cards in all, now archived. Each CRUD card is one feature with one WHEN/THEN. Two of the old per-operation cards sit on their own cards instead: modify meeting is Change Meeting Visibility, and connect Zoom is Zoom Authentication.

**Split, not merged.** Chunk Embedding, RAG and Cited Chunk Reference were split from one combined card because their triggers differ (embedding a chunk, answering a question, following a citation). They are different code paths (storing vectors, grounding an answer, opening a chunk under task rules); keep them separate in the repo so they are not judged duplicates.

**Overlaps still on the board.** These pairs list the same code (identical file and line range in their code links). The team should decide for each pair whether it is one feature (merge and count once) or whether each card has its own substantial logic.

- CRUD account and Zoom Authentication: all 8 of Zoom Authentication's code links are also on CRUD account.
- CRUD people with Remove Member and Leave (7 shared links) and with Change Membership (3).
- CRUD task with Change Task Visibility (4) and Assign People to Tasks (3); Change Task Visibility and Assign People to Tasks share 2.
- CRUD meeting with Summary Task and Detail Extraction (6), Meeting Registration (5), Get Zoom Summary (5) and Change Meeting Visibility (5).
- Role-Based Visibility and Task and Meeting Visibility share 3 links (all of Task and Meeting Visibility's).
- Assign People to Tasks and Track Task History: their steps name one shared assignment-eligibility validator (v1 SM-09 and SM-10). Keep it a small shared function; each card's own logic (assignment changes vs. history entries) must be substantial.

---

## 6. Cut or deferred

Features of v1 that have no card on the board. "Tier" is the v1 tier.

| v1 feature | Tier (v1) | Status on the board | Why it is not on the board |
| --- | --- | --- | --- |
| SM-03 · Zoom notice intake | Skeletal Product | Cut; card archived | Replaced by the manual summary pick: an Executive picks the ended Zoom session on Get Zoom Summary instead of a Zoom notice starting the download (Get Zoom Summary note: "SM-03 and SM-07 were cut"). |
| SM-07 · Resilient processing & recovery | MVP | Cut; card archived | Replaced by the manual summary pick, which dropped the webhook-driven download, its queue and its automatic retries (Get Zoom Summary note: "SM-03 and SM-07 were cut"). |
| SM-08 · Cross-meeting task matching | MVP | Removed from the board; not archived | Removed from the board; reason not recorded. Not built: every summary task is saved as a new task (Track Task History notes). |
| SM-12 · Permission-filtered semantic search | MVP | Removed from the board; not archived | Removed from the board; reason not recorded. Not built: the assistant cannot yet look up tasks or meetings (Agent Loop). RAG and Chunk Embedding still plan retrieval. |
| SM-15 · Current-task enrichment for answers | Stretch Goals | Cut; card archived | Removed from the board; reason not recorded. |
| SM-05 remainder | Skeletal Product | Removed from the board; not archived | Removed from the board; reason not recorded. It covered a chunk that names two tasks or none, and a meeting with no tasks. |

Parts of v1 cards that stayed on the board but are not on it any more, or are not built:

| v1 card | Part not on the board | Source |
| --- | --- | --- |
| SM-04 (now Get Zoom Summary) | Webhook-driven transcript download, its queue, automatic retries, duplicate-safe storage and source-error entries (F02, F26, F27, F29, F30, F31, F37-S01, F73-S01). | Get Zoom Summary was rewritten on Nov 10: the Executive picks the ended session by hand, replacing these. |
| SM-13 (now RAG) | Queued agent worker criteria (F73-S02 to S09). | RAG note: the queue and worker criteria stay dropped because chat runs in the request service. |
| SM-14 (now Context Compression) | Token budgeting, older-history summaries and the summary-failure fallback (F61–F64). | Context Compression: a fixed recent-history limit replaces them (simplified Nov 10). |
| SM-01 (now Zoom Authentication) | Account creation gated on Zoom (F04-S01, F04-S02). | Zoom Authentication note: not built. |
| SM-10 (now Track Task History) | A later meeting changing an existing task, evidence-time ordering and equal-time rules, and open decision O-4. | Track Task History Notes: not built, although the card is ticked complete. |

---

## 7. From v1 to v2

| v1 id | v1 name | v1 tier | v2 card(s) |
| --- | --- | --- | --- |
| SM-01 | Zoom account connection | Skeletal Product | Zoom Authentication, Zoom Token Renewal, Sign-In Check on Requests (split) |
| SM-02 | Meeting registration & organization routing | Skeletal Product | Meeting Registration |
| SM-03 | Zoom notice intake | Skeletal Product | cut |
| SM-04 | Transcript download & duplicate-safe storage | Skeletal Product | Get Zoom Summary (manual pick); the rest cut |
| SM-05 | Structured summary & task chunks | Skeletal Product | Summary Task and Detail Extraction; the remainder cut |
| SM-06 | Role-based visibility | Skeletal Product | Role-Based Visibility, Task and Meeting Visibility (split); CRUD organization |
| SM-07 | Resilient processing & recovery | MVP | cut |
| SM-08 | Cross-meeting task matching | MVP | cut |
| SM-09 | Executive controls & assignment rules | MVP | Change Meeting Visibility, Change Task Visibility, Assign People to Tasks (split); CRUD people (role change) |
| SM-10 | Task tracking with dated versions | MVP | Track Task History (built part only) |
| SM-11 | Chunk embedding | MVP | Chunk Embedding |
| SM-12 | Permission-filtered semantic search | MVP | cut |
| SM-13 | Grounded answering | MVP | RAG, Cited Chunk Reference; the streaming answer is on Agent Loop |
| SM-14 | Conversation history & input budgeting | Stretch Goals | Context Compression; saved history per person is on Agent Loop |
| SM-15 | Current-task enrichment for answers | Stretch Goals | cut |
| SM-16 | Leadership transfer & member removal | Stretch Goals | Change Membership, Remove Member and Leave (split); CRUD people (transfer, remove, leave) |

CRUD task, CRUD meeting and CRUD account carry no Story map line on the board. The per-operation cards they replaced (now archived) were tagged SM-06, SM-09 and SM-10 (tasks); SM-02, SM-04, SM-05, SM-06 and SM-09 (meetings); and SM-01 (account).
