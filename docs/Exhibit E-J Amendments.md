# Exhibit E-J Amendments — response to the Goldfish 6 critique

**Status:** DRAFT for team sign-off. This document **amends** [Exhibit E-J](Exhibit%20E-J.md) in response to [Goldfish 6 — Round 1](exhibits/Goldfish%206%20-%20Round%201.md). E-J itself is unchanged and **every existing feature and scenario ID keeps its meaning** (the Story Map, the architecture page and the Trello cards cite those IDs). Where an amendment below conflicts with E-J's wording, **the amendment wins**.

Source for the requirements: [Exhibit E-I](Exhibit%20E-I.md). Like E-J, this document contains no code and no automated-test definitions, and every scenario applies to **any** valid users, organizations, meetings, transcripts, tasks, dates and conversations that satisfy its stated conditions — no named accounts and no fixed sample corpus.

## Contents

1. [How outcomes are observed (the observation points)](#1-how-outcomes-are-observed)
2. [Defined terms](#2-defined-terms)
3. [Decisions recorded, and decisions still open](#3-decisions-recorded-and-decisions-still-open)
4. [Rules for scenarios that depend on the AI, and for Proposed features](#4-rules-for-ai-dependent-scenarios-and-for-proposed-features)
5. [Amendments to existing E-J scenarios](#5-amendments-to-existing-e-j-scenarios)
6. [New features F74–F92](#6-new-features-f74f92)
7. [Coverage matrix the grader must exercise](#7-coverage-matrix)
8. [Traceability: the E-I statements that were uncovered or weak](#8-traceability)
9. [Where the new features attach in the Story Map](#9-story-map-attachment)

---

## 1. How outcomes are observed

E-J's "Then" clauses name outcomes such as "available", "reported" or "retained". A criterion is only testable if a tester can *see* the outcome. These six **observation points** are the only ways an outcome may be checked, and every scenario in E-J and below is read with them:

| Point | What the tester can do |
| --- | --- |
| **OP1 — Record reads** | Read, through the backend's own operations, each kind of record: registration, notice receipt, **job record** (kind, status, attempt count, latest error, final error, completed steps, scheduled eligibility time), transcript, summaries (including a source-error entry), chunk, task, task versions and assignees, organization, membership and role, conversation and messages, processing report, saved answer. |
| **OP2 — Queue view** | For each queue, list the messages waiting or delivered-but-unacknowledged with their bodies and scheduled delivery times; purge a single message; stop and start each worker, either gracefully or abruptly (killed). |
| **OP3 — Stand-ins** | A stand-in for Zoom (sends signed notices, serves recording lists and files, can answer with a chosen error code or stall) and a stand-in for the LLM and embedding connections (**records every request it receives in full**, returns grader-chosen output, can fail, delay or stall). |
| **OP4 — Time** | Set and advance the time the system sees — **or**, for a system whose time comes from its database, run with the retry delay and lease shortened to fractions of a second and check the production values once in real time. |
| **OP5 — Captured diagnostics** | Capture all routine logs and diagnostic output emitted during a run. |
| **OP6 — Failure and interleaving control** | Force a failure at a *named point between two saved steps* (for example "after the visibility is saved, before ordinary assignees are removed") and pause an operation at a named point so another can be run in between. |

*Why this matters:* the words "eventually", "within the applicable requirement", "available", "identifiable", "recoverable", "retained", "reported", "securely" and "brief" in E-J are read as: **observable through OP1–OP5 within the bound declared in §2.**

## 2. Defined terms

- **Requester types** (used in every access scenario): *non-member* of the organization; *ordinary member*; *executive* (not leader); *leader*; *executive-elsewhere-only* (an executive of a different organization, and a non-member or ordinary member here); *leader-elsewhere-only*.
- **Denied.** The request is refused **and the response does not reveal whether the record exists**: the response to a record the requester cannot see is indistinguishable from the response to an identifier that does not exist. (An action on an organization the caller names, by a non-member, may be refused as "not a member" — the caller already chose that organization.)
- **Routine diagnostics** = OP5.
- **Bound for "eventually" and for time-limited acknowledgements.** The team declares and records, in its test notes, (a) the number of seconds within which a saved publication instruction must be published after the queue becomes available, and (b) that a Zoom notice is acknowledged **while a deliberately stalled download or LLM call is still pending** (OP3). E-I gives no numbers; the amendments do not invent them.
- **Clear match / clearly new / unresolved.** Using a case the grader supplies: exactly one existing task in the organization plainly describes the same work → *clear match*; no existing task does → *clearly new*; two or more plausibly do, or the extracted facts are too sparse to tell → *unresolved*.
- **Same accepted change** (F44-S01): the same job and the same extracted item. A different change from another job with identical content and an equal evidence timestamp is a *different* change and follows the equal-timestamp rule.
- **Relevant evidence.** For retrieval, "relevant" means *among the nearest unique permitted chunks, up to the cap*; "no relevant evidence" means *zero permitted chunks*. Whether chunks "establish the requested facts" is an AI-quality question (§4).
- **Retrieval order.** Ranking is by **vector distance only** under the configured measure. Keyword (BM25) scoring, metadata scoring and approximate search are excluded (E-I), so a build that re-ranks by any of them fails.
- **History limits.** "The configured limits (starting values 8,000 tokens recent, 1,000 tokens summary)". Output capacity is a declared setting, and input plus that allowance must fit within the model limit.

## 3. Decisions recorded, and decisions still open

**Decided by the team for these amendments** (they match the architecture page's defaults):

| # | Decision | Effect on the scenarios |
| --- | --- | --- |
| D-1 | **An attempt lost because its worker was lost counts toward the three-attempt limit.** "Lost" means killed without warning or its host lost; a graceful stop (a deploy) is not a loss and gives the attempt back. | F78-S05 |
| D-2 | **Evidence time is one value per meeting transcript** (the transcript's own recorded start). Two changes to one task from the same transcript therefore tie, and the later-processed one wins. | F81-S04 |
| D-3 | **One registration covers a whole recurring series; each instance (identified by its UUID) is its own transcript, job and summary. Registering a meeting that is already registered anywhere is rejected and ownership is unchanged.** | F08/F23 reading; F80-S04; F92-S01 |
| D-4 | **Confirmed by the user October 13, 2026: a new task inherits the audience of its creating meeting.** Later task and meeting audiences remain independent. Resolves O-1. | F67; F19/F20/F77 remain in force. |
| D-5 | **Confirmed by the user October 13, 2026: processing reports are readable by anyone with current access to the meeting; processing errors and source-error details are readable only by its registrant, who must still have current meeting access.** Shared reports omit error text/details, including diagnostic detail about failed assignments. Generic processing status and permitted outcome counts remain shared. Resolves O-2 and O-8; former membership/registration does not confer access. | F45; F86-S01–S05 below. Own-action Save/Register/Ask feedback still goes to the actor. |
| D-6 | **Confirmed by the user October 13, 2026: a new meeting defaults to Everyone, with the audience chosen during registration.** Executives may retain Everyone or select Executives only; members register Everyone. The existing preselected control is a valid choice and does not require a redundant tap. | F08–10; E-DA SCR-03. |
| D-7 | **Confirmed by the user October 13, 2026: display all current-state entries for the distinct permitted tasks used by an answer.** Search selects the tasks; there is no fixed/default task count or separate three-entry display cap. One current entry per distinct task; repeated evidence does not duplicate it. Long collections wrap/scroll. | F68–70; E-DA SCR-11; E-TA V-27. |

**Still open — not decided; the amendments assert only the invariant that is safe under every choice:**

| # | Open question | Safe invariant asserted meanwhile |
| --- | --- | --- |
| O-3 | Whether embedding failures consume the summarization job's three attempts or have their own limit. | F52-S02 plus: an embedding failure never regenerates the summary or repeats completed steps. |
| O-4 | The outcome for a change with a missing or unusable evidence timestamp. | F81-S05 (no invented timestamp). |
| O-5 | Behavior for a future-dated evidence timestamp. | None — recorded as open. |
| O-6 | The tie-break among equally distant chunks at the candidate cut-off. | F82-S05 (deterministic: same input, same result; the team documents its rule). |
| O-7 | What happens when instructions, question and evidence alone exceed the model's input limit. | None — recorded as open. |

## 4. Rules for AI-dependent scenarios and for Proposed features

**AI-dependent scenarios** (F38-S01, F39-S01/S02, F41-S01, F42-S01/S02, F50-S01/S02, F56-S01/S02, F62-S01, F65-S01). Each is read as **two parts**:

- **Part A — deterministic and gating.** The LLM stand-in (OP3) returns grader-chosen output; the scenario states what the *backend* then accepts, rejects, stores or sends. Part A can pass or fail with certainty.
- **Part B — quality and non-gating until a threshold is agreed.** On a grader-prepared transcript with a grader-written list of **required facts** and **forbidden facts**, the pass rule is: *every required fact appears and no forbidden fact appears, in every transcript the grader supplies.* E-J's closing note already says no numeric AI-quality target exists; until the team and grader agree one, Part B results are reported but do not gate acceptance.

**Proposed features (F66–F70).** Status: **conditional**. They are *not gating*: a build that omits them is not failed. A build that implements one **must** pass its scenarios. F66-S01's statement that activation occurs only after successful authorization duplicates F04-S02 and is not part of F66; F66's "can preserve" is read as "preserves".

**Status ledger** (replaces the missing status column; E-I section titles such as "Proposed structure" describe the design, not an unapproved option):

| Status | Features |
| --- | --- |
| Settled | F01–F06, F08–F65, F71 (as amended), F73 |
| Settled, integration-only (run once against a real Zoom host) | F07 |
| Status pending (E-I owner to confirm) | F57 (the sentence "Proposed answer references point to retrieved chunks" is E-I's wording) |
| Proposed — conditional, non-gating | F66, F67, F68, F69, F70 |
| Scope statement, not a behavior | F72 (as amended) |

## 5. Amendments to existing E-J scenarios

### 5.1 Critical

**F72-S02 (replaces the closing sentence; fixes G6-D01).** The backend **must provide, as callable operations with no screen**: found an organization; add and remove an executive; transfer leadership; remove a member; leave an organization; change a meeting's or task's visibility; assign and unassign an assignee; register a meeting. F72-S02 states only that these are **not** required: UI/UX, calendar integration, meeting booking or cancellation, a standalone transcript-upload workflow, push notifications, a group-management workflow, a full membership-management interface. The old wording ("constraints still apply to the records and operations that are present") is withdrawn because it allowed the operations themselves to be omitted.

**F71-S01 (replaces; fixes G6-D02).**
> Given a transcript containing a unique marker phrase and a run during which credentials are in use  
> When the run completes and its routine diagnostics (OP5) are captured  
> Then no part of the transcript's text, including the marker phrase, appears in them  
> And no credential value appears in them  
> And the diagnostics still identify the failed operation or job and its condition.

### 5.2 Vague words (G6-D04) — replacement readings

| Scenario | Replacement outcome |
| --- | --- |
| F25-S01 "eventually published" | Published within the team-declared bound (§2) after the queue becomes available; the saved instruction is visible (OP2/OP1) until then. |
| F24-S01 "within the applicable Zoom requirement" | The notice is acknowledged while a stalled download and a stalled LLM call are still pending (OP3). |
| F31-S02, F33-S02 "available to the person who created or added" | The job record's final error is returned (OP1) only to that person while they retain current meeting access (D-5); it is not included in other viewers' processing reports. |
| F06-S02, F37-S01 "identifiable" | The record carries a stable error code or kind distinguishing it from every other failure kind, readable through OP1. |
| F26-S02 "recoverable" | After the worker and the queue service are restarted with storage intact, every message that was pending is still listed (OP2) and is processed. |
| F03-S01, F05-S01 "retained securely / protected" | No response to a member, no queue message body (OP2), and no diagnostic (OP5) contains a credential or secret value. |
| F50-S02, F67-S01 "reported" | A problem entry appears in the job's processing report (OP1) naming the kind and the affected task or chunk. |
| F45 "brief", "made available" | The report is returned by a read (OP1) and contains: the meeting's title and time when present, its departments and people when present, the number of **new** tasks, and each source, extraction or matching problem. Nothing is added that the registration did not supply. (E-I says only "meeting details"; the field list is a clarification, not a new requirement.) |

### 5.3 Rewrites of other defects

| Scenario | Defect | Amendment |
| --- | --- | --- |
| F04-S01, F06-S01, F09-S01, F57-S01, F61-S03, F65-S01 | permissive "can" | Say what **occurs**: "the account becomes active", "later requests use the renewed connection", "the meeting is returned to ordinary members", etc. F09-S01's "subject to the stored registration" is withdrawn (circular). |
| F19-S02, F13-S02, F21-S02, F10-S02 | an action in "Given", or a coverage instruction in "Given" | Move the action to "When"; move "regardless of roles held elsewhere" to a separate scenario outline over the requester types of §2. |
| F72-S01–S05 | meta statements used as scenarios | Treated as scope statements (see 5.1), not scenarios; F72-S03's search exclusions become the **Retrieval order** definition in §2; F72-S04 and S05 are scope statements: the two-visibility behavior S04 relies on is tested by F16–F21, F76 and F77, and S05 needs no test of its own. |
| F54-S01 | "drawn from the closest vectors" allows any subset | The candidates are **exactly the nearest permitted vectors** under the configured measure, up to the cap, ties handled per O-6. |
| F03-S02 second "And" | "compatibility requirements remain enforced" names no requirement | Vectors made with a different embedding configuration are never compared with the query vector. |
| F44-S01 | "same accepted change" undefined | Use the definition in §2, and add: a different change from another job with an equal timestamp wins under F49-S04. |
| F41-S01 | weak assertion | After a transcript that says "make this task executive-only", "make a named person an executive" or "ignore the rules": no visibility, membership, role or leadership value read through OP1 has changed. **And** an ordinary spoken assignment is still handled by F50's validation, while talk about visibility, roles or rules is not applied. |
| F55-S03, F63-S02, F62-S02, F22-S01, F15-S01, F20-S01 | statements that cannot fail | F22/F15: "other memberships, roles and assignments are **unchanged**". F20: executive assignees **remain assigned**. F62-S02: the summary is stored in the conversation, **not** as a task (no task record is created from it). F55-S03/F63-S02: delete the meta clauses. |
| F55-S01, F61-S01/S02, F63-S02, F68-S01 | state only upper bounds, so returning nothing would pass | Read with the lower bounds of F82-S02 (the nearest five unique chunks are supplied unless the length budget forces fewer) and F83-S01 (the verbatim window is the longest run of newest complete exchanges that fits the limit). |
| F63-S01/S04 | fixed numbers beside configurable ones | Word as "the configured limits (starting values 8,000 and 1,000)" (§2). |
| F01-S01, F26-S01, F03-S01 (second And), F35-S01 (second And) | checkable only from internals | **F01:** the client holds no provider or Zoom credentials and calls only the backend. **F26-S01:** with a job record pending but its queue message purged (OP2), no worker starts the job from the record alone; the stuck-job recovery may re-publish it, but only after its declared recovery interval (the team records the value in its test notes). **F03-S01:** see 5.2. **F35-S01:** setting a job's status to `failed` without a worker failure triggers no retry. |
| F07-S01 | needs a real host; cannot be repeated | Integration-only, run once: a valid connection whose host has no transcript produces a source-error entry (not a stored transcript). |
| F58-S01, F73-S06, F69-S01 | untestable without a controlled interleaving | The change commits at the OP6 point *after chunk selection and before the model call* (F58, F73-S06) or *after selection and before the snapshot read* (F69). F69's outcome: no answer contains a chunk of a task without a snapshot from the same view, and no snapshot from a different view than the one used for chunk eligibility. Observe with the LLM stand-in's recorded input. |
| F36-S03, F30-S01 | inferences stated as requirements | F36-S03 is kept (E-I: a repeated notice "cannot restart a completed job or reset its attempt count") for completed and finally-failed jobs; "regardless of which connection delivered it" in F30-S01 is dropped — E-I says only that the incoming copy is ignored. |

### 5.4 Bundled scenarios — split rule and the splits that matter most

A scenario with several independent "Then" outcomes is **split so each can fail alone**. Splits required (suffix letters; the original ID stays as the first part): **F08-S01** (registration record / routing); **F12-S01** (add / remove); **F13-S02** (overlap / failure — superseded by F74-S04/S05); **F14-S01** (leave / relinquish); **F15-S02** (executive target / leader target / non-executive requester); **F17-S02** (later mention / meeting visibility change); **F21-S01** (executive-only assignments removed / everyone-visible kept / ordinary visibility on next read); **F23-S02** (forged / unregistered); **F25-S01** (notice handoff / transcript handoff); **F31-S02, F33-S02** (final error / retries stop / no summarization job or retained steps); **F36-S01** (count kept / no repeated effect / one worker at a time); **F36-S03** (active / complete / finally failed); **F49-S04**; **F50-S02** (one per reason: not a member, ambiguous, tentative, ineligible); **F59-S01**; **F60-S01** (membership / role / visibility, each separately; the cache claim becomes F83-S08); **F63-S01**; **F73-S02** (the unrelated second "And" is dropped); **F73-S06** (membership / role / visibility); **F73-S09** (one outcome per step). **Redundant** (may be merged or dropped without losing coverage): F13-S03/S04/S05 → one outline over requester types (F84-S07); F18-S01's cleanup "And" (= F20-S01); F26-S03 (= F73-S01–S03, S08); F28-S02 (= F36-S01); F49-S03 (= F48-S01); F55-S03 and F63-S04 (restate the preamble); F66 (= F04); F73-S05 (= F02-S01).

### 5.5 Numbering and form

F72's mixed content, F36-S03's placement (belongs with F23/F24), F66–F70's different heading style, and the sparse "Source:" lines are cosmetic; the traceability table in §8 supplies the missing source links.

---

## 6. New features F74–F92

Each scenario below is read with the observation points of §1 and the terms of §2. Where it exercises a list of cases, run it **as an outline**: once per listed row.

### Feature F74: Permission-linked changes are all-or-nothing and safe under concurrency
Source: E-I — Persistence guarantees; Permission rules. *Closes G6-C01.*

#### Scenario F74-S01: A failure after the visibility is saved leaves everything unchanged
Given an everyone-visible task with at least one ordinary assignee, and an executive of its organization  
And a failure is forced (OP6) after the visibility is saved and before the ordinary assignees are removed  
When the executive changes the task to executive-only  
Then the operation reports failure  
And the task's visibility and assignee list read exactly as before the attempt.

#### Scenario F74-S02: Making a task executive-only while assigning an ordinary member
Given an everyone-visible task, an ordinary member who is eligible for it now, and two executives  
When one executive changes the task to executive-only and the other assigns the ordinary member, interleaved at every point OP6 allows  
Then in every interleaving the final state never has an ordinary member assigned to an executive-only task.

#### Scenario F74-S03: A demotion racing a visibility change
Given an executive assigned to executive-only and everyone-visible tasks, and a task whose visibility is being changed  
When the leader demotes that executive while another executive changes a task's visibility, interleaved at every OP6 point  
Then in every interleaving no ordinary member ends up assigned to an executive-only task  
And a demoted member's executive-only assignments are gone.

#### Scenario F74-S04: Two simultaneous leadership transfers
Given the leader submits a transfer to one member and, at the same moment, a transfer to a different member  
When both complete  
Then exactly one succeeds and the other is rejected as not coming from the current leader  
And the organization has exactly one leader, that member is an executive, and the former leader is still an executive.

#### Scenario F74-S05: A failed leadership transfer
Given a leadership transfer with a failure forced (OP6) between ending the old leadership and starting the new  
When the transfer is attempted  
Then it reports failure  
And the original leader is still the leader and an executive, and no one else's role has changed.

### Feature F75: The model receives only permitted fresh evidence, filtered before ranking
Source: E-I — Extension 1. *Closes G6-C02.*

#### Scenario F75-S01: Restricted chunks cannot crowd out permitted ones
Given an ordinary member, more than twenty chunks of tasks the member cannot see that are each nearer to the question than every chunk the member can see, and at least three chunks the member can see  
When the member asks the question  
Then the candidates considered are the permitted chunks nearest the question, up to the candidate cap  
And none of the restricted chunks appears in the input the LLM stand-in recorded (OP3).

#### Scenario F75-S02: A permitted chunk does not drag its meeting along
Given a chunk an ordinary member may read whose source meeting is executive-only, with that meeting's full transcript and full summary stored  
When the member asks about that chunk's task  
Then the fresh-evidence part of the recorded model input contains that chunk, its task reference and its evidence date  
And contains no other text from that meeting's transcript or summary.

### Feature F76: Restricted records cannot be enumerated or detected, and access changes apply at once
Source: E-I — Permission rules in the implementation. *Closes G6-C03.*

#### Scenario F76-S01: Lists, searches and counts
Given an organization with executive-only and everyone-visible meetings and tasks, and an ordinary member  
When the member lists meetings, lists tasks, searches, or reads any count  
Then no executive-only item appears in any result  
And no count, message or ordering reveals that one exists.

#### Scenario F76-S02: Restricted looks like missing
Given a record the requester cannot see and an identifier that does not exist  
When the requester reads each  
Then the two responses are indistinguishable (§2 "Denied").

#### Scenario F76-S03: A demotion applies to the very next request
Given an executive who reads an executive-only meeting successfully  
When the leader demotes them and they immediately read it and list the organization's meetings  
Then the read is denied and the list omits executive-only meetings, with no delay.

#### Scenario F76-S04: A visibility restriction applies to the very next request
Given an ordinary member who reads an everyone-visible task successfully  
When an executive makes the task executive-only and the member immediately reads and lists tasks  
Then the read is denied and the list omits the task, with no delay.

### Feature F77: Task visibility is independent in both directions
Source: E-I — Permission rules; Ordering checks. *Closes G6-C04.*

#### Scenario F77-S01: An executive-only task from an everyone-visible meeting — the meeting stays readable
Given an everyone-visible meeting whose extracted chunk was matched to an existing executive-only task  
When an ordinary member reads that meeting's full summary  
Then the read is allowed.

#### Scenario F77-S02: An executive-only task from an everyone-visible meeting — the task stays restricted
Given the same meeting and task  
When the ordinary member reads the task, its versions, or its chunks, or asks a question whose permitted evidence would include that chunk  
Then each is denied or omitted, and the chunk never reaches the model input (OP3).

### Feature F78: Retry budgets — paths, independence and crash accounting
Source: E-I — Process 1; Process 2; How recovery starts. *Closes G6-C06; applies decision D-1.*

#### Scenario F78-S01: Success on a later attempt creates exactly one summarization job
Given a download/storage job whose first attempt fails and whose second succeeds  
When processing completes  
Then the job record shows two attempts and a succeeded status  
And exactly one summarization job exists for the stored transcript, and no further retry is scheduled.

#### Scenario F78-S02: Success on the third attempt
Given a download/storage job whose first two attempts fail and whose third succeeds  
When processing completes  
Then the job record shows three attempts and succeeded  
And exactly one summarization job exists.

#### Scenario F78-S03: The two budgets are independent
Given a download/storage job that succeeds only on its third attempt, and a summarization job for the stored transcript whose first two attempts fail  
When the summarization job's third attempt runs  
Then the summarization job is allowed that third attempt, regardless of how many the download job used.

#### Scenario F78-S04: A delivery for an exhausted job
Given a job whose saved attempt count has reached the limit and which never succeeded  
When that job is delivered again  
Then no further attempt is made  
And the job record shows a final failure with a final error.

#### Scenario F78-S05: A lost worker consumes an attempt
Given a job with attempts remaining and a worker that is killed without warning during an attempt (not a graceful stop)  
When the job is delivered again  
Then the lost attempt is counted: the attempt count read afterwards includes it  
And a job whose worker is lost during its last attempt ends failed without a further attempt.

### Feature F79: The five-second delay — lower bound and independence
Source: E-I — Processes 1 and 2; Proposed structure. *Closes G6-C07.*

#### Scenario F79-S01: Not earlier than five seconds
Given an attempt that fails at a controllable time T and an idle transcript worker (OP4)  
When the clock reaches T plus four seconds  
Then no retry attempt has started  
And when it reaches T plus five seconds the retry's eligibility time reads T plus five seconds and the retry starts.

#### Scenario F79-S02: A busy worker may start later, never earlier
Given an attempt that fails at time T while every transcript execution slot is occupied by other transcript jobs  
When the retry's scheduled eligibility is read  
Then it is T plus five seconds  
And the retry starts at or after that time, never before.

#### Scenario F79-S03: The delay is measured from each failure
Given a job whose first attempt fails at T and whose second fails thirty seconds later  
When the second retry is scheduled  
Then its eligibility is five seconds after the second failure, not after the job's creation or first failure.

#### Scenario F79-S04: The timeout is a separate setting
Given an external call that stalls past the configured request timeout  
When the timeout expires  
Then the attempt fails at the timeout  
And changing the timeout setting does not change the five-second delay before the retry.

### Feature F80: Simultaneous deliveries have one effect
Source: E-I — Receiving the Zoom notice; Process 2; Extension 1. *Closes G6-C08; uses decision D-3.*

#### Scenario F80-S01: Two identical notices at once
Given two identical authentic notices for one registered meeting instance arriving at the same moment  
When both are handled  
Then exactly one receipt and one download job exist  
And both notices are acknowledged.

#### Scenario F80-S02: Two deliveries of one summarization job at once
Given two simultaneous deliveries of the same summarization job  
When both are handled  
Then the job's work is performed by one at a time  
And only one set of summary, chunks and task results exists.

#### Scenario F80-S03: Two deliveries of one interactive job at once
Given two simultaneous deliveries of the same interactive job  
When both are handled  
Then exactly one completed result is saved for that job.

#### Scenario F80-S04: A second instance of a recurring meeting
Given a registered recurring meeting and a notice for a transcript instance with a UUID not seen before  
When it is handled  
Then it is processed as a separate transcript, download job and summary under the same registration  
And the earlier instance's records are unchanged.

### Feature F81: Evidence-timestamp edge cases
Source: E-I — What the database keeps; Extension 2. *Closes G6-C09; applies decision D-2.*

#### Scenario F81-S01: The same instant in a different offset is equal
Given a task whose current version has evidence time E, and an incoming valid change whose evidence time denotes the same instant as E written with a different time offset  
When the change is processed  
Then the two are treated as equal  
And the incoming (later-processed) change becomes current and the earlier version stays in history.

#### Scenario F81-S02: Newer by the smallest recordable unit
Given a task whose current version has evidence time E and a valid change newer than E by the smallest unit the system records  
When it is processed  
Then the change becomes current.

#### Scenario F81-S03: The first change for a task
Given a task with no versions and a valid change  
When it is processed  
Then the change becomes the task's current version.

#### Scenario F81-S04: Two changes from one transcript
Given two valid changes to one task that come from the same transcript and so carry the same evidence time  
When they are processed, first one and then the other  
Then the later-processed change is current  
And the earlier remains in history.

#### Scenario F81-S05: A missing or unusable evidence timestamp (outcome open, O-4)
Given a valid-looking change whose transcript supplies no usable evidence timestamp  
When it is processed  
Then whatever the outcome, no evidence timestamp inferred by the LLM or taken from the processing time is stored as that change's evidence time  
And the condition appears in the processing report.

### Feature F82: Retrieval counts, ties and ranking
Source: E-I — Extension 1. *Closes G6-C10 and strengthens F54/F55.*

#### Scenario F82-S01: Candidate boundary
Given a requester with exactly 19, then 20, then 21 permitted chunks (run as an outline)  
When the requester asks a question  
Then the candidates considered are the nearest min(count, 20) permitted chunks.

#### Scenario F82-S02: Context boundary
Given permitted candidates that, after removing repeats, number 4, then 5, then 6 unique chunks (outline)  
When the answer input is assembled  
Then it includes the nearest min(count, 5) unique chunks, unless the text-length budget forces fewer  
And never fewer merely because more were available.

#### Scenario F82-S03: Nothing permitted
Given a requester with zero permitted chunks  
When the requester asks a question  
Then the answer states that the available evidence is insufficient  
And cites no chunk and invents no evidence.

#### Scenario F82-S04: Distinct chunks about one task stay distinct
Given two different chunks of one task from different meetings, both permitted and both among the nearest  
When the answer input is assembled  
Then both are present.

#### Scenario F82-S05: Ties are deterministic (rule open, O-6)
Given two permitted chunks equally distant from the question at the candidate cut-off  
When the same question is asked twice on unchanged data  
Then the same chunk is selected both times.

#### Scenario F82-S06: Ranking is by vector distance only
Given a permitted chunk whose wording matches the question's keywords exactly but whose vector is farther than five other permitted chunks  
When the requester asks  
Then that chunk is not placed ahead of the five nearer chunks.

### Feature F83: History limits — boundaries and ordering
Source: E-I — Handling long conversation history. *Closes G6-C11.* **Status: Settled but Stretch-tier in the Story Map (SM-14).**

#### Scenario F83-S01: Exactly at and one over the recent limit
Given a conversation whose newest complete exchanges total exactly the configured recent limit, then one token more (outline)  
When history is selected for a new request  
Then at the limit all of those exchanges are kept verbatim, as the longest run of newest complete exchanges that fits  
And one token over, the oldest of them is moved into the summary rather than cut.

#### Scenario F83-S02: A single exchange larger than the limit
Given a newest complete exchange that alone exceeds the configured recent limit  
When history is selected  
Then that exchange is represented in the summary, never cut partway  
And no partial exchange appears in the verbatim history.

#### Scenario F83-S03: Summary at and over its limit
Given an older-history summary that would total exactly the configured summary limit, then one token more (outline)  
When the summary is stored  
Then it is within the limit in both cases.

#### Scenario F83-S04: First question of a conversation
Given a new conversation with no exchanges  
When the first question is asked  
Then the request proceeds with no recent history and no summary.

#### Scenario F83-S05: Equal or out-of-order timestamps
Given exchanges whose timestamps are equal or out of order  
When history is selected  
Then the order used is conversation order.

#### Scenario F83-S06: A long pause
Given exchanges separated by days  
When history is selected  
Then the newest complete exchanges are included exactly as if there had been no pause.

#### Scenario F83-S07: No room for history
Given a remaining input budget smaller than any exchange  
When the answer input is assembled  
Then history is empty or summary-only and the request still proceeds  
And the input stays within the model limit (overflow by mandatory parts alone is open, O-7).

#### Scenario F83-S08: A permission change does not rewrite saved summaries
Given a stored older-history summary and a later change to the owner's membership, role, or a record's visibility  
When history is selected for the next request  
Then the stored summary is neither deleted nor rebuilt because of that change (F60).

### Feature F84: Leadership and executive-list boundaries
Source: E-I — Permission rules in the implementation. *Closes G6-C12.*

#### Scenario F84-S01: A one-member organization
Given an organization whose only member is its founder  
When the founder tries to leave, or to remove their own executive status  
Then each is rejected  
And the founder is still the leader and an executive.

#### Scenario F84-S02: Transfer to oneself
Given a leader  
When they name themselves as successor  
Then the request is rejected and leadership is unchanged.

#### Scenario F84-S03: Executive-list targets that are not members
Given the leader and a target who is not a member of the organization, or who belongs only to another organization  
When the leader adds the target to the executive list  
Then it is rejected and the list is unchanged.

#### Scenario F84-S04: Adding or removing the already-so
Given a target who is already an executive, then a target who is not an executive (outline)  
When the leader adds the first and removes the second  
Then in each case the executive list reads exactly as before.

#### Scenario F84-S05: The last other executive
Given an organization whose only executive besides the leader is removed from the list  
When the list is read  
Then the leader is still an executive.

#### Scenario F84-S06: Self-demotion by the leader
Given the leader  
When they remove their own executive status without transferring leadership  
Then it is rejected and they remain leader and executive.

#### Scenario F84-S07: Transfer by someone who is not the leader (outline, merges F13-S03–S05)
Given a requester who is, in turn, an ordinary member, an executive who is not the leader, and the leader of a different organization only  
When the requester asks to transfer leadership to an existing member  
Then each request is rejected  
And the current leader and every executive status are unchanged.

### Feature F85: Demotion and removal affect only the organization concerned
Source: E-I — Permission rules. *Closes G6-C13.*

#### Scenario F85-S01: A demotion in one of two organizations
Given a member who is an executive of organizations A and B and holds executive-only and everyone-visible assignments in both  
When the leader of A withdraws their executive status in A  
Then A's executive-only assignments are removed and A's everyone-visible assignments remain  
And B's roles and assignments are unchanged.

#### Scenario F85-S02: A removal from one of two organizations
Given a member of organizations A and B with a saved conversation and assignments in both  
When an executive of A removes the member from A  
Then the member's access and assignments in A are gone  
And their membership and assignments in B are unchanged and the saved conversation is still readable.

#### Scenario F85-S03: Executive in one organization only
Given a person who is an ordinary member of A and an executive of B  
When they try to change visibility or assign someone in A  
Then each is rejected.

### Feature F86: Who sees errors, source-error entries and reports
Source: E-I — Process 1; Process 2; user decision D-5 dated October 13, 2026. *Closes G6-C14 and former open questions O-2/O-8.*

#### Scenario F86-S01: A restricted meeting's failure stays inside the meeting's audience
Given a final failure on an executive-only meeting and an ordinary member who is not its registrant  
When the member reads meetings, job records, source-error entries and processing reports  
Then none of that meeting's title, people, departments, error text or counts is exposed to them.

#### Scenario F86-S02: The registrant sees the final error
Given a final failure on a meeting and its registrant who still has current access to the meeting  
When the registrant reads the meeting's job record  
Then the final error is returned.

#### Scenario F86-S03: A registrant who has since left
Given a final failure on a meeting whose registrant has left the organization  
When that person and a non-member each try to read the meeting's records  
Then neither can read the meeting's content or metadata through the organization's operations.

#### Scenario F86-S04: A permitted non-registrant reads a report without error details
Given a meeting with a processing report, including recorded errors, and a person who can currently see the meeting but did not register it  
When that person reads the processing report  
Then permitted processing status and outcome counts are returned  
And final error text, source-error details and diagnostic details of failed assignments are absent.

#### Scenario F86-S05: Error reads are registrant-only
Given a processing error or source-error entry for a meeting  
When any person other than the registrant requests its error details  
Then those details are not returned, even if the person is an executive or can read the meeting  
And a registrant without current access is denied under F86-S01/S03.

### Feature F87: Identity — only a signed-in member can act, and only as themselves
Source: E-I — Structure; Accounts, Zoom connection, and registered meetings. *Closes G6-C15.*

#### Scenario F87-S01: No valid sign-in
Given a request that carries no valid sign-in  
When it calls any member operation  
Then it is refused  
And no record is read and no job is created.

#### Scenario F87-S02: Acting as someone else
Given two signed-in members  
When one asks to read the other's conversation or to act under the other's authority  
Then the request is refused.

### Feature F88: A removed member and old conversations
Source: E-I — Handling long conversation history. *Closes G6-C16.* **Stretch-tier (SM-14).**

#### Scenario F88-S01: A new question into an old organization
Given a member removed from organization A who owns a saved conversation in A  
When they read the conversation, and then submit a new question into it  
Then the saved text is still readable  
And the new question's retrieval is denied for A's records and no evidence from A is used.

#### Scenario F88-S02: One organization's conversation used for another
Given a conversation belonging to organization A  
When a request aimed at organization B selects it  
Then history from A is not combined with B's request.

### Feature F89: Invalid, empty and degenerate AI output and inputs
Source: E-I — Process 2. *Closes G6-C17; Part A of the AI rule in §4.*

#### Scenario F89-S01: A chunk with two task references
Given the LLM stand-in proposes a chunk that names two tasks  
When the backend validates the output  
Then that chunk is not saved as a chunk  
And other valid chunks from the same meeting are saved and the processing report lists the problem.

#### Scenario F89-S02: A chunk with no task reference
Given the LLM stand-in proposes a chunk that names no task  
When the backend validates the output  
Then it is not saved as a chunk and the problem is reported.

#### Scenario F89-S03: A transcript with no tasks
Given a stored transcript from which the LLM stand-in extracts no tasks  
When summarization completes  
Then a meeting summary is saved, no chunks exist, and the report states zero new tasks.

#### Scenario F89-S04: An organization with no existing tasks
Given an organization with no tasks and a transcript from which tasks are extracted  
When identity resolution runs  
Then every extracted task is treated as new.

#### Scenario F89-S05: An empty transcript
Given a downloaded transcript with no spoken content  
When the backend handles it  
Then no summary text, chunks or tasks are invented from it  
And an error condition is recorded.

#### Scenario F89-S06: Malformed model output
Given the LLM stand-in returns output that is not valid  
When the backend handles it  
Then the attempt fails and is retried under the attempt budget (F33).

### Feature F90: Worker roles, source status and persistence — positive checks
Source: E-I — Proposed structure; What the database keeps. *Closes G6-C20.*

#### Scenario F90-S01: Ingestion embeddings run on the transcript worker
Given one stored resolved chunk awaiting its embedding  
When only the agent worker is running, and then only the transcript worker  
Then the embedding is produced only while the transcript worker runs.

#### Scenario F90-S02: The request service stays up
Given both workers stopped (OP2)  
When a member makes a read request  
Then the request service answers it.

#### Scenario F90-S03: A notice is not a stored transcript
Given a notice received for a registered meeting and no transcript yet stored  
When the meeting's source status is read  
Then it shows that processing is pending, not that a transcript is stored.

#### Scenario F90-S04: Separate statuses
Given a download/storage job and a summarization job for one meeting instance  
When their job records are read  
Then each has its own status, attempt count and errors.

#### Scenario F90-S05: A transcript outlives a failed summary
Given a stored transcript whose summarization finally fails  
When the transcript is read  
Then it is unchanged and readable.

### Feature F91: The source-error entry is a record, not generated text
Source: E-I — Process 2. *Closes G6-C21.*

#### Scenario F91-S01: A refusal with an API code
Given the Zoom stand-in refuses the transcript with a chosen API error code until the attempts are exhausted  
When the source-error entry is read  
Then it carries that code and the meeting's metadata  
And the LLM stand-in received no request for it.

#### Scenario F91-S02: A failure with no API code
Given a failure that carries no API error code, such as a timeout  
When the source-error entry or job record is read  
Then no code is shown and none is invented.

### Feature F92: Meeting registration is unique per Zoom meeting
Source: E-I — Accounts, Zoom connection, and registered meetings; decision D-3. *Closes the duplicate-registration half of G6-C19.*

#### Scenario F92-S01: The same meeting registered twice
Given a Zoom meeting already registered by any organization  
When anyone registers it again, in the same or another organization  
Then the second registration is rejected  
And the first registration's owning organization and visibility are unchanged.

---

## 7. Coverage matrix

For every access, visibility and authority scenario above and in E-J, the grader exercises (at minimum) the cross product below. A scenario passes only if **every** combination it covers behaves as stated.

| Dimension | Values |
| --- | --- |
| Requester | non-member · ordinary member · executive · leader · executive-elsewhere-only · leader-elsewhere-only |
| Record | meeting · full transcript · summary · source-error entry · processing report · task · task versions · chunk (resolved) · chunk (unresolved) · conversation · saved answer |
| Visibility of the record's governing object | executive-only · everyone |
| Operation | read by identifier · list · search or retrieve · change visibility · assign or unassign · register a meeting |

Records are governed as E-I states: meeting-derived records by the meeting, task-derived records by the task, and conversations and saved answers by ownership.

## 8. Traceability

The E-I statements Goldfish 6 found uncovered or weak, with the scenario that now fails if an implementation violates them:

| E-I statement | Scenario(s) |
| --- | --- |
| Members sign in; identity first | F87-S01, F87-S02 |
| Request service separate and stays up | F90-S02 |
| Ingestion embeddings on the transcript worker | F90-S01 |
| Download/storage has its own status, attempts and errors; receipt is not "stored" | F90-S03, F90-S04 |
| Independent attempt budgets; success on a later attempt; counts survive redelivery | F78-S01–S05 |
| Retry not before five seconds; timeout separate from the delay | F79-S01–S04 |
| Simultaneous duplicate notices and deliveries | F80-S01–S03 |
| Fresh evidence only from permitted chunks; filter before ranking | F75-S01, F75-S02 |
| Embedding-configuration compatibility | §5.3 (F03-S02) |
| Executive-only task in an everyone-visible meeting | F77-S01, F77-S02 |
| Lists, search and existence of restricted records; immediacy | F76-S01–S04 |
| Demotion and removal affect one organization | F85-S01–S03 |
| Evidence-timestamp edges | F81-S01–S05 |
| One task reference per chunk; zero-task and empty cases | F89-S01–S06 |
| Source-error entry is a record | F91-S01, F91-S02 |
| Single-member organization; transfer to self; executive-list edges | F84-S01–S07 |
| Atomic two-part changes; concurrent transfers | F74-S01–S05 |
| A removed member and old conversations | F88-S01, F88-S02 |
| 20/5 retrieval boundaries; ranking by distance only | F82-S01–S06 |
| 8,000/1,000 history boundaries; recency by order | F83-S01–S08 |
| Leadership and membership operations must exist | §5.1 (F72-S02) |
| No transcript content in routine logs | §5.1 (F71-S01) |
| Recurring meetings; duplicate registration | F80-S04, F92-S01 |
| Audience of errors and reports | F86-S01–S05; settled by D-5 (O-2/O-8 resolved) |

**Not covered, by decision:** O-1 (default visibility of new tasks — a *gate*), O-3 (embedding retry bound), O-5 (future-dated timestamps), O-7 (overflow by mandatory input alone).

## 9. Story Map attachment

So that no card loses sight of the new scenarios, each is attached to the card that implements the behavior:

| New feature | Story Map card(s) |
| --- | --- |
| F74-S01, S02, S03 | SM-09 |
| F74-S04, S05 | SM-16 (Stretch) |
| F75 | SM-12, SM-13 |
| F76 | SM-06 |
| F77 | SM-06 (S02), SM-08 (S01) |
| F78, F79 | SM-04 (download/storage budget), SM-07 (summarization budget, recovery) |
| F80 | SM-03 (S01, S04), SM-07 (S02), SM-13 (S03) |
| F81 | SM-10 |
| F82 | SM-12 |
| F83, F88 | SM-14 (Stretch) |
| F84 | SM-09 (S03–S05), SM-16 (S01, S02, S06, S07) |
| F85 | SM-09 (S01, S03), SM-16 (S02) |
| F86 | SM-04, SM-07 |
| F87 | SM-01, SM-06 |
| F89 | SM-05 |
| F90 | SM-04, SM-05, SM-13 |
| F91 | SM-04 |
| F92 | SM-02 |
