# Exhibit E-D: Unit-Testable Feature List

This exhibit translates [Exhibit E-C](Exhibit%20E-C.md) into features with observable behavior, amended by the subsequently agreed authorization changes. The current model has executives and ordinary members, executive-only or everyone-in-the-organization visibility, one organization per meeting or task, and task-specific access to summary chunks independent of source-meeting visibility. These later decisions supersede the earlier grant, block, department-leader, and shared-record rules. Each row identifies a feature, a unit-test pass condition, and prerequisite features. Dependencies identify the main prerequisites; tests can supply their results through controlled fixtures. No implementation code is included.

Unit tests use isolated records, a controlled clock, and substitutes for the LLM, embeddings, Zoom, Google Calendar, notification delivery, and streaming transport. Interface behavior can be tested through its state and displayed values. AI tests verify processing of defined inputs and outputs, matching, prompt context, and permissions; they do not establish a live model's general accuracy. Live API compatibility and end-to-end stakeholder outcomes require separate validation.

## Delivery objectives and success criteria

The app serves student organizations through meeting scheduling, task tracking, structured summaries, and a searchable memory bank. The skeletal product processes Zoom-generated summaries; the MVP processes meeting minutes or transcripts. The functionality targets remain **50% basic interface and create, retrieve, update, and delete operations; 25% advanced functionality using an AI capability or individual third-party integration; and 25% novel functionality combining integrations, deeply embedded AI, or a custom algorithm**. These percentages are delivery targets, not additional runtime features or assigned percentages for the rows below.

MVP acceptance combines the features below: available meeting content becomes structured summaries and correctly linked tasks; authorized members retrieve decisions, owners, current state, history, and task-specific summary chunks; clear updates are automatic; ambiguity and source failures are reported; automated duplicates are ignored; task changes support undo; scheduling, approval, reminders, single-organization ownership, current-role visibility, assignment cleanup, and availability privacy behave as specified. The intended stakeholder outcomes are accessible meeting information and delegated work that is easier to identify, follow, and complete. Unit tests provide evidence for individual behaviors rather than proving those overall outcomes by themselves.

## 1. Mobile interface and backend agent

Source: E-C, Product and mobile experience; Search and organizational memory.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| APP-01 | Submit mobile prompts to the backend | Submitting a prompt sends its text and the authenticated user's context to the backend agent. The mobile request path delegates AI work to the backend. | ORG-01 |
| APP-02 | Display streamed agent responses | Given successive response fragments, the interface displays them in order and produces the completed response. | APP-01 |
| APP-03 | Process requests through a backend LLM call | Given a submitted prompt and prepared context, the backend invokes the LLM substitute and returns its response through the streaming path. | APP-01, SEARCH-09 |
| APP-04 | Retain the user's agent conversation history | The user's preceding conversation is retained for subsequent agent context, subject to the current-access checks in SEARCH-09. | APP-01 |
| APP-05 | Display the authorized active task list | The mobile task list displays tasks actively tracked by the selected organization and permitted for the viewer. Organization-local untracking removes the task from that organization's active list. | ACCESS-24, TASK-10 |
| APP-06 | Display permitted summaries, task chunks, and task details | The mobile interface presents authorized full meeting summaries or task-specific chunks, task names, assignees, completion states, overviews, optional due dates, and task history. Task-chunk access does not display an otherwise restricted full meeting. | ACCESS-24, TASK-01, TASK-06, TASK-07 |

## 2. Accounts, organizations, and roles

