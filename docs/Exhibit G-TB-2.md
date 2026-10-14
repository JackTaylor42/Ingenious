# Exhibit G-TB-2: Product Management Coverage Review of Exhibit E-TA

**Perspective:** Product Manager responsible for delivering Ingenious Meetings  
**Review date:** October 13, 2026  
**Primary sources:** [Exhibit E-TA](Exhibit%20E-TA.md), version 5; [Story Map](Story%20Map.md), current working copy; [Exhibit E-DA](Exhibit%20E-DA.md), version 11  
**Supporting sources:** [Exhibit E-J Amendments](Exhibit%20E-J%20Amendments.md), [Exhibit E-DB](Exhibit%20E-DB.md), and the previous review, [Exhibit G-TB-1](Exhibit%20G-TB-1.md)

**Recommendation:** Accept E-TA as a substantially complete, conditional usability research plan. Product acceptance remains pending. Every Story Map card and E-DA screen family has a planned research connection, but backend acceptance criteria, some interaction details and actual readiness are not established by that connection.

This assessment reviews the supplied documents, including their current local revisions. It does not certify an interactive build, inspect every mockup, execute technical tests or report participant findings. E-TA §11 explicitly records usability evidence as **NOT RUN**, technical evidence as **NOT RECORDED** and acceptance as **PENDING**. Source-document instructions to moderators or implementers are assessed as requirements, not executed by this review.

## 1. Coverage verdict

| Dimension | Finding | Delivery implication |
| --- | --- | --- |
| Story Map breadth | All 13 contractual cards and all 3 Stretch cards have planned research mappings in E-TA §6. | Complete card-level representation; not complete acceptance-scenario validation. SM-11/12 have indirect interface coverage only. |
| E-DA breadth | All 20 screen families are mapped, including role, failure, recovery and selected accessibility conditions. | Strong workflow coverage; not proof that every state, control or global rule is tested. |
| Research depth | 24 research questions, 114 primary task prompts and 29 required variant families; separate action, comprehension, recovery, satisfaction and delayed-return measures. | Suitable for formative evaluation if the specified fixtures and cohorts are available. Variant families can contain several trials; these counts are not participant totals. |
| Delivery traceability | E-TA §11 separates human observations from technical evidence and proposes a common acceptance ledger. | Good structure, but scenario expansion, assigned people and evidence links remain necessary. |
| Execution readiness | Interactive transitions, policy-correct fixtures, real-device accessibility and recruitment are gated, not demonstrated. | Fieldwork may begin only for packs that pass their own readiness checks. |
| Acceptance status | No executed results are recorded in the plan. | No release pass rate, usability success claim or implementation acceptance can be inferred. |

The Story Map expressly excludes UI and starts after sign-in, apart from Zoom authorization. E-DA specifies the interface for using those capabilities. Consequently, E-TA must cover E-DA's human interactions while technical evidence closes the backend contract. Demo user selection, one active organization and scripted consent are valid study constraints; they do not validate real identity, organization routing or Zoom consent.

## 2. Story Map coverage and remaining acceptance evidence

