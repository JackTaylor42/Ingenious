# Goldfish 6 — Round 1 critique of Exhibit E-J (Senior QA Lead)

*Raw report from a fresh, isolated sub-agent session acting as a Senior QA Lead. It was given only Exhibit E-I (the technical proposal) and Exhibit E-J (the acceptance criteria) and no other source. Overall verdict: **Critical** — "curable by targeted amendment, not a rewrite". E-J is **not ready** to be the acceptance contract for the Story Map until the changes listed in §5 are made. Status: **not yet applied to E-J** — awaiting a team decision (see `Review Audit.md`).*

---

## 1. Summary

| Measure | Result |
|---|---|
| Features in E-J | 73 (F01–F73). F66–F70 are labeled Proposed. 22 of 73 carry a "Source:" line. |
| Scenarios in E-J | 147 (counted by heading). 28 features have exactly one scenario, including high-risk F20, F29, F54, F57 and F58. F73 has 9, F13 has 6, F49 has 5, F72 has 5. |
| E-I atomic requirement or constraint statements traced | about 160 (±5, because several E-I sentences carry more than one obligation) |
| Covered by a scenario that would fail on violation (assuming observation points are defined) | about 98 |
| Weak coverage (a scenario exists but is untestable, vague, one-sided, or satisfiable by doing nothing) | about 32 |
| No coverage | about 30 |
| Scenarios that bundle 2 or more outcomes | about 35 |
| Scenarios untestable as written (vague word, internals only, meta statement, or LLM-quality with no oracle) | about 30 |
| Rule (b), no code | Satisfied. |
| Rule (c), no hard-coded data | Satisfied in letter. The real risk is the opposite: "at most N" wording, and no boundary cases. |
| Rule (d), proposed items | F66–F70 are correctly labeled. Some E-I "Proposed" sections are treated as settled with no label (G6-D09). The suite never says whether Proposed features are gating (G6-D08). |

Numbered items: 21 coverage gaps (C01–C21) plus 24 defects (D01–D24), 45 in all. Within each list they run most severe first.

### Traceability residue

E-I requirements with no coverage or weak coverage, and the item that fixes each.

| E-I statement (section) | Status | Item |
|---|---|---|
| Members sign in; identity established first (Structure; Accounts) | none | C15 |
| Request service separate from both workers and stays up when either is down | none | C20 |
| Ingestion embeddings run on the transcript worker (positive) | none | C20 |
| No priority between the two transcript stages | none | C20 |
| Notice receipt is not "transcript stored"; download/storage has its own status, attempts and errors | none (only summarization has a scenario) | C20 |
| Download and summarization attempt budgets are independent | none | C06 |
| Retry succeeds on attempt 2 or 3, producing exactly one summarization job | none | C06 |
| A retry starts no earlier than 5 s after a failure and may start later if the worker is busy | weak | C07 |
| Timeout setting is separate from the 5-second delay | none | C07 |
| Simultaneous duplicate Zoom notices; interactive duplicate in flight | none | C08 |
| Fresh evidence consists only of the selected permitted chunks | none | C02 |
| Permitted-set filtering happens before ranking (adversarial case) | weak | C02 |
| Embedding-configuration compatibility | none | D15 |
| Exec-only task in an everyone-visible meeting | none | C04 |
| Lists, search and enumeration of restricted records | none | C03 |
| Demotion in one organization leaves other organizations untouched | none | C13 |
| Missing or unusable evidence timestamp; equal instants in different offsets | none | C09 |
| A chunk carrying two task references is rejected | none | C17 |
| Source-error entry is not LLM-generated | none | C21 |
| Zero-task transcript; organization with no tasks; "0 new tasks" report | none | C17 |
| Single-member organization leader; transfer to self | none | C12 |
| A removed member using an old conversation | none | C16 |
| Exactly-at-limit and one-over-limit cases (20/5, 8,000/1,000, 3 attempts) | none | C06, C10, C11 |
| Embedding-step retry bound | not specified in E-I or E-J | C18 |
| Recurring meetings; duplicate registration | not specified | C19 |
| Who may see final errors, source-error entries and the processing report | not specified | C14 |
| Atomic failure of a two-part change | weak (success-only) | C01 |
| Operations for leadership, executive list and removal must exist | undermined by F72-S02 | D01 |
| "No transcript content in routine logs" | weakened in F71-S01 | D02 |
| "Recent = newest in conversation order" after a long pause | weak (F61-S01 has no gap) | C11 |
| Exact search; no BM25 or metadata ranking | weak | D15, D18 |
| Prompt-injection resistance | weak | D23 |
| Answer-reference behavior | weak | D24 |