Source: E-C, Organizations, membership, and roles, amended by the two-role authorization decision. The organization leader remains an executive with the existing leadership responsibilities; leadership does not introduce a third content-visibility role. Departments remain descriptive and filtering metadata rather than authorization roles.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| ORG-01 | Sign in and represent an initially unaffiliated account | A signed-in new user has no organization memberships until membership is granted or the user creates an organization. | — |
| ORG-02 | Apply for organization membership | A user's application is recorded without immediately granting organization membership or content access. | ORG-01 |
| ORG-03 | Approve membership through the organization leader | Approval by the organization's leader grants membership; an actor without that authority cannot approve it. | ORG-02, ORG-05 |
| ORG-04 | Create an organization | Any signed-in user can create an organization; the founder becomes its leader and an executive with organization-wide visibility. | ORG-01 |
| ORG-05 | Maintain exactly one executive leader | An organization retains exactly one leader, and that leader holds executive status. A change that would leave zero or multiple leaders is not applied. | ORG-04 |
| ORG-06 | Transfer leadership | Transferring leadership to another organization member makes that member the sole leader and an executive; the previous leader remains an executive. | ORG-05 |
| ORG-07 | Require leadership transfer before departure | A current leader cannot leave the organization; departure becomes permitted after leadership is transferred. | ORG-06, ACCESS-22 |
| ORG-08 | Represent multiple organization memberships and department metadata | A user can belong to multiple organizations, with department membership retained as descriptive/filtering metadata. Each organization evaluates that user's executive or ordinary status separately; department membership grants no content access. | ORG-01, ORG-04 |
| ORG-09 | Appoint executives | An executive can appoint another organization member as an executive; an ordinary member cannot perform that appointment. | ORG-08 |
| ORG-10 | Update visibility immediately upon executive appointment | After appointment, the member's next authorized read in that organization can retrieve executive-only meetings, tasks, and task chunks as well as everyone-visible records. Appointment in A does not change their role in B. | ORG-09, ACCESS-21 |
| ORG-11 | Update visibility and assignments upon executive withdrawal | Withdrawal changes the member to ordinary status, removes their assignments on executive-only tasks in that organization, and excludes executive-only meetings, tasks, and task chunks from subsequent reads. Everyone-visible task assignments and access remain. | ORG-12, ACCESS-21, ACCESS-14 |
| ORG-12 | Restrict executive withdrawal to the leader | The organization leader can withdraw another member's executive appointment; another executive without leadership cannot. | ORG-05, ORG-09 |
| ORG-13 | Synchronize executive roles with Board metadata | Executive appointment adds Board department membership; withdrawal removes it. Founder and incoming-leader executive appointments follow the same rule. Board membership itself is not an additional content-access mechanism. | ORG-04, ORG-06, ORG-09, ORG-12 |

## 3. Executive/everyone visibility, task chunks, and assignments