| Card | Planned E-TA coverage | PM assessment and remaining evidence |
| --- | --- | --- |
| SM-01 · Zoom connection | RQ-01/02/04; T-001–007 and T-015 | Strong entry, cancellation and reconnection coverage. Real authorization, activation, credential renewal and requester identity need integration evidence; SCR-20 is a stand-in. |
| SM-02 · Registration and routing | RQ-03/04/17/19; T-008–016, T-084/085, T-109/110 | Strong host selection, audience, validation and occurrence interpretation. Global uniqueness, ownership and cross-organization routing require technical tests; two dated rows do not prove series registration behavior. |
| SM-03 · Notice intake | RQ-05/16; T-017–020, T-102, T-109/110 | Users can be studied interpreting visible intake outcomes. Signature validation, acknowledgement behavior, transactional notice/outbox persistence and duplicate/recurring notices are backend obligations. |
| SM-04 · Transcript storage | RQ-02/05/16; T-018 and report/recovery conditions | Stored-versus-not-received comprehension is represented. Require the real Zoom-to-stored-transcript checkpoint, duplicate-safe persistence and durable handoffs. A scripted Stored label cannot close it. |
| SM-05 · Summary and task chunks | RQ-06/08; T-021–023, T-086/111 | Strong output interpretation, omissions, diagnostics and genuine zero-task coverage. Separately verify accepted/rejected model output, task/chunk structure, source-error records and report audience. Report actual AI fact quality under the agreed source rules. |
| SM-06 · Visibility | RQ-08/10/12/14/16; T-107/108, V-19 | Broad role-sensitive reading, independent audiences and changed-access coverage. Backend tests must establish current permissions, organization boundaries, non-enumeration and permission-filtered counts and origins. |
| SM-07 · Processing recovery | RQ-02/05/15/16/17; continuous and prepared recovery tasks | Strong visible retry and retained-state coverage. Verify attempt budgets, delay boundaries, timeouts, crash/redelivery behavior, saved-step resumption, deauthorization and safe re-drive independently. |
| SM-08 · Task matching | RQ-06/09; T-031/088 | Covers understanding of New/Updated and a continuing task. It cannot establish matching accuracy, same-organization selection, unresolved-item isolation or concurrency safety. |
| SM-09 · Executive controls | RQ-10/11/12/17; T-034–041, T-089/093/094, linked T-105/106 | Strong eligibility, consequence, draft and reversal coverage. Atomic cleanup, authority checks, concurrent changes and organization-scoped effects still need technical evidence. |
| SM-10 · Dated task versions | RQ-07–09/11; T-024–033, T-087/088 | Strong current/history discovery and interpretation. Verify evidence-time ordering, equal timestamps, older arrivals, current-version selection and assignment validation in storage. |
| SM-11 · Embedding | RQ-13–15 through Ask and Sources | Indirect usability relevance only. Compatible model/dimension configuration, resolved identity/visibility prerequisites and embedding retry without repeated completed work need technical tests. |
| SM-12 · Semantic search | RQ-13–15; role-specific V-08 | Covers asking, insufficient information and evidence access. The keyword router proves neither semantic retrieval nor filtering before exact ranking. Verify permitted-set ranking, candidate/context limits, deduplication and deterministic ties. |
| SM-13 · Grounded answers | RQ-13–15/20; T-043–052, T-090–092 | Strong answer/source navigation and interruption coverage. Verify grounding, permission-check timing, separate agent execution, persisted results and duplicate-safe processing. Resolve the source status of F57. |
| SM-14 · Conversations — Stretch | RQ-21; T-072–075, T-097/098 | Good conversation selection, continuation and deletion coverage. Persistence, ownership, history budgets, fallback and changed-permission retrieval need technical evidence. No allocated Stretch return cohort establishes memorability. |
| SM-15 · Current enrichment — conditional Stretch | RQ-22; T-076–078/099, V-26/27 | Historical/current reconciliation and four/five-task presentation are planned. Verify consistent snapshots, one entry per distinct selected task and current-record priority. Four/five-task fixtures are examples, not retrieval targets. |
| SM-16 · Membership — Stretch | RQ-23; T-079–083/100/101, V-18 | Transfer, removal, cancellation and leave guard are represented. Completed member departure is explicitly untested and incompletely specified. Atomic transfer and membership/assignment cleanup require separate tests. |

The Story Map incorporates amendment features F74–F92 in addition to the original E-J criteria. E-TA's grouped ledger is a useful index, but a checkmark against one card or feature family cannot establish all scenarios and subconditions. Conditional feature status and the unresolved F57 status must remain visible when the final acceptance baseline is approved.

## 3. E-DA interaction coverage