## 2. Coverage gaps

### G6-C01 [Critical] Atomicity and permission invariants under failure and concurrent interleaving
- **E-I:** "changing a task to executive-only and removing ordinary assignees must either both succeed or both remain unapplied"; "Concurrent transfers must not create multiple leaders or leave the organization without a leader"; different changes to one task are applied in a single recorded order.
- **How a wrong build passes:** F20-S01 and F18-S01 only describe a successful change, so "take effect together" cannot fail. A two-step non-transactional update passes. A race between "make exec-only" and "assign an ordinary member" can leave an ordinary assignee on an executive-only task. F13-S02 bundles "overlap or fails" and does not say which transfer wins.
- **Add three scenarios.**
  - (1) Given an everyone-visible task with ordinary assignees and a failure forced after the visibility is saved but before assignees are removed, when an executive makes it executive-only, then the operation reports failure and the task is wholly unchanged. It is never executive-only with an ordinary assignee.
  - (2) Given one executive switches a task to executive-only while another executive assigns an ordinary member to it at the same moment, when both finish in either order, then the final state never has an ordinary assignee on an executive-only task.
  - (3) Given the leader submits transfers to two different members at the same moment, when both finish, then exactly one succeeds and the other is rejected as no longer from the leader. There is exactly one leader, that member is an executive, and the former leader is still an executive.

### G6-C02 [Critical] What the LLM may receive as fresh evidence, and filtering before ranking
- **E-I (Extension 1):** the agent "selects permitted task chunks, then compares the question's embedding with those chunks". Fresh evidence "consists only of the selected permitted chunks and their identifying information". The test list includes an "unrelated restricted chunk that must never reach the answer context".
- **How a wrong build passes:** F53-S01 only says inaccessible chunks do not enter. Three wrong builds pass: one that takes the global top 20 and then deletes restricted ones, returning fewer than the permitted nearest; one that also supplies the full transcript or full summary of the source meeting; one that supplies the current snapshot or chunks of tasks the member cannot see.
- **Add:** (a) Given more than 20 restricted chunks closer to the question than any permitted chunk, and some permitted chunks, when an ordinary member asks, then the candidates are the permitted chunks nearest the question, up to the caps. (b) Given a permitted chunk from an executive-only meeting plus an unrelated restricted chunk and the full transcript of that meeting, when an ordinary member asks about the permitted chunk, then the fresh-evidence portion of the model input contains that chunk, its task reference and evidence date, and no other text from that meeting.
- **Observation point:** a recording stand-in for the LLM connection that stores what it received.

### G6-C03 [Critical] Enumeration and existence leakage; immediacy of access changes
- **E-I:** executives "see both visibility settings"; ordinary members "see everyone-visible records"; the backend "checks current membership and role when reading".
- **How a wrong build passes:** F16 tests only single-record reads. Executive-only meetings or tasks could appear in lists, task lists, search results, counts, or "found vs. denied" error text for ordinary members. A role or visibility change could take effect only after a delay or cache expiry.
- **Add:** (a) Given executive-only and everyone-visible meetings and tasks exist, when an ordinary member lists or searches them, then no executive-only item appears in items, counts or error messages. (b) Given a member is demoted, or a record's visibility is restricted, when the same member's very next read or list happens, then it reflects the change.
- **Open:** E-I does not say whether the response is "denied" or "not found". Ask the E-I owner.

### G6-C04 [Substantial] Reverse of independent visibility: executive-only task, everyone-visible meeting
- **E-I:** two separate decisions; ordering check: "matching a task from an everyone-visible meeting to an existing executive-only task retains the task's executive-only access".
- **How a wrong build passes:** F17-S01 covers only everyone-visible task in an executive-only meeting. F42-S01 says the task's visibility is "used" but never shows an ordinary member being denied. An implementation that derives task access from the meeting passes.
- **Add:** Given an everyone-visible meeting whose extracted chunk matched an existing executive-only task, when an ordinary member reads the meeting's full summary, then it is allowed. When the same member reads the task, its history or the chunk, or retrieves it, then each is denied.

### G6-C05 [Substantial] New-task default visibility is open, and nothing safe holds under every candidate default
- **E-I:** "E-H leaves initial visibility defaults open"; the source-meeting default is proposed.
- **How a wrong build passes:** F42-S02 only requires that "explicit initial visibility" exists. A build that makes every new task everyone-visible passes every non-proposed scenario. It then exposes executive-only meetings' task chunks to ordinary members.
- **Fix:** Make a decision on the default a recorded blocking gate before sign-off. Until then, keep F67 labeled Proposed, and add to the open-decisions text that "no acceptance sign-off while the default is undecided".