Source: Latest authorization decisions, replacing E-C's department and individual grants, blocks, inherited access, and shared-record authority.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| ACCESS-01 | Associate each meeting and task with exactly one organization | Each meeting and task stores one organization identifier. Creation or update with zero or multiple owning organizations is rejected. Summaries and chunks retain the owning organization of their associated records. | ORG-08 |
| ACCESS-02 | Apply meeting visibility to its calendar entry and full content | An executive can retrieve either visibility class in their organization; an ordinary member can retrieve only everyone-visible meetings, their calendar entries, full transcripts, and full summaries. | ACCESS-01, ACCESS-05 |
| ACCESS-03 | Give executives organization-wide meeting and task visibility | An executive sees all meetings, tasks, and their task chunks in their organization, regardless of executive-only or everyone visibility. Executive status does not expose another organization's records. | ACCESS-01, ORG-09 |
| ACCESS-04 | Give ordinary members access to everyone-visible records | An approved ordinary member can view everyone-visible meetings and tasks in their organization but not executive-only records. Everyone means organization members, not unrelated app users or the public. | ACCESS-01, ACCESS-05 |
| ACCESS-05 | Store independent two-option visibility on meetings and tasks | Every meeting and task has executive-only or everyone-in-the-organization visibility. The meeting's stored visibility and a linked task's stored visibility are independent. No department, individual-grant, or block-based access setting is used. | ACCESS-01 |
| ACCESS-06 | Treat departments, included people, and groups as non-authorizing metadata | Department labels, named meeting people, or private group membership do not grant access to an executive-only meeting or task. Visibility is decided by organization membership, role, and the record's visibility setting. | ACCESS-03, ACCESS-04 |
| ACCESS-07 | Apply record visibility even to its creator | A creator's identity does not override the meeting's visibility. Missing optional people or department fields do not change the record's selected visibility. | ACCESS-02, ACCESS-05 |
| ACCESS-08 | Provide assignees all task information and linked chunks | A valid assignee can retrieve task name, status, overview, assignees, due date, full task history, and every chunk linked to that task. The ordinary-assignee eligibility rule ensures ordinary assignees have everyone-visible tasks. | ACCESS-10, ACCESS-19, ACCESS-17 |
| ACCESS-09 | Keep task access separate from full source-meeting access | A task viewer or assignee can retrieve permitted task chunks from an executive-only meeting without retrieving its full transcript, full summary, or unrelated task chunks. | ACCESS-02, ACCESS-20 |
| ACCESS-10 | Authorize full task information and history using current role and visibility | A permitted task viewer receives the overview and all historical rows with the same task identifier, regardless of when their role changed. An ordinary member cannot retrieve an executive-only task's history. | ACCESS-03, ACCESS-04, TASK-07 |
| ACCESS-11 | Restrict meeting and task visibility changes to executives | An executive of the record's organization can change its visibility. An ordinary member, including a creator or assignee, cannot change it; an executive of another organization cannot change it. | ACCESS-01, ACCESS-03, ACCESS-05 |
| ACCESS-12 | Expand task access through an explicit everyone-visibility change | After an executive changes a task to everyone-visible, ordinary organization members can retrieve its full information, history, and linked chunks, including chunks from restricted source meetings. | ACCESS-11, ACCESS-10, ACCESS-20 |
| ACCESS-13 | Restrict a meeting or task by changing it to executive-only | After an executive changes a record to executive-only, ordinary members cannot retrieve that record. A meeting change affects full meeting access; task-chunk access still follows each task's independent visibility. | ACCESS-11, ACCESS-02, ACCESS-20 |
| ACCESS-14 | Remove ordinary assignments automatically when a task becomes executive-only | Changing a task to executive-only automatically removes its ordinary assignees and retains executive assignees. Demoting an executive likewise removes their assignments on executive-only tasks while preserving everyone-visible task assignments. | ACCESS-13, TASK-01 |
| ACCESS-15 | Preserve visibility when an assignment is removed | Removing an assignee changes the assignee list without changing task visibility. The former assignee retains access whenever their current role permits the task's visibility. | ACCESS-17, ACCESS-10 |
| ACCESS-16 | Keep reopening task visibility separate from reassignment | Making a task everyone-visible again, or promoting a former assignee back to executive, does not automatically restore removed assignments. Reassignment requires a separate action. | ACCESS-12, ACCESS-14 |
| ACCESS-17 | Validate assignment authority and assignee visibility eligibility | Human assignment changes follow the same executive authority as visibility changes and are limited to members of the task's organization. An ordinary member cannot be assigned an executive-only task; an executive must explicitly make the task everyone-visible first. The agent also obeys assignee eligibility and does not silently change visibility to make an assignment valid. | ACCESS-11, ACCESS-05, TASK-01 |
| ACCESS-18 | Preserve independent task visibility when meetings mention or change around it | A later meeting mentioning an existing task, or a change in a source meeting's visibility, does not automatically overwrite that task's independent visibility. Only an authorized task-visibility change changes who can view it. | ACCESS-05, ACCESS-11, TASK-04 |
| ACCESS-19 | Associate each summary chunk with exactly one task | A stored task-summary chunk references exactly one task identifier. A record referencing multiple tasks is not accepted as a valid task chunk. Mixed-task or unrelated confidential content is outside the defined chunk model; no separate confidentiality-classification feature is introduced. | TASK-06 |
| ACCESS-20 | Evaluate chunk access through its linked task | A viewer permitted to see a task can see all its related chunks, even if a chunk's source meeting is executive-only. A viewer who cannot see the task cannot retrieve its chunks through a task query. | ACCESS-10, ACCESS-19 |
| ACCESS-21 | Reevaluate current-role visibility on subsequent access | Promotion permits subsequent executive-only reads; demotion prevents subsequent executive-only meeting, task, and chunk reads. Everyone-visible tasks and their chunks remain accessible after demotion, including chunks sourced from executive-only meetings. | ACCESS-03, ACCESS-04, ACCESS-20 |
| ACCESS-22 | Remove organization access and assignments on departure | Leaving an organization removes the member's assignments on its tasks and membership-based access to its records. Membership, role, assignments, and visibility eligibility in other organizations remain unaffected. | ACCESS-01, ORG-08, TASK-01 |
| ACCESS-23 | Keep management authority within the single owning organization | An executive can manage visibility and assignments only for records owned by their organization. Membership or executive status in another organization cannot authorize changes to those records. | ACCESS-11, ACCESS-17 |
| ACCESS-24 | Enforce current visibility before direct retrieval | Direct meeting, transcript, full-summary, task, task-history, and task-chunk retrieval checks organization membership and current role. Full meeting content uses meeting visibility; task records, history, and task chunks use task visibility. | ACCESS-02, ACCESS-03, ACCESS-04, ACCESS-10, ACCESS-20, ACCESS-21 |

## 4. Private groups without access grants

Source: E-C's private-group storage and ownership requirements. The newer visibility model retires using groups, departments, or selected individuals to grant or block content access.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| GROUP-01 | Save a private group of people | Any user can define a named group of selected people and persist it with that user as its owner. | ORG-01 |
| GROUP-02 | Limit group visibility to its creator | The creator can retrieve their saved groups; another user cannot retrieve those private groups. | GROUP-01 |
| GROUP-03 | Keep private group edits independent of content visibility | Creating or editing a private group does not change meeting or task visibility, create individual grants, or change executive status. | GROUP-01, ACCESS-05, ACCESS-06 |

## 5. Meeting calendar and Zoom operations