| E-DA area | Coverage in E-TA | Assessment |
| --- | --- | --- |
| Entry, Zoom and registration: SCR-01/03/16/18/20 | RQ-01–04/17/19; invitation selection and retained-form journeys | Strong simulated workflow coverage. External Zoom-page usability remains outside the stand-in study. |
| Meeting outcomes and processing: SCR-02/04/05 | RQ-05/06/16; T-102, T-109–111, V-29 | Strong state discrimination, recurrence, genuine empty output and report-audience coverage. Policy-correct non-registrant fixtures are still required. |
| Work and history: SCR-06/07/08 | RQ-07–09; badge repeat visit, complete-history comparison and assignment changes | Strong discovery and comprehension coverage. Older expanded entries and changed records must exist before testing. |
| Visibility and assignment: SCR-09/10 | RQ-10/11/17; continuous recovery, batch selection and reversals | Strong high-consequence coverage. Prepared-error retries must remain distinct from errors encountered during a continuous journey. |
| Questions, evidence and denial: SCR-11/12/17 | RQ-13–16; T-090–092/107/108 | Strong answer continuity and source round trip; next-read denial is tested without claiming previously seen information is erased. |
| Organization and people: SCR-13/14/15 | RQ-02/03/12/23 | Baseline authority and optional management are represented; completed departure remains a defined gap. |
| Conversations: SCR-19 and Stretch SCR-11 | RQ-21/22; V-26/27 | Good planned Stretch coverage, kept separate from baseline acceptance. |
| Global accessibility and presentation rules | RQ-18/24; T-061–065/112–114, V-20–25/28 | Meaningful fixed-1.5× comparisons and real-device VoiceOver conditions. These are selected conditions, not whole-app Dynamic Type, geometry or accessibility certification. |

E-TA improves validity by hiding moderator routes, accepting alternative valid routes, separating service wait from active time and comprehension from screen arrival, and distinguishing trained from first-use attempts. Seven-day memory anchors require demonstrated learning and matched returners. Role comparisons use shared workflows and retain exposure caveats. Proposed thresholds in §5 require agreement before results are examined; six observations remain formative evidence, not population-level certainty.

## 4. Disposition of the previous PM review

| G-TB-1 concern | Current disposition | Remaining condition |
| --- | --- | --- |
| Unsettled task audience, report/error audience and registration default | Resolved in source wording: E-TA D-TA-01–03, E-DA v11, Story Map and Amendments D-4–6. | Verify actual build and fixture compliance; do not reopen these confirmed choices as undecided. |
| Missing privacy reversal and loaded-access journeys | Added: T-034→105, T-041→106 and T-107/108, with allocation and probes. | Preserve state, capture subsequent reads and inspect assignment/history outcomes. |
| Three displayed snapshots versus up to five tasks | Resolved: all distinct selected tasks receive current entries; V-27a/b exercise positions four/five. | Coherent interactive fixtures and technical snapshot evidence remain pending. E-DB now indexes four/five-task examples. |
| Incomplete departure | Explicitly bounded to locate/guard-only evidence. | Still incomplete if a completed-departure claim is sought; optional Stretch does not block the 13-card contract. |
| Missing VoiceOver | Added RQ-24, T-112–114, V-28a–g and A-AT cohort. | Experienced users, real accessibility tree and captured spoken output required. |
| Missing recurring and genuinely task-free outcomes | Added T-109–111, allocations and comprehension criteria. | Distinct occurrence data and genuine zero-output fixtures required. |
| No executable delivery proposal or common ledger | Added dated slices, six-person pilot and §11 acceptance structure. | Owners, capacity, recruitment and actual scenario evidence are uncommitted. |

These changes close most research-design omissions. They do not close the corresponding execution or implementation obligations.

## 5. Remaining gaps and prioritized actions

