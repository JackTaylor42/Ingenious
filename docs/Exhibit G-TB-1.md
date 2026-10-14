# Exhibit G-TB-1: Product Management Coverage Review of Exhibit E-TA

**Perspective:** Product Manager responsible for delivering Ingenious Meetings  
**Reviewed documents:** [Exhibit E-TA](Exhibit%20E-TA.md), Version 2; [Story Map](Story%20Map.md); [Exhibit E-DA](Exhibit%20E-DA.md), Version 9; [Exhibit E-DB](Exhibit%20E-DB.md)  
**Referenced acceptance dependency:** [Exhibit E-J Amendments](Exhibit%20E-J%20Amendments.md), explicitly incorporated by the Story Map  
**Review date:** October 13, 2026

**Verdict:** Exhibit E-TA has strong planned usability coverage, but it does not establish that the app meets the Story Map's delivery contract. Accept it as a research plan subject to the gaps below; withhold product acceptance until usability results and technical acceptance evidence are available.

This is a document review. Moderator, implementation and Trello instructions in the source documents were treated as content to assess, not instructions to execute. The original attachment list named E-DB, while the request named E-DA; both were reviewed. Coverage below means planned coverage, conditional on fixture readiness and completed observations. No participant results or implementation validation were supplied or performed for this review.

## 1. Coverage assessment

| Area | Planned coverage in E-TA | PM assessment |
| --- | --- | --- |
| SM-01–02: connection and registration | RQ-01–04; consent, reconnection, host validation, audience and retained forms | Strong for the simulated workflow. Real OAuth and organization routing require technical evidence. |
| SM-03–04: intake and storage | RQ-05/16; readiness, stored transcript, failures and recovery | Covers visible outcomes. Authentic intake, transactional handoffs and duplicate-safe storage remain outside the study. |
| SM-05: summaries and task extraction | RQ-06–08; decisions, omissions, unapplied assignments and task facts | Strong interpretation coverage. Scripted data cannot validate extraction accuracy. |
| SM-06/09: visibility and executive controls | RQ-10–12/17; audience, eligibility, role changes and failed saves | Broad coverage, with missing reversal and access-change journeys described below. |
| SM-07–08/10: recovery, matching and history | RQ-02/05/09/15; retry, New versus Updated, current and historical records | Strong usability coverage. Retry budgets, concurrency and evidence-time ordering require technical tests. |
| SM-11–13: embedding, search and answers | RQ-13–15; supported answers, insufficient information, citations and continuity | Strong interface coverage; embedding, ranking and actual grounding are not validated. |
| SM-14–16: Stretch | RQ-21–23; conversations, snapshots, transfer and removal | Represented, but departure is incomplete and enrichment requirements need reconciliation. |

The plan represents **13/13 contractual cards, 3/3 Stretch cards and 20/20 screen families**. All **104 primary task IDs** appear in the allocation, including return tasks. These are traceability counts, not completion rates or evidence that every acceptance scenario is covered. E-TA correctly distinguishes usability from technical acceptance (E-TA §§1, 6 and 8).

Its strongest features are separate action and comprehension scoring, consequence predictions before consequential actions, continuous recovery tasks, matched comparisons, and explicit treatment of unavailable fixtures. These make the plan substantially more useful than a checklist of successful taps.

## 2. Gaps to close

### High priority: reconcile unresolved product decisions

E-DA assumes new tasks inherit meeting visibility (§5.3) and processing reports are readable by everyone permitted to see the meeting (SCR-05). The referenced acceptance amendments still leave initial task visibility (O-1) and the broader audience of final errors, source-error entries and processing reports (O-2) open. Tests currently exercise assumptions that are not consistently recorded as approved requirements. O-1 explicitly gates acceptance sign-off.

**Action:** Record the decisions and synchronize the acceptance criteria, E-DA and E-TA. Also resolve E-DA §10's separate question about defaulting executive meeting registrations to Everyone; that registration default is distinct from the initial visibility of extracted tasks.

### High priority: add continuous privacy reversal and access-change evidence