Source: E-C, Meeting calendar and Zoom operations; Automatic content reception and duplicate handling.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| MEET-01 | Capture meeting details and visibility in the mobile interface | The meeting form retains title, start and end times, a visibility setting, and optional people and departments, including multiple department metadata labels. The resulting record supports a Zoom link. Named people and departments do not grant visibility. | APP-01, ACCESS-05, ACCESS-06 |
| MEET-02 | Register each meeting in one joined organization | A member selects exactly one organization they belong to for each app meeting record. A multiple-organization record or registration in an organization they do not belong to is rejected. | ORG-08, ACCESS-01 |
| MEET-03 | Create a Zoom meeting through the backend | Given authorized member input and a successful Zoom API substitute response, the backend creates a meeting and saves the returned Zoom association and link. | MEET-01, MEET-02, ZOOM-01 |
| MEET-04 | Add created meetings to the owning organization's calendar | A newly created meeting carries its one owning organization from creation and appears in that organization's calendar subject to its meeting visibility. | MEET-03, ACCESS-01, ACCESS-02 |
| MEET-05 | Display authorized meeting details | Selecting a visible calendar entry displays its title, start and end times, Zoom link, departments, and people; absent optional fields are supported. | MEET-01, ACCESS-24 |
| MEET-06 | Register an existing Zoom meeting by link | Registration stores the existing meeting's Zoom link and exactly one selected organization, with its meeting visibility and optional app-specific department and people metadata. | MEET-01, MEET-02 |
| MEET-07 | Obtain metadata through authorized Zoom access | Given an authorized, successful metadata response, registration populates the meeting metadata from that response. The link alone is not treated as content authorization. | MEET-06, ZOOM-01 |
| MEET-08 | Support calendar-only registration | When automatic metadata or content retrieval is unavailable, manually supplied meeting details permit calendar-only registration without claiming content-retrieval authorization. | MEET-06 |
| MEET-09 | Represent content-enabled registration | Registration is represented as either calendar-only or enabled for automatic meeting-content retrieval. Retrieval eligibility checks the necessary host or account authorization and content availability. | MEET-08, ZOOM-01 |
| MEET-10 | Require approval for agent-created Zoom meetings | Before approval, an agent's meeting-creation proposal makes no Zoom creation call. After approval, an authorized request creates the meeting and places it on the calendar. Approval does not bypass permissions. | APP-03, MEET-02, MEET-03, MEET-04 |
| MEET-11 | Authorize direct meeting cancellation | The creator can cancel their meeting, and an executive can cancel a meeting in their organization. Other actors cannot cancel through those privileges. An authorized cancellation invokes the Zoom cancellation operation and updates calendar state. | MEET-03, MEET-06, ACCESS-03 |
| MEET-12 | Require approval and permission for agent cancellation | An agent cancellation makes no cancellation call before approval. An approved request still obeys creator/executive cancellation authority; unauthorized confirmation is rejected. | APP-03, MEET-11 |

## 6. Single-organization ownership and isolation

Source: Latest single-organization decision, replacing shared meetings and shared task records; E-C's retained task history and organization isolation requirements.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| SCOPE-01 | Match extracted tasks only within the meeting's organization | Processing a meeting in A matches or creates tasks owned by A. A similarly named task in B is not selected as the same task merely because its content is similar. | ACCESS-01, TASK-04 |
| SCOPE-02 | Keep task chunks and their source records within one organization | A task-summary chunk links its one task to a source meeting in the same organization. Cross-organization associations cannot be used to expose that task or meeting content. | ACCESS-01, ACCESS-19, TASK-06 |
| SCOPE-03 | Retain history when untracking an organization-owned task | Untracking removes a task from its owning organization's active list but retains its history under current task visibility. Unrelated tasks in other organizations are unchanged. | ACCESS-01, TASK-10 |

## 7. Zoom authorization, automatic ingestion, and duplicate handling

Source: E-C, Automatic content reception and duplicate handling; Meeting calendar and Zoom operations.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| ZOOM-01 | Connect a member's Zoom account through OAuth | A successful OAuth substitute result is associated with that member and is available for backend Zoom operations within its authorized access. | ORG-01 |
| ZOOM-02 | Limit automatic reception to registered meetings | A content-ready notification for an app-created or registered meeting is eligible for processing; an unregistered meeting is not ingested merely because a connected user can access it. | MEET-04, MEET-06, MEET-09 |
| ZOOM-03 | Route incoming content to the meeting's one owning organization | Incoming content is associated with the registered meeting's organization. The connected user's other memberships do not create additional ownership or sharing. | ZOOM-02, ACCESS-01 |
| ZOOM-04 | Fetch and process ready transcript content automatically | Given a recognized content-ready notification, available content, and sufficient authorization, the backend retrieves the transcript and triggers processing without a manual initiation step. | ZOOM-01, ZOOM-02, SOURCE-01, TASK-04 |
| ZOOM-05 | Check meeting-instance identifiers and transcript metadata for duplicates | Defined duplicate fixtures are recognized using meeting-instance identifiers and transcript metadata, rather than being stored and processed as new automated content. | ZOOM-02 |
| ZOOM-06 | Ignore later automated transcripts for an already populated meeting UUID | If a transcript is already stored for that meeting-instance UUID, an incoming automated transcript creates no replacement transcript and no new task-processing run. This includes an existing manually uploaded transcript. | ZOOM-05, SOURCE-04 |
| ZOOM-07 | Notify on Zoom transcript arrival even when content already exists | A recognized Zoom transcript arrival produces the arrival notification behavior whether or not the duplicate rule suppresses storage and processing. | ZOOM-02, ZOOM-06 |