| Priority / issue | Evidence and consequence | Required action / proposed owner |
| --- | --- | --- |
| High · policy-correct fixtures | E-DB's policy note says non-registrant Problem/recovery/report images still need replacement. Testing them would evaluate superseded diagnostic access. | UX owner: correct affected images and interactive states; preflight V-29, V-05 and V-19 against registrant, non-registrant and current-access conditions. Gate affected packs. |
| High · scenario-level acceptance baseline | Amendments remain marked draft; O-3–7 and F57 status remain dependencies. E-TA §11 has grouped, unexecuted rows. | Product/backend leads: record the approved source versions and required/conditional status, expand every required scenario/subcondition, and assign a named owner and evidence artifact. Resolve or explicitly bound each open technical decision under its source rule. |
| High · interactive readiness and integrated delivery | Static pictures and independently reset task fixtures do not establish a working meeting-to-task-to-answer pipeline. E-TA appropriately recognizes this, but records no successful run. | Backend and UX leads: link the real Zoom-to-stored-transcript checkpoint, then integrated summary/task/history/answer evidence as each slice becomes available. Trace the same permitted meeting and task identities through the build; pair this with human-use findings rather than introducing a new large participant pack. |
| High · study feasibility | E-TA proposes 108 distinct initial participants, up to 18 return visits and an additional six-person pilot if both run. Dates and responsible roles are proposals. | Project lead: confirm people, recruitment capacity and release dates. Select the pilot or funded slices and explicitly defer the remaining claims. Keep return dates tied to actual anchor sessions and allow for attrition. |
| Medium · supported-platform and global-rule coverage | E-DA specifies current and previous major iOS versions and screen-wide touch/type/navigation rules. E-TA records device settings but does not explicitly allocate both OS versions or a complete global-rule conformance check. | UX/accessibility owner: add a compact build/OS matrix and conformance audit for app controls, wrapping, focus, keyboard obstruction and navigation. Link defects to affected task conditions. Keep dark mode outside the tested claim, as E-DA specifies. |
| Medium · selected interaction boundaries | SCR-03 specifies 9–11 digits and normalization of spaces/dashes; SCR-10 introduces search above eight members; SCR-11 caps input at 1,000 characters and retains 20 questions. E-TA covers some nearby conditions, but does not explicitly allocate all these boundaries; V-23 permits search without requiring it. | UX/backend owners: add focused conformance cases for these specified boundaries and one required search-use observation if search usability is claimed. Keep API validation checks technical and human feedback/retention checks in the interaction evidence. No new feature is needed. |
| Medium, Stretch · completed departure | E-DA SCR-13 identifies Leave but lacks the complete confirmation/exit result; T-081/082 do not execute departure. | Stretch owner: specify and implement the endpoint before a completion trial, or retain the explicit unvalidated disposition. Do not invent a tap benchmark. |
| Low · stale source references | E-TA §6 still mentions 241 images although its opening and E-DB state 245. E-DA SCR-12 says gray restricted origin text while rule 13 specifies primary label color; E-TA flags the discrepancy. | Document owner: reconcile the count and origin styling before freezing fixtures. These are source-consistency defects, not proof of missing workflow coverage. |

The supported-platform audit and boundary cases above are additional review recommendations. They are not claimed as existing study allocations or as newly approved contractual gates.

## 6. Delivery decision

Proceed with the proposed formative pilot once its selected tasks pass readiness checks. Give real Zoom ingestion and current-permission behavior priority, followed by summaries, task identity/history and grounded answering. Keep optional conversation, enrichment and membership evidence separate.

For each release slice, require the approved criterion/version, a named owner, build/fixture identification, observed usability outcomes where applicable, technical run artifacts and a reviewer disposition. Use **planned**, **ready**, **observed**, **passed**, **failed** and **deferred** distinctly. Backend-only criteria may have no human trial, but still require their technical evidence. Any privacy disclosure or unintended audience/role change requires explicit defect resolution before acceptance.

**Final PM disposition:** E-TA version 5 provides broad and substantially improved planned coverage of the Story Map and E-DA version 11. Accept the research design subject to the readiness and targeted follow-up items above. Withhold product acceptance until the applicable scenario evidence, observed results and release decisions are recorded; no product acceptance is granted by this document.