Restriction, demotion and promotion are tested independently (T-034/035 and T-040/041). C-10 mentions that reopening visibility does not restore previously removed assignees, but no allocated continuous journey demonstrates that behavior. Promotion from the initial fixture likewise does not test whether assignments removed by a prior demotion stay removed. Prepared Not found states do not establish the experience of losing access to a previously loaded record.

**Action:** Add restrict → reopen and demote → promote journeys without resetting intermediate data; inspect assignments and history at the endpoints. Add an access-change trial from a previously loaded record. Keep backend checks for current permissions, immediate denial and atomic cleanup separate from usability observations. Relevant requirements are Story Map SM-09 and amendment F76-S03/S04.

### Medium priority, Stretch: reconcile enrichment requirements

Story Map SM-15 requires one current snapshot per distinct selected task, up to five. E-DA SCR-11 displays at most three “Right now” lines. E-TA's largest illustrated example, T-077, covers three tasks, leaving the four/five-task behavior unspecified. Backend context and visible presentation may intentionally have different limits, but that distinction is not resolved across these documents.

**Action:** Clarify whether the limit concerns backend context, visible presentation, or both; test the agreed boundary. Preserve V-26's separate historical/current deadline-reconciliation test.

### Medium priority, Stretch: complete departure before claiming completion coverage

T-081 locates Leave and T-082 checks the leader guard. Neither completes departure. E-TA §6 and its readiness gate explicitly acknowledge that E-DA lacks a final confirmation/exit flow and E-DB lacks a completed-leave state.

**Action:** Complete E-DA's departure flow before adding a completion task, or retain the explicit locate/guard-only claim. Do not count current RQ-23 coverage as evidence of completed departure.

### Medium priority: cover the remaining accessibility commitment

E-TA addresses enlargement and toggle accuracy, with appropriate limits on fixed 1.5× mockups and actual-device extensions. E-DA §3 rule 5 also specifies that VoiceOver reads the status word first. E-TA provides no corresponding VoiceOver task.

**Action:** Add device-based assistive-technology checks for status announcements and the relevant navigation/actions. Retain the existing limits on fixed 1.5× text claims; enlarged screenshots alone do not establish assistive-technology usability.

### Medium priority: add focused lifecycle variants

E-DA SCR-02 promises separate rows for recurring-meeting occurrences, but E-TA has no explicit task for distinguishing or opening repeated occurrences. The plan also lacks a clear successful, genuinely task-free meeting case distinct from tasks being inaccessible: V-19 tests an Everyone-visible meeting whose tasks are restricted, not successful processing that produced no tasks.

**Action:** Add focused variants for recurring occurrences and a successful no-task outcome. Retain technical tests for per-instance ingestion and valid empty extraction. Screen-family coverage should not be interpreted as coverage of every lifecycle or data condition.

### Delivery priority: commit to an executable study scope

E-TA §8's full-bank option requires **96 participants plus up to 18 matched return visits**, with additional recruitment possible if the required matched learners are not obtained. The plan defines allocation and readiness gates, but does not provide a recruitment commitment or execution schedule.

**Action:** Assign owners and dates by release slice. If a smaller pilot is selected, explicitly defer unobserved claims rather than treating the full task bank as executed coverage.

## 3. Delivery recommendation

Proceed with a staged usability pilot once each selected pack passes E-TA's readiness gate. Maintain one acceptance ledger linking Story Map scenarios to usability results, technical tests, unresolved decisions and owners. Record planned, ready, observed, passed and deferred states separately so a task's presence in the document cannot be mistaken for acceptance evidence.

Prioritize the real Zoom authorization → registration → transcript-ready notice → stored-transcript checkpoint and permission behavior, then MVP tracking and answering. Keep Stretch acceptance separate from the thirteen-card delivery contract.

E-DB's 241 static mockups support visual review. Actual interaction, touch accuracy, timing, saving, validation and recovery claims require the working prototype specified by E-TA §2. This review does not establish prototype readiness or a passed release.

**Acceptance recommendation:** Accept E-TA as a research plan with the above follow-up work. Product acceptance remains pending observed usability results, technical acceptance evidence, and resolution of the relevant product decisions.