## 8. Source errors, manual uploads, and input modes

Source: E-C, Missing content and deliberate uploads; Product and mobile experience.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| SOURCE-01 | Accept Zoom-generated summaries for the skeletal product | A supplied Zoom meeting summary enters the backend processing path as summary content. | ZOOM-03, TASK-04 |
| SOURCE-02 | Accept meeting minutes and transcripts for the MVP | A meeting-minutes or transcript input enters the summary-and-task processing path with its meeting association and metadata. | ACCESS-01, TASK-03, TASK-04 |
| SOURCE-03 | Store retrieval failure as a source-error summary entry | Unavailable content or a retrieval failure creates an entry in the meeting's summary record containing the unavailable-content message, API error code, meeting metadata, and a source-error classification. | MEET-06, ZOOM-02 |
| SOURCE-04 | Authorize deliberate transcript uploads | A member who created or added a meeting can upload its transcript at any time. An unrelated member does not receive upload authority merely from being able to view the meeting. | MEET-03, MEET-06 |
| SOURCE-05 | Validate upload metadata | Upload input supports title, start and end times, one organization, and department metadata. Missing required meeting time or organization, or selecting multiple organizations for one meeting record, is rejected. | SOURCE-04, ACCESS-01 |
| SOURCE-06 | Process deliberate uploads even when content already exists | An authorized manual upload supplies or revises meeting content and triggers task processing, including when the meeting already has a transcript. The automated duplicate-suppression rule does not suppress the deliberate upload. | SOURCE-04, SOURCE-05, TASK-04 |
| SOURCE-07 | Apply independent meeting and task visibility to uploaded content | The uploaded full transcript and full meeting summary use the meeting's visibility in its one organization. Generated task-specific chunks are retrieved through their linked tasks' visibility, without granting access to unrelated content or organizations. | SOURCE-06, ACCESS-02, ACCESS-20, ACCESS-24 |
| SOURCE-08 | Notify the meeting creator or registrant about source failure | A retrieval problem triggers notification to the member who created or added the meeting. | SOURCE-03 |
| SOURCE-09 | Explain missing content through retrieval | A permitted query matching a source-error meeting passes its metadata and error entry to the agent, which reports the unavailable content rather than inventing a meeting account. | SOURCE-03, SEARCH-07, APP-03 |
| SOURCE-10 | Exclude source errors from substantive extraction | A source-error entry is not treated as discussion content, does not produce substantive meeting summaries, and does not generate tasks from the error message. | SOURCE-03, TASK-03, TASK-04 |

## 9. Summaries, task extraction, records, and revisions

