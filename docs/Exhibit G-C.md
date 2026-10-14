# Exhibit G-C: Product Management Critique of Exhibit E-D

My assessment: **E-D is a strong requirements-traceability document, but it is insufficient as an MVP release gate.** It is precise about many permission rules and refreshingly honest about what mocked AI tests can prove. Its biggest weakness is that observable behavior is often treated as evidence of product success.

I also read E-C. Several concerns below originate in the agreed design; E-D should surface those unresolved decisions rather than silently invent answers.

1. **The MVP lacks prioritization.**

   There are **117 feature rows**, covering organizational governance, shared resources, AI extraction, hybrid search, two integrations, and scheduling. The document provides dependencies, but no release sequence, relative priority, or distinction between essential user value and supporting complexity. The skeletal product is mentioned without a clearly identified acceptance subset.

   I would organize delivery around complete user journeys: process one meeting, verify its tasks, retrieve an answer, correct a mistake. If the 50/25/25 distribution is a required assessment rubric, define how it is measured and map capabilities to it. Otherwise, the percentages cannot guide acceptance. [Delivery objectives](Exhibit%20E-D.md#delivery-objectives-and-success-criteria)

2. **The tests can pass while the central product fails.**

   TASK-04 accepts a “defined existing-task match”; TASK-05 accepts a “clear extracted person match.” Those conditions test how the application handles a supplied answer, while the hardest product problem is producing the right answer.

   The introduction acknowledges this limitation, which is good. But release acceptance never supplies the complementary evidence: representative meeting examples, expected tasks and owners, task-matching accuracy, unsupported-answer frequency, and acceptable correction burden.

   Add a separate evaluation plan with explicit release thresholds. Include repeated task names, tentative commitments, contradictory statements, and multiple people with the same name. [Testing boundary](Exhibit%20E-D.md), [task matching](Exhibit%20E-D.md#9-summaries-task-extraction-records-and-revisions)

3. **Automatic processing has no clearly defined authority.**

   TASK-13 automatically applies clear changes while enforcing assignment permissions. ACCESS-17 permits assignment only within the actor’s subordinate scope. But who is the actor when a Zoom notification starts processing?

   Suppose an ordinary member uploads minutes saying, “The executive will submit the budget.” The identity and commitment may be clear, yet the uploader lacks authority to assign that executive. The specification does not say whether to reject the assignment, preserve it as a proposal, or request an authorized decision.

   Define the processing authority and the user-visible outcome for **clear but unauthorized** changes. Clarity and permission are separate questions. [Assignment authority](Exhibit%20E-D.md#3-content-grants-visibility-and-blocks), [automatic updates](Exhibit%20E-D.md#9-summaries-task-extraction-records-and-revisions)

4. **Permission filtering leaves a conversation-history gap.**

   APP-04 retains previous agent conversations. SEARCH-09 includes that history alongside currently permitted retrieval results.

   A member could receive restricted information, lose access, and then ask the agent to repeat its previous answer. Filtering newly retrieved records does not establish how the previously disclosed content is handled.

   Specify organization boundaries for conversations and how history containing restricted information is treated after access changes. Add a test covering access revocation followed by a conversational follow-up. [Conversation retention](Exhibit%20E-D.md#1-mobile-interface-and-backend-agent), [context construction](Exhibit%20E-D.md#11-search-indexing-and-agent-context)

5. **Task matching is also an access-control decision.**

   Later meeting mentions expand task access and can clear previous blocks. Current access exposes the task’s full history. Consequently, incorrectly matching two similarly named tasks could both corrupt their state and expose historical information to additional people.

   This raises the stakes of TASK-04 considerably. “Existing-task match” needs stronger acceptance criteria than an ordinary extraction result.

   Keep the agreed inheritance policy explicit, but require evidence for task identity, explain when processing expands access, and define recovery from an incorrect merge—including the resulting grants. Task-state undo alone does not establish that recovery. [Historical visibility and inherited access](Exhibit%20E-D.md#3-content-grants-visibility-and-blocks)

6. **Duplicate suppression could prevent recovery from failed processing.**

   ZOOM-06 suppresses further processing once a transcript is stored. Consider this sequence: the transcript is saved, task extraction fails, and the notification is retried. The specified rule appears to suppress the retry even though the intended work never completed.

   Distinguish content received, processing started, processing failed, and processing completed. Require retries to finish incomplete work without duplicating completed tasks. Also cover two notifications arriving simultaneously; sequential duplicate fixtures do not prove that case. [Duplicate handling](Exhibit%20E-D.md#7-zoom-authorization-automatic-ingestion-and-duplicate-handling)

7. **Shared resources lack conflict semantics.**

   Shared tasks have one state and assignee list, but the document leaves consequential interactions unresolved:

   - Two authorized editors make conflicting changes.
   - An editor in A undoes a later change made in B.
   - A person belongs to A and B, then leaves A: their shared-task assignment is removed, while B-issued access remains.
   - An executive in A cancels a meeting shared with B.

   These need explicit expected outcomes. “Both organizations reference the same task” proves shared identity; it does not establish predictable collaboration. [Shared changes](Exhibit%20E-D.md#6-shared-meetings-and-tasks), [departure cleanup](Exhibit%20E-D.md#3-content-grants-visibility-and-blocks), [cancellation](Exhibit%20E-D.md#5-meeting-calendar-and-zoom-operations)

8. **Several user journeys stop before resolution.**

   TASK-12 generates a clarification request, but does not identify who receives it, who may answer, or how the answer resolves the pending task without duplication. Reminders explicitly leave completion, overdue, and timezone behavior undecided. Calendar synchronization says “midnight” without identifying whose timezone; availability privacy does not specify whether stored and displayed data contains only busy intervals or additional event details.

   E-D is right not to invent these policies. However, they should appear as **open decisions blocking the affected capability**, with an owner and resolution date. Otherwise, developers will make product decisions independently. [Clarification](Exhibit%20E-D.md#9-summaries-task-extraction-records-and-revisions), [reminder decisions](Exhibit%20E-D.md#10-daily-task-reminders), [availability](Exhibit%20E-D.md#12-google-calendar-availability-and-heat-map)

I would preserve the feature IDs and exclusion checks, then add three things: a prioritized release slice, a register of unresolved product decisions, and a validation plan covering real AI quality, integration behavior, and complete user journeys. Measure whether members can reliably find decisions and owners—and how much correction work leaders must do—not just whether every row passes.