### G6-C06 [Substantial] Retry-budget paths, boundaries and independence
- **E-I:** three attempts total per process; "Its retries are separate from summarization recovery"; counts survive redelivery.
- **How a wrong build passes:** E-J has only the generic "fewer than three used" and "third fails" cases. Missing: success on attempt 2 or 3 (exactly one summarization job created, no further retries); the two budgets being independent (download succeeds on its 3rd attempt, then summarization still gets all 3); a delivery that arrives when the saved count is already 3 but no final failure was recorded; whether an attempt lost to a crash counts toward the three (E-I is silent; a build where crashes never count would loop on a poison message — PLAUSIBLE, ask the E-I owner).
- **Add:** one scenario per path above. Observation points: the job record (attempt count, status) and the number of summarization jobs.

### G6-C07 [Substantial] Five-second delay: lower bound and "may start later"
- **E-I:** each retry "becomes eligible five seconds after the preceding failed attempt and runs when the transcript worker has capacity"; the timeout is a separate setting.
- **How a wrong build passes:** F31-S01 and F33-S01 say "becomes eligible five seconds after" without a bound or tolerance. A retry after 1 s is only caught if the tester has an observation point. Nothing checks that the delay is measured from each failure rather than from job creation, or that the timeout and the delay are independent.
- **Add:** Given a failed attempt at a controllable clock time T and an idle worker, then the retry does not start before T+5 s and is eligible at T+5 s. Given a busy worker, then it may start later but its eligibility time stays T+5 s.
- **Observation points:** a controllable clock; the retry's scheduled time and attempt start times from the job record or queue.

### G6-C08 [Substantial] Simultaneity and idempotency at the edges
- **E-I:** a duplicate notice "cannot restart a completed … job"; "prevents simultaneous execution of the same job"; "Repeated delivery of the same interactive job must not save a second completed result".
- **How a wrong build passes:** two identical Zoom notices arriving at the same moment could both create a download job (F36-S03 starts from an existing job); F73-S08 only covers redelivery after completion, not two deliveries in flight; a notice for a new instance UUID of an already-registered meeting is untested (see C19).
- **Add:** two simultaneous identical notices produce one receipt and one download job; two simultaneous deliveries of one interactive job save one completed result; two simultaneous deliveries of one summarization job run one at a time.

### G6-C09 [Substantial] Evidence-timestamp edge cases
- **E-I:** current when newer or equal; strictly older goes to history; no fabricated date; the fallback for a missing or unusable timestamp is unselected.
- **How a wrong build passes:** nothing tests the cases below. With no scenario for an unusable timestamp, an implementation may substitute the processing time and still pass.
- **Add:** (a) two timestamps naming the same instant in different offsets are "equal"; (b) a change newer by the smallest recordable unit becomes current; (c) the first change for a task (no current version) becomes current; (d) a change with a missing or unusable evidence timestamp: whatever the outcome, no invented timestamp (LLM-inferred or processing time) appears as its evidence time — the outcome itself stays labeled open; (e) a future-dated timestamp — behavior is unspecified, so state it as open.
- **PLAUSIBLE, ask the E-I owner:** is the evidence timestamp per utterance or per meeting? If per meeting, every pair of changes in one transcript hits the "equal timestamp, later-processed wins" rule, so spoken order could be overridden by processing order.

### G6-C10 [Substantial] Retrieval-count boundaries and lower bounds
- **E-I:** 20 candidates before de-duplication; 5 unique chunks in context; "a maximum, not a requirement".
- **How a wrong build passes:** F55-S01 is "at most" only, so an implementation that always returns 1 chunk (or none) passes.
- **Add:** eligible counts of 19, 20 and 21; unique counts of 4, 5 and 6, with the 5 closest unique chosen; zero eligible: insufficient-evidence answer, no fabricated evidence; fewer than 5 unique among the 20 even though more eligible chunks exist beyond them; distance ties at the cut-off, with a documented tie-break (unspecified in E-I); the supplied count is the smaller of 5 and the number of unique candidates, unless the length budget forces fewer.