Source: E-C, Structured summaries and task processing; Task history, editing, and removal; Missing content and deliberate uploads, amended by the single-task chunk and two-role decisions.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| TASK-01 | Store task fields, independent visibility, and one owning organization | A task retains its name, assignees, completion state, brief overview, optional due date, exactly one owning organization, and its own executive-only or everyone visibility. Optional department labels are metadata rather than grants. | ACCESS-01, ACCESS-05 |
| TASK-02 | Create tasks manually without meeting content | An authorized member can create a task with assignees, completion state, and overview despite unavailable meeting content. Assignments still obey assignment authority. | TASK-01, ACCESS-17 |
| TASK-03 | Produce structured, task-oriented summaries | Given controlled extraction results for minutes or a transcript, processing stores a structured summary organized around tasks and preserves identified topics, decisions, and people. | TASK-01 |
| TASK-04 | Identify existing tasks and create genuinely new organization-owned tasks | Processing consults tasks in the source meeting's organization. A defined existing-task match updates or links that task without automatically changing its visibility; a new-task result creates a new identifier and one-organization task record with its own visibility. | TASK-01, TASK-03 |
| TASK-05 | Resolve people against member records | A clear extracted person match uses the corresponding member record. An ambiguous identity is not silently converted into a confirmed assignee. | ORG-08, TASK-04 |
| TASK-06 | Store one task per structured summary chunk | Each stored task-summary chunk describes exactly one newly created or existing task, retains that one task identifier and its source meeting association, and belongs to the same organization. Each chunk excludes other tasks; unrelated confidential content is outside this model. | TASK-03, TASK-04 |
| TASK-07 | Append timestamped task revisions | Applying a task-state change inserts a new timestamped version under the same task identifier and preserves all earlier versions. | TASK-01 |
| TASK-08 | Authorize manual completion-state and overview edits | An assignee or an executive of the owning organization with applicable task access can edit completion state or overview. A viewer without editing authority cannot. Each permitted edit creates a revision; being an ordinary viewer does not permit visibility changes. | TASK-07, ACCESS-24, ACCESS-11 |
| TASK-09 | Undo a task change without erasing history | Selecting a prior state for manual undo restores that state while retaining the recorded earlier changes and the timestamped undo state. | TASK-07, TASK-08 |
| TASK-10 | Untrack tasks through executives | An executive can remove a task from their organization's active tracking. Its task records and historical memory remain available under current task visibility; an ordinary viewer cannot untrack it through this privilege. | TASK-01, ACCESS-24 |
| TASK-11 | Reconcile evidence chronologically | The task-update context includes the dates of the underlying evidence. A defined older-transcript fixture adds historical evidence without reverting an established newer state; the overview reflects the chronology rather than upload order alone. | TASK-04, TASK-07, APP-03 |
| TASK-12 | Preserve unresolved identities or commitments and request clarification | A defined ambiguous-person or uncertain-commitment result remains unresolved, produces no invented confirmed assignment, and generates a clarification request. | TASK-04, TASK-05 |
| TASK-13 | Apply clear extraction and updates automatically | A clear processing result creates or updates tasks without per-change human confirmation, while still producing revisions and enforcing applicable action permissions. | TASK-04, TASK-07, ACCESS-17 |
| TASK-14 | Report processing results briefly | The report contains meeting topic/title, time, departments, people, the number of new tasks added, and any source errors or unresolved assignments. Updating an existing task does not count it as a new task. | TASK-04, TASK-12, SOURCE-03 |

## 10. Daily task reminders

Source: E-C, Task history, editing, and removal.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| REMIND-01 | Start due-date reminders seven days before the due time | With a controlled clock, a task with a due date becomes reminder-eligible seven days before its due time. The same due-date rule does not make a task without a due date eligible. | TASK-01 |
| REMIND-02 | Push reminders to assignees once per day | During the specified reminder period, notification calls target the task's assignees once per day; repeated evaluations on the same day do not produce a second daily reminder. | REMIND-01, ACCESS-08 |

The specification establishes the start point and daily cadence. It does not establish additional completion, overdue, or timezone policies; these rows do not introduce them.

## 11. Search, indexing, and agent context

Source: E-C, Search and organizational memory, amended by independent meeting/task visibility and access to every chunk of a visible task.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| SEARCH-01 | Compute per-chunk term frequencies at ingestion | Given a defined chunk and token fixture, indexing records its expected term frequencies. | TASK-06 |
| SEARCH-02 | Maintain collection-level document frequencies | Ingesting defined chunks updates document-frequency statistics across the chosen search collection according to how many chunks contain each term. | SEARCH-01 |
| SEARCH-03 | Obtain and store chunk embeddings with pgvector | Ingestion invokes the embedding substitute for each chunk and stores its returned vector through the pgvector persistence boundary, linked to that chunk. | TASK-06 |
| SEARCH-04 | Index task records and meeting schedules for semantic retrieval | Task current-state/overview content and meeting schedule content receive searchable embeddings and retain their task or meeting identifiers. | TASK-01, MEET-04, MEET-06, SEARCH-03 |
| SEARCH-05 | Hard-filter by organization, current role, and the appropriate record visibility | Before scoring, full-meeting candidates use meeting visibility, while task records and task-summary chunks use task visibility. A permitted task chunk is not excluded solely because its source meeting is executive-only; unrelated restricted content and other organizations' records are excluded. Relevance scores cannot bypass these checks. | ACCESS-24, SEARCH-04 |
| SEARCH-06 | Combine semantic retrieval, BM25, and metadata scoring | Given controlled semantic, keyword, and metadata scores, retrieval uses all three components to rank permitted candidates. The feature does not prescribe unagreed weights or thresholds. | SEARCH-01, SEARCH-02, SEARCH-03, SEARCH-05 |
| SEARCH-07 | Use personnel, task, department, and time metadata | A query fixture referring to a person, task, department, or time can match and score records using the corresponding stored metadata, including a meeting with unavailable source content. | SEARCH-06, SOURCE-03 |
| SEARCH-08 | Retrieve full permitted task history, its chunks, and current task information | A permitted task query can retrieve all linked task-specific summary chunks and task history, current state, and overview, plus visible meeting schedules. Allowed task chunks from executive-only meetings are included; those meetings' full content and unrelated chunks remain excluded. | TASK-06, SEARCH-04, SEARCH-05, ACCESS-09, ACCESS-10 |
| SEARCH-09 | Build LLM context using current-access retrieval and agent history | Context combines the prompt, permitted records and metadata, and usable agent conversation history. Current-role checks prevent executive-only source information from being reused as context after demotion, while chunks of everyone-visible tasks remain usable even when their source meetings are restricted. | SEARCH-08, APP-04, ACCESS-21 |
| SEARCH-10 | Return no summary content before summaries exist | With no stored meeting summaries, summary retrieval returns an empty result rather than assuming or fabricating existing organizational memory. | SEARCH-05 |