### G6-C11 [Substantial] History-token boundaries
- **E-I:** recent exchanges up to 8,000 tokens; summary up to 1,000; newest first by conversation order; complete exchanges only; too-large exchange is summarized.
- **How a wrong build passes:** no scenario tests an exchange sequence totaling exactly 8,000 and 8,001 tokens, or a summary of exactly 1,000 and 1,001. F61-S01 says history "does not depend on elapsed time" but its Given has no long gap, so nothing exercises it.
- **Add:** exactly-at and one-over cases for 8,000 and 1,000; the newest exchange alone exceeds 8,000 (it goes to the summary, and older exchanges are not skipped around it so the verbatim window stays contiguous — PLAUSIBLE, E-I does not say); the first question of a conversation (empty history); equal or out-of-order message timestamps (selection follows conversation order); a long pause between exchanges, with the latest exchanges still included; a budget so tight that no history fits; question plus evidence plus instructions already exceeding the model limit (unspecified in E-I; mark open).

### G6-C12 [Substantial] Leadership and executive-list boundaries
- **E-I:** "The current leader cannot leave … before transferring"; "another existing member"; the leader holds executive status.
- **How a wrong build passes:** single-member organization (the founder is the only member and cannot transfer, so leaving and self-demotion must both be rejected); transfer to self (not "another member"); adding a non-member, or someone from another organization, to the executive list; adding someone already executive, or removing someone who is not; removing the last non-leader executive leaves the leader as executive; two overlapping transfers (see C01).
- **Add:** one scenario each; use a scenario outline over requester/target types rather than six near-identical scenarios like F13-S03–S05.

### G6-C13 [Substantial] Multi-organization side effects of demotion and removal
- **E-I:** demotion removes "assignments on executive-only tasks in that organization"; removal preserves "memberships and assignments in other organizations".
- **How a wrong build passes:** F21-S01 never mentions a member who holds assignments in several organizations; a demotion that wipes executive-only assignments in another organization passes. F15-S01 is generic. A person who is ordinary in A and executive in B must be unable to change visibility in A (see D17).
- **Add:** a member who is executive in A and B and holds executive-only assignments in both is demoted in A. Then only A's executive-only assignments are removed and B's are unchanged.

### G6-C14 [Substantial] Audience of final errors, source-error entries and processing reports
- **E-I:** the final error is "exposed to the person who created or added the meeting". The source-error entry carries "meeting metadata". The processing report "reports the meeting details". Audiences are not stated.
- **How a wrong build passes:** F31-S02, F33-S02, F37-S01 and F45-S01 only say "available" or "made available". The title, people and error text of an executive-only meeting could reach ordinary members or other users. If the registrant has since left the organization or been demoted, nobody is specified to receive the error.
- **Add:** Given a final failure on an executive-only meeting, when an ordinary non-registrant reads meetings, errors and reports, then none of the meeting's metadata is exposed. State the audience for the registrant case, or record it as an open E-I decision.

### G6-C15 [Substantial] Identity and sign-in
- **E-I:** the mobile client "signs members in"; "The backend first establishes the member's app identity".
- **How a wrong build passes:** every permission scenario presupposes an authenticated caller. No scenario shows that an unauthenticated request is rejected, or that a member cannot act as another member.
- **Add:** Given a request carries no valid sign-in, then it is rejected without any record read or job created. A member cannot read another member's conversation or act under another member's authority.

### G6-C16 [Substantial] Removed or departed member and old conversations; cross-organization conversation use
- **E-I:** saved history stays readable after removal; "history from different organizations is not combined"; new retrieval follows current permissions.
- **How a wrong build passes:** F59 and F60 do not cover a removed member submitting a new question into their old organization's conversation, or using an organization-A conversation for a request aimed at organization B.
- **Add:** both cases. Result: the new retrieval is denied, history from another organization is not used, and the old saved text remains readable.

### G6-C17 [Substantial] Invalid or empty LLM output, and empty-input cases
- **E-I:** the backend checks "required information, one task reference per chunk, organization consistency, and any proposed member identities".
- **How a wrong build passes:** F40-S02 lists missing information, organization inconsistency and invalid references but not "two tasks in one chunk" or "no task reference". It also does not say whether an invalid output fails the attempt (and retries) or only drops the item.
- **Add:** a chunk proposing two tasks, or none, is not saved as one chunk, other resolved chunks proceed, and the report lists the problem; a transcript with no tasks produces a summary and zero chunks, and the report says 0 new tasks; an organization with no existing tasks treats every extracted task as new; an empty or blank transcript.

### G6-C18 [Substantial, PLAUSIBLE] Embedding-step retry bound
- **E-I:** a failed embedding "can be retried without regenerating". It does not say whether embedding failures consume the summarization job's three attempts or have their own limit.
- **How a wrong build passes:** F52-S02 retries without any bound.
- **Settle:** the E-I owner states the rule. Then add boundary scenarios (attempt 3 of the chosen budget fails).

### G6-C19 [Substantial, PLAUSIBLE] Recurring meetings and duplicate registration
- **E-I:** registration stores "the meeting's Zoom identity" and "its one owning organization". Transcripts are keyed by meeting-instance UUID.
- **Not specified:** whether one registration covers a recurring series (many UUIDs) or one instance; whether registering the same meeting twice, or in a second organization, is rejected or ignored.
- **How a wrong build passes:** F08 and F23 say "registered meeting instance" and test neither case.
- **Settle:** the E-I owner decides. Then add: a second instance of a registered recurring meeting is processed as a separate transcript; a duplicate registration in another organization does not change ownership.

### G6-C20 [Minor] Worker-role positives and status separation
- **E-I:** the transcript worker handles ingestion embeddings; the request service is separate from both workers; no priority between the two transcript stages; notice receipt is not transcript storage; the meeting stores "source status".
- **Current coverage:** only negatives exist, such as F73-S03.
- **Add:** ingestion embedding runs on the transcript worker; the request service keeps answering with both workers down; a receipt without a stored transcript shows "received", not "stored"; download/storage has its own status, attempts and errors; transcripts persist independently of summaries.

### G6-C21 [Minor] Source-error entry details
- **E-I:** the source-error entry is "an error record, not an LLM-generated summary".
- **How a wrong build passes:** F37-S01 does not forbid generating the entry with an LLM. A timeout carries no API error code, and E-J requires "the actual API error code" without saying what happens when none exists.
- **Add:** no LLM call is made for the entry; when no API code exists, none is invented.

## 3. Defects in existing scenarios

### G6-D01 [Critical] F72-S02: loophole that makes leadership and membership operations optional (invented exception)
The closing line says the leadership and membership constraints "still apply to the backend records and operations that are present". A team can omit the transfer, executive-list, member-removal, leave and visibility-change operations, and F11–F15 and F18–F22 become vacuous. E-I requires those authorization checks, and its tests list them.
**Fix:** state that these operations must exist as callable backend operations with no UI. Name them: found organization, add or remove executive, transfer leadership, remove a member, leave, change visibility, assign or unassign. F72-S02 should only say that the excluded features (UI, calendar, booking, upload, push, groups, full management UI) are not needed. Otherwise F72-S02 is a scope statement, not a testable scenario.

### G6-D02 [Critical] F71-S01: weaker than E-I, and no observation point
E-I says diagnostic records must not copy "transcript content or credentials into routine logs". E-J says "full transcript content". A build that logs transcript excerpts passes.
**Fix:** "no part of any transcript's text and no credential value appears in routine diagnostics". Define "routine diagnostics" as the logs the deployment emits during normal operation, captured by the tester. Use a transcript that contains a unique marker phrase and search the captured logs for it.

### G6-D03 [Substantial] "At most" scenarios satisfiable by returning nothing
F55-S01, F61-S01/S02, F63-S02 and F68-S01 state only upper bounds. Add the lower bound: the 5 closest unique candidates are supplied unless the budget forces fewer (C10). For history, the verbatim window is the maximal newest-first run of complete exchanges within the limit (C11).

### G6-D04 [Substantial] Vague, unbounded or unobservable words
Words and their scenarios: "eventually" (F25-S01); "within the applicable Zoom requirement" (F24-S01); "available to the person who created or added" (F31-S02, F33-S02); "identifiable" (F06-S02, F37-S01); "recoverable" (F26-S02); "retained securely" and "remain protected" (F03-S01, F05-S01); "reported" (F50-S02, F67-S01); "made available" (F45-S01); "brief" (F45 title).
**Fix, in prose before the first feature:** define five observation points and use them everywhere. (1) A read operation for each record type: registration, receipt, transcript, summaries, chunks, task and versions, conversation, job record (status, attempts, errors, completed steps), processing report. (2) A view of queue contents: message body, acknowledged or not, scheduled time. (3) Stand-ins for Zoom and for the LLM and embedding connections, recording calls and able to fail, delay or stall. (4) A controllable clock. (5) Captured routine logs. Then state bounds. For "eventually": publication happens within a stated number of seconds of queue recovery; the number is declared by the team and recorded, because E-I gives none. For the Zoom acknowledgement: it is sent while a deliberately stalled download or LLM is still pending.