## 12. Google Calendar availability and heat map

Source: E-C, Availability heat map and Google Calendar, amended to remove the department-leader authorization role. Department and member filters remain available as metadata filters.

| ID | Feature | Unit-test pass condition | Dependencies |
| --- | --- | --- | --- |
| AVAIL-01 | Connect Google Calendar through member authorization | A member's successful Google Calendar authorization is retained for backend schedule synchronization. | ORG-01 |
| AVAIL-02 | Synchronize schedules daily at midnight | A controlled scheduler reaching the daily midnight trigger calls the Google Calendar substitute and updates participating members' stored schedules. | AVAIL-01 |
| AVAIL-03 | Refresh schedules manually | Selecting the update action triggers backend retrieval of the latest Google Calendar schedule data and replaces the displayed synchronization result with that data. | AVAIL-01 |
| AVAIL-04 | Build a heat map from synchronized schedules | A defined schedule fixture produces the expected availability display data on the separate heat-map page. | AVAIL-02, AVAIL-03 |
| AVAIL-05 | Filter the heat map by departments and selected members | Department and individual filters return the matching eligible schedule set without expanding the viewer's allowed scope. | AVAIL-04, AVAIL-06 |
| AVAIL-06 | Restrict availability viewing to executives | Executives can view participating members throughout their organization; ordinary members cannot access the heat-map page or its schedule data. Department membership does not grant heat-map access. | ORG-08, ORG-09 |
| AVAIL-07 | Exclude members who opt out | A member can turn availability sharing off at any time. Their schedule is excluded from subsequent heat-map results, including executive views. | AVAIL-04, AVAIL-06 |

## 13. Explicit exclusion checks

These checks preserve applicable exclusions from E-C and record the additional options retired by the latest authorization decisions. Superseded tests of individual grants, blocks, department-leader authority, and shared records have been replaced. They reference feature tests rather than adding duplicate implementation features.