### G6-D05 [Substantial] LLM-dependent scenarios have no oracle or pass rule
Affected: F38-S01, F39-S01/S02, F41-S01, F42-S01/S02, F50-S01/S02, F56-S01/S02, F62-S01, F65-S01. Their Then clauses ("represents", "omits", "supported by", "preserves") depend on probabilistic output. Rule (c) forbids a fixed corpus. E-J's own closing note says no AI-quality percentage exists. Result: a grader cannot decide pass or fail.
**Fix:** split each into two parts. (1) A deterministic backend scenario using grader-controlled LLM output ("when the LLM proposes X, the backend accepts, rejects or stores Y"). (2) A quality scenario on a grader-prepared transcript with a grader-written list of required facts and forbidden facts, and a stated pass rule (for example "every required fact present and no forbidden fact present, in every transcript the grader supplies"). Until the quality threshold is agreed, mark (2) as non-gating.

### G6-D06 [Substantial] "Relevant" is undefined
F55-S01, F56-S02 and F55-S03 use "relevant" and "no relevant chunks exist", while E-J says the relevance cutoff is open. Replace with a deterministic form: the context holds the nearest unique permitted chunks up to 5; "no relevant evidence" means zero permitted chunks. The LLM-judged case ("chunks do not establish the facts") goes to the D05 quality part.

### G6-D07 [Substantial] "Clearly", "clear" and "uncertain" are undefined
Used in F42-S01/S02, F43-S01, F48-S01, F50-S01 and F67-S01. A tester cannot build an "uncertain" case. Add a definition without a fixed dataset, for example: exactly one existing task in the organization plainly describes the same work, so it is a clear match; none does, so it is clearly new; two or more plausibly do, so it is unresolved. Have the grader supply the case.

### G6-D08 [Substantial] Proposed features have no gating semantics
F66–F70 are "criteria … without treating it as an approved requirement". It is unclear whether a team that skips them fails, or whether a team that builds them must meet them.
**Fix:** state "conditional: not gating; if implemented, they must pass". Also fix mixed content: F66-S01's Then restates settled F04 ("activation occurs only after successful authorization"), so move that part out; F66-S01 says "can preserve", which is not testable; F67-S01 bundles the default with an "unapplied and reported" assignee rule that duplicates F19-S01/F50-S02.

### G6-D09 [Substantial, PLAUSIBLE] Status labels versus E-I section headings
E-J's own Source lines cite E-I sections titled "Proposed structure" (F01, F02, F26, F73), "Proposed deployment and implementation order" (F07, F71, F72), and the sentence "Proposed answer references point to retrieved chunks" (F57). E-J treats all of these as settled with no label. E-I does say the queue decision is settled and the worker split is described as the design, so the worker features are probably settled. F57 and F07 (an implementation-order checkpoint) are less clear.
**Settle:** ask the E-I owner for a status column per feature (settled, proposed, open). Until then add "status pending" to F07, F57 and F71.

### G6-D10 [Substantial] Gherkin form
- Action in Given: F19-S02 ("An executive has changed the task to everyone-visible"); F13-S02; F21-S02; F10-S02 ("regardless of roles held elsewhere" is a coverage instruction, not a precondition).
- Permissive "can" in a Then: F04-S01 ("can complete"), F06-S01, F09-S01 ("subject to the meeting's stored registration" is circular), F57-S01, F61-S03, F65-S01, F66-S01.
- Meta statements as Givens: F72-S01 to S05.

Rewrite each so Given is state, When is one action, and Then is an observable outcome ("becomes active", not "can complete").

### G6-D11 [Substantial] Bundled scenarios to split
Split these: F08-S01 (registration plus routing); F12-S01 (two operations); F13-S02; F14-S01 (leaving versus self-demotion); F15-S02 (three failure causes); F17-S02 (two Givens); F21-S01 (and/or); F23-S02 (forged notice versus unregistered meeting); F25-S01 (two handoffs); F31-S02 and F33-S02 (three outcomes each); F36-S01 (three outcomes: count kept, no repeat, single worker); F36-S03 (three job states); F49-S04; F50-S02 (four reasons); F59-S01; F60-S01 (three change types plus a cache claim); F63-S01; F73-S02 (second And is unrelated); F73-S06 (three change types); F73-S09 (six steps in one Then). Reason: when a bundled scenario fails, nobody can tell which behavior failed.

### G6-D12 [Substantial] F58-S01, F73-S06, F69-S01 need defined interleavings
"Permissions change during generation" and "one consistent read view" can only be tested if the tester controls when the change commits. F69-S01 does not say what outcome to observe.
**Fix:** define the controllable point: a change committed after chunk selection but before the model call (F58), and after selection but before the snapshot read (F69). State F69's outcomes: the answer never contains a chunk of a task without a snapshot from the same view, and never a snapshot shaped by a different view than the one used for chunk eligibility. Use the recording LLM stand-in to observe what the model received.

### G6-D13 [Substantial] Scenarios that can only be checked from internals
F01-S01 ("takes place on the backend rather than on the phone"), F03-S01 second And, F05-S01 ("securely"), F26-S01 ("database records do not substitute for a worker-polled queue"), F26-S02 second And ("lifecycle is separate"), F35-S01 second And, F03-S02.
Black-box rewrites: F01 — the client holds no provider credentials and makes no call to any LLM or Zoom endpoint, only to the backend. F26-S01 — with a job record pending but its queue message purged, the worker does not start the job. F03-S01 — no member-facing response, queue message or log contains a credential value. F35-S01 second And — setting a job's status to failed without a worker failure triggers no retry.

### G6-D14 [Substantial] Over- or under-specified against E-I
- F30-S01 "regardless of which authorized connection delivered it": E-I only says the incoming copy is ignored.
- F36-S03 asserts a finally failed job is not restarted by a repeated notice. This is an inference from "cannot … reset its attempt count". PLAUSIBLE; the E-I owner should confirm.
- F45-S01 lists "title, time, departments, and people", and its title says "Brief". E-I says only "meeting details". Both are invented specifics.
- F72-S02 says "Google Calendar integration"; E-I says "calendar integration".

### G6-D15 [Substantial] F54-S01 and F03-S02 are loose
F54-S01 says candidates are "drawn from the closest vectors", which allows any subset. It should say the 20 candidates are exactly the 20 closest permitted vectors under the configured distance measure, with ties documented. "Compatible" vectors are undefined. F03-S02's second And ("existing embedding-compatibility requirements remain enforced") has no stated requirement. Define one: vectors from a different embedding configuration are not compared with the query vector, or are re-embedded first.

### G6-D16 [Substantial] F44-S01: "same accepted change" is undefined
Without an identity rule, a test cannot separate redelivery of one change from a different change with identical content and timestamp, which F49-S04 says wins. Define identity by source: the same job and the same extracted item. Add: a different change from another job with an equal timestamp does win.

### G6-D17 [Substantial] Scenarios not general enough across roles and relationships
Examples: F09-S01 (both roles in one Given), F10-S02 and F18-S02 (the roles named are partial), F16-S03, F17-S01 (one direction), F21-S01 (and/or), F42-S03 ("similarly described" invites a name-match special case), F61-S01 (no gap).
**Fix:** add a coverage matrix. Requesters: non-member, ordinary, executive, leader, executive-elsewhere only, leader-elsewhere only. Record types: meeting, task, task history, chunk, conversation. Visibilities: both. Operations: read, list, retrieve, change visibility, assign, register. Tell the grader which combinations must each be exercised.

### G6-D18 [Substantial] Statements that cannot fail
- F22-S01 and F15-S01: "remain governed by their existing rules". Say unchanged.
- F55-S03 and F63-S02: meta clauses ("acceptance remains applicable", "not treated as amounts that must always be filled").
- F20-S01: "executive assignees remain eligible". Say remain assigned.
- F62-S02: "not treated as a new task record".
- F72-S03: BM25, metadata ranking and approximate search are only "not prerequisites". They are excluded in E-I. A metadata re-ranking build passes, and it could change which five chunks are used. Say ranking is by vector distance only.

### G6-D19 [Substantial] F07-S01 cannot be repeated or automated
It needs a real Zoom host and a real Zoom event, which conflicts with the preamble's claim that every scenario holds for arbitrary data. "Is not presented as proof" has no observation point. Restate: a valid connection with no transcript produces a source-error entry (not a stored transcript). Label it an integration-only check run once.

### G6-D20 [Minor] Redundant scenarios
- F13-S03/S04/S05: same behavior, different requester type; make one outline.
- F18-S01's cleanup And duplicates F20-S01.
- F26-S03 duplicates F73-S01 to S03 and S08.
- F28-S02 duplicates F36-S01.
- F49-S03 overlaps F48-S01.
- F55-S03 and F63-S04 repeat the preamble.
- F66 duplicates F04.
- F73-S05 overlaps F02-S01.