| ID | Ruled-out behavior | Required negative assertion | Related features |
| --- | --- | --- | --- |
| EX-01 | Other meeting platforms, external communication integrations, and external chat history | The current design does not ingest non-Zoom platform meetings, implement GroupMe or Discord integration, or add external chat histories to agent context. Supported manual minutes/transcript uploads remain available. | ZOOM-02, SOURCE-02, SOURCE-04, APP-04, SEARCH-09 |
| EX-02 | Inferring organization routing from Zoom account or memberships | A notification does not create organization associations from the connected user's memberships; only explicit meeting associations route content. | ZOOM-03 |
| EX-03 | Treating a meeting link as transcript authorization | A link alone does not enable transcript retrieval without the required Zoom authorization. | MEET-07, MEET-09 |
| EX-04 | Giving a later automated Zoom transcript precedence over an upload | A stored uploaded transcript is not overwritten or reprocessed by a later automated duplicate for the same meeting UUID. | ZOOM-06 |
| EX-05 | Treating retrieval errors as substantive meeting content | A source-error entry produces no substantive summary or extracted task from its error message. | SOURCE-10 |
| EX-06 | Using approval to bypass permissions | Approved agent creation/cancellation or another confirmed action cannot proceed when the actor lacks the required permission. | MEET-10, MEET-12, ACCESS-11, ACCESS-17 |
| EX-07 | Implementing the earlier Everyone / Department / None scheme | The three-level scheme is ruled out. Each meeting and task instead has executive-only or everyone-in-the-organization visibility evaluated against the member's executive or ordinary role. | ACCESS-03, ACCESS-04, ACCESS-05 |
| EX-08 | Restricting task history by access-start date | Historical access windows are not implemented. Current task visibility permits all task versions to a permitted viewer. | ACCESS-10 |
| EX-09 | Group, individual, or department grants and explicit blocks | The previous grants-and-blocks system will not be implemented. Private group membership, meeting people, and department metadata do not grant or block content access. | ACCESS-05, ACCESS-06, GROUP-03 |
| EX-10 | Automatically coupling meeting and task visibility | A source meeting's visibility change will not automatically change a task's independent visibility or remove access to its otherwise permitted task chunks. | ACCESS-18, ACCESS-20 |
| EX-11 | Automatically expanding task access through later meeting mentions | Automatic union of meeting grants into task access is no longer considered. Mentioning an existing task in another meeting does not change its visibility. | ACCESS-18 |
| EX-12 | Department-based assignment cleanup | Removing assignments solely because department membership changes is ruled out. Department metadata is not an access rule; executive demotion, restrictive task-visibility changes, and organization departure have their separately specified cleanup behavior. | ACCESS-06, ACCESS-14, ACCESS-22 |
| EX-13 | Coupling assignment removal to visibility changes or restoring assignments automatically | Removing an assignee will not change task visibility. Reopening task visibility or reappointing an executive will not restore removed assignments automatically. | ACCESS-15, ACCESS-16 |
| EX-14 | Assigning ordinary members to executive-only tasks | Assignment cannot bypass executive-only visibility or silently make the task public to its organization. The task must first be explicitly made everyone-visible by an executive. | ACCESS-11, ACCESS-17 |
| EX-15 | Removing another organization's membership or assignments on departure | Leaving A will not remove membership, role, or assignments in B. | ACCESS-22 |
| EX-16 | Meetings or tasks shared between organizations | A meeting or task associated with multiple organizations, including one shared task state or assignee list across organizations, will not be implemented. Each record has exactly one owning organization. | ACCESS-01, MEET-02, SCOPE-01 |
| EX-17 | Department-leader content roles and subordinate department access management | Department-leader authorization is no longer considered. Only executives can change visibility; ordinary members have no department-based content-management privilege. | ACCESS-05, ACCESS-06, ACCESS-11, AVAIL-06 |
| EX-18 | Exposing a full restricted meeting through task access | Task access will not expose the restricted source meeting's full transcript, full summary, or unrelated chunks. Only the permitted task's related chunks are accessible through that task. | ACCESS-09, ACCESS-20 |
| EX-19 | Chunks containing multiple tasks | Multi-task chunks are ruled out. Each stored chunk relates to exactly one task; unrelated confidential content is outside the chunk model. | ACCESS-19, TASK-06 |
| EX-20 | Retaining ordinary assignments after restrictive task changes or demotion | Ordinary assignees will not remain assigned to executive-only tasks. Restricting a task removes ordinary assignees automatically, and demotion removes the demoted member's executive-only task assignments. | ACCESS-14, ORG-11 |
| EX-21 | Ordinary members changing visibility | A creator or assignee who is not an executive will not be allowed to change meeting or task visibility. | ACCESS-11 |

## 14. MVP capability coverage

| Success criterion from E-C | Feature coverage |
| --- | --- |
| Mobile access to backend AI, streamed answers, and organizational records | APP-01 through APP-06 |
| Registered Zoom content or uploaded minutes/transcripts become structured summaries and correctly linked tasks | MEET-06 through MEET-09; ZOOM-01 through ZOOM-06; SOURCE-02, SOURCE-04 through SOURCE-07; TASK-03 through TASK-06 |
| Retrieve decisions, ownership, current status, overview, and full permitted task history | ACCESS-09, ACCESS-10; TASK-01, TASK-06, TASK-07; SEARCH-01 through SEARCH-10 |
| Automatic clear assignments and updates; unresolved cases and errors reported | TASK-05, TASK-11 through TASK-14; SOURCE-03, SOURCE-08 through SOURCE-10 |
| Ignore automated duplicates and retain task revisions for undo | ZOOM-05, ZOOM-06; TASK-07, TASK-09 |
| Manage meetings and tasks within authority, with approval for agent Zoom actions | ACCESS-11 through ACCESS-18, ACCESS-23; MEET-01 through MEET-12; TASK-02, TASK-08, TASK-10 |
| Due-date reminders and availability-assisted scheduling | REMIND-01, REMIND-02; AVAIL-01 through AVAIL-07 |
| Correct direct-view and agent-retrieval permissions under current roles | ORG-01 through ORG-13; ACCESS-01 through ACCESS-24; SEARCH-05, SEARCH-08, SEARCH-09 |
| One organization per record, isolated task matching, and retained tracking history | ACCESS-01, ACCESS-22, ACCESS-23; SCOPE-01 through SCOPE-03 |
| Task-specific chunks accessible independently of restricted source meetings | ACCESS-08 through ACCESS-10, ACCESS-18 through ACCESS-20; TASK-06; SEARCH-05, SEARCH-08, SEARCH-09 |
| Automatic assignment cleanup when tasks become executive-only or executives are demoted | ACCESS-14, ACCESS-16, ACCESS-17; ORG-10, ORG-11 |
| Protected private groups, restricted full meeting content, and availability opt-outs | GROUP-02, GROUP-03; ACCESS-09, ACCESS-24; SEARCH-05, SEARCH-09; AVAIL-06, AVAIL-07 |