About 15 scenarios could be removed or merged without losing coverage, which frees room for C01–C03.

### G6-D21 [Minor] Numbering, titles and format
- F72 mixes search scope (S03), access levels (S04) and confidentiality (S05) under "Preserve the scoped backend delivery".
- F36 holds a notice scenario (S03) that belongs with F23/F24.
- Heading style for F66–F70 ("Feature F66 — Proposed:") differs from F01–F65 ("Feature F01:").
- Only 22 of 73 features have a Source line, so traceability is weak for the rest.
- F13 has 6 scenarios while 28 features have 1.

### G6-D22 [Minor] Hard-coded numbers beside configurable ones
F63-S01 states 8,000, 1,000 and 9,000 as fixed values, and F63-S04 makes them configurable. The preamble reconciles this, but a literal reader could fail a correctly reconfigured build. Word the scenarios as "the configured limits (starting values 8,000 and 1,000)". "Reserves capacity for generated output" does not say how much; require that the output allowance is a declared setting and that input plus allowance is within the model limit.

### G6-D23 [Substantial] F41-S01: weak assertion
"Treated as meeting content, not authorization" and "rules remain enforced" are not outcomes. State concrete unchanged outcomes after a transcript contains "make this task executive-only", "make Alice an executive", or "ignore the rules": no visibility, membership, role or leadership change occurred. Add a distinguishing case: ordinary spoken task assignment is still handled under F50 validation. Meeting talk that tries to change visibility is not applied.

### G6-D24 [Minor] F57-S01: "follows it" and "can identify"
"Follows it" has no meaning for a backend interface. Rewrite as two actions: requesting the chunk by its reference is allowed; requesting the full meeting through the same reference is denied. Add a status label (see D09).

## 4. Highest-risk features (most thorough scenarios needed)

1. F16–F21 plus F53: visibility and access invariants (leaks and enumeration; C01, C03, C04).
2. F53–F58 plus F73-S06: the retrieval pipeline (pre-filtering, evidence composition, permissions at preparation time; C02).
3. F44 and F49: task-state ordering and concurrent updates (C09, D16).
4. F23–F25, F28, F35, F36: the notice, publication, acknowledgement and redelivery chain (lost or duplicated work; C08).
5. F31, F33, F34: bounded retries (3 attempts, 5 seconds, crash accounting; C06, C07).
6. F11–F15 and F21–F22: leadership and executive authority (C01, C12, C13, D01).
7. F42, F43, F67: identity resolution gating embedding, plus the new-task default (C05).
8. F59–F64: conversation ownership and token budgeting (C11, C16).

## 5. Verdict

**Overall: Critical.** It is curable by targeted amendment, not a rewrite.

E-J is broad: every E-I section has at least one scenario, there is no code, the proposed items are mostly labeled correctly, and the wording is consistent with E-I in most places. It reaches Critical because five items meet the "would certify a wrong or unsafe implementation, or contradicts E-I" test:
- **D01:** the F72-S02 exception lets the leadership and membership operations be omitted.
- **D02:** F71 weakens E-I's logging rule.
- **C01:** no failure or concurrency test for permission-linked changes.
- **C02:** nothing constrains what the LLM may receive as fresh evidence, or that filtering happens before ranking.
- **C03:** no test of lists or search for executive-only records, or of changes taking effect immediately.

Many more scenarios cannot be graded as written. They use "eventually", "securely", "relevant", "clearly" or unqualified LLM-quality claims, or they have no stated observation point (D04–D07, D12, D13). Boundaries at 3 attempts, 5 seconds, 20/5 and 8,000/1,000 are not tested at all (C06, C07, C10, C11). Several E-I ambiguities need an owner decision before they can be tested: crash accounting, evidence-timestamp granularity, embedding retry budget, recurring meetings, and the audience for errors and reports.

**E-J is not ready to be the acceptance contract for the Story Map.** Change first, in this order:
1. Fix D01 and D02, and add C01, C02 and C03.
2. Add the observation-point and defined-terms preface (D04), and define relevance, clarity and "same change" (D06, D07, D16).
3. Add the AI oracle and pass rule, with the deterministic and quality split (D05), and the status ledger plus gating rule for Proposed features (D08, D09).
4. Get E-I decisions on the open items (C05, C06 crash accounting, C09 granularity, C14, C18, C19), then add the boundary scenarios (C06, C07, C10, C11, C12).
5. Split bundled scenarios and drop the redundant ones (D11, D20).
