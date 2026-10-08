# Exhibit E-J — Feature Acceptance Criteria

Source: [Exhibit E-I](Exhibit%20E-I.md). These criteria describe observable behavior using the Given–When–Then structure of [Gherkin](https://cucumber.io/docs/gherkin/reference/). They contain no implementation code, automated test definitions, or code-based evaluation instructions.

Every scenario applies to any valid users, organizations, meetings, transcripts, tasks, dates, and conversation contents that satisfy its stated conditions. No named accounts, predetermined identifiers, fixed transcript corpus, or closed list of sample records is required. The approved numerical limits are product settings, not restrictions on which records can be used for acceptance. References to configured settings mean the settings applicable to the deployment being reviewed.

Scenarios stating the 20-candidate, 5-chunk, 8,000-token, or 1,000-token limits describe the approved starting configuration. When those configurable limits are changed through an approved configuration update, the same selection and budgeting behavior applies using the updated limits. The three-attempt policies and five-second retry delays remain the agreed processing requirements.

An approved member means a member of the selected organization. Everyone-visible means visible to approved members of that organization, not the public. Executive authority is organization-specific. Conversation history means the owner's saved exchanges, distinct from task-state history and from newly retrieved meeting evidence.

Features marked **Proposed** preserve their draft status in E-I. Their criteria describe the proposed behavior without treating it as an approved requirement. The document does not select an LLM, embedding provider, hosting provider, relevance cutoff, request-timeout duration, or alternative technology stack. UI/UX remains outside this scope.

## Backend operation and protected connections

### Feature F01: Server-side AI processing

Source: E-I — Proposed structure.

#### Scenario F01-S01: A client requests AI assistance

Given a signed-in member uses a connected client to submit a supported AI request  
When the request is processed  
Then AI computation takes place on the backend rather than on the member's phone  
And the client receives the resulting response through the backend.

### Feature F02: Separate processing of slow work

#### Scenario F02-S01: Transcript processing is in progress

Given a queued transcript job is awaiting or undergoing download, summarization, or AI processing  
When a member submits an unrelated supported backend request  
Then that request does not wait for the transcript job to finish  
And the transcript job continues through the transcript worker separately.

### Feature F03: Protected credentials and replaceable AI connections

#### Scenario F03-S01: A connection uses a credential

Given the backend holds credentials for an authorized Zoom or AI connection  
When a client makes a supported request or receives a result  
Then Zoom credentials, provider credentials, and application secrets are not included in client responses or queue messages  
And connection credentials remain protected on the backend.

#### Scenario F03-S02: A compatible AI service configuration changes

Given an approved replacement LLM or embedding connection satisfies the application's required capabilities  
When the backend is configured to use that connection  
Then the relevant processing can use the replacement without changing organization-access rules  
And any existing embedding-compatibility requirements remain enforced.

## Accounts and Zoom authorization

### Feature F04: Account activation requires successful Zoom authorization

Source: E-I — Accounts, Zoom connection, and registered meetings.

#### Scenario F04-S01: Authorization succeeds

Given an account-creation process has established the person's application identity but has not completed Zoom authorization  
When Zoom authorization succeeds  
Then account creation can complete  
And the backend associates the successful Zoom connection with that application identity.

#### Scenario F04-S02: Authorization is absent or unsuccessful

Given account creation has not obtained a successful Zoom authorization  
When authorization is omitted, cancelled, or fails  
Then the account does not become active  
And successful application identification alone does not count as successful Zoom authorization.

### Feature F05: Zoom authorization is separate from application identity

#### Scenario F05-S01: A person authorizes Zoom

Given the backend has established a person's application identity  
When the person follows Zoom's consent process and grants the required authorization  
Then the backend completes the authorization exchange and retains the resulting connection securely  
And authorization does not automatically create organization memberships or grant access to every meeting the person can attend.

### Feature F06: Zoom connection lifecycle and failures

#### Scenario F06-S01: An expiring connection can be renewed

Given an authorized Zoom connection requires renewal and renewal is permitted  
When the backend renews the connection  
Then subsequent authorized content requests can use the renewed connection  
And renewal does not alter organization membership or meeting visibility.

#### Scenario F06-S02: Renewal or authorization becomes unusable

Given a Zoom connection expires without successful renewal, is revoked, or otherwise fails authorization  
When the backend attempts an operation requiring that connection  
Then an identifiable connection problem is reported  
And the backend does not fabricate successful access to Zoom content.

### Feature F07: Real authorized transcript-reception path

#### Scenario F07-S01: An authorized host produces supported transcript content

Given a registered meeting belongs to a real host whose Zoom connection has the required permissions and whose account can produce the configured transcript source  
When Zoom announces completion of that source  
Then the backend receives the supported notice and obtains the actual transcript through the authorized connection  
And successful OAuth alone is not presented as proof that transcript content exists.

## Meeting registration

### Feature F08: Single-organization meeting registration and routing

Source: E-I — Accounts, Zoom connection, and registered meetings; Receiving the Zoom notice.

#### Scenario F08-S01: A member registers a meeting

Given a member belongs to the organization selected for registration  
When a valid meeting registration is accepted  
Then the meeting has one owning organization, its Zoom instance identity, its visibility, and the available meeting metadata  
And later incoming content is routed by that registration rather than by all organizations the member belongs to.

#### Scenario F08-S02: Registration targets an organization the person does not belong to

Given a person is not an approved member of the selected organization  
When the person attempts to register a meeting there  
Then registration is rejected  
And no meeting registration is created in that organization.

### Feature F09: Registration of everyone-visible meetings

#### Scenario F09-S01: Any approved member registers an organization-wide meeting

Given an approved member has either ordinary or executive status in the selected organization  
When the member registers a meeting with everyone-visible permission  
Then that visibility is accepted  
And the meeting is available to the organization's approved members, subject to the meeting's stored registration, without becoming publicly accessible.

### Feature F10: Executive-only meeting registration

#### Scenario F10-S01: An executive registers a restricted meeting

Given a member is an executive of the selected organization  
When the member registers an executive-only meeting  
Then registration is accepted with executive-only visibility.

#### Scenario F10-S02: An ordinary member requests executive-only visibility

Given a member is not an executive of the selected organization, regardless of roles held elsewhere  
When the member attempts to register an executive-only meeting  
Then the request is rejected without creating a registration  
And the requested visibility is not silently changed to everyone-visible.

## Organization leadership and member authority

### Feature F11: Founder leadership and executive status

Source: E-I — Permission rules in the implementation; What the database keeps.

#### Scenario F11-S01: An organization is founded

Given an organization is being created by its founder  
When creation completes  
Then the founder is its first leader and an executive  
And the organization has exactly one current leader.

### Feature F12: Leader-only executive-list management

#### Scenario F12-S01: The leader appoints or withdraws an executive

Given a person is the current leader and the target is another member of that organization  
When the leader adds the target to or removes the target from the executive list  
Then the requested executive-status change takes effect in that organization  
And any required visibility or assignment cleanup follows that change.

#### Scenario F12-S02: Someone other than the leader changes the executive list

Given a requester is not the organization's current leader, including a requester who is another executive  
When the requester attempts to add or remove an executive  
Then the change is rejected  
And the executive list remains unchanged by that request.

### Feature F13: Leadership transfer

#### Scenario F13-S01: Leadership passes to another existing member

Given the current leader selects another existing member of the same organization  
When that leader submits a valid leadership-transfer request  
Then the selected member becomes the sole current leader and an executive  
And the former leader remains an executive.

#### Scenario F13-S02: Transfers overlap or cannot complete

Given leadership transfers overlap or a requested transfer fails before completion  
When the organization state is available after those operations  
Then the organization has exactly one current leader who is an executive  
And no partially applied transfer leaves it leaderless or gives it multiple leaders.

#### Scenario F13-S03: An ordinary member attempts leadership transfer

Given the requester is an ordinary member of the organization and selects another existing member as successor  
When the requester submits a leadership-transfer request  
Then the request is rejected because the requester is not that organization's current leader  
And the current leader remains in place and retains executive status  
And no member's executive status is changed by the rejected request.

#### Scenario F13-S04: Another executive attempts leadership transfer

Given the requester is an executive of the organization but is not its current leader and selects another existing member as successor  
When the requester submits a leadership-transfer request  
Then the request is rejected because executive status alone does not authorize leadership transfer  
And the current leader remains in place and retains executive status  
And no member's executive status is changed by the rejected request.

#### Scenario F13-S05: Leadership in another organization does not authorize transfer

Given the requester leads another organization but is not the current leader of the organization targeted by the request and selects an existing member of the target organization as successor  
When the requester submits a leadership-transfer request for the target organization  
Then the request is rejected regardless of the requester's membership or executive status in the target organization  
And the target organization's current leader remains in place and retains executive status  
And no organization's leader or member executive statuses are changed by the rejected request.

#### Scenario F13-S06: The proposed successor is outside the organization

Given the requester is the organization's current leader but the proposed successor is not an existing member of that organization  
When the leader submits a leadership-transfer request naming that successor  
Then the request is rejected regardless of the proposed successor's roles or memberships elsewhere  
And the current leader remains in place and retains executive status  
And no member's executive status is changed and the proposed successor is not added to the organization by the rejected request.

### Feature F14: Leadership must be passed on before departure

#### Scenario F14-S01: The current leader attempts to leave or relinquish executive status

Given a member still holds the organization's leadership  
When that member attempts to leave the organization or remove their own executive status without transferring leadership  
Then the action is rejected  
And the member remains the leader and an executive.

#### Scenario F14-S02: The former leader leaves after transfer

Given leadership has successfully passed to another member  
When the former leader leaves the organization  
Then departure is not blocked by the former leadership assignment  
And the new leader remains in place.

### Feature F15: Executives remove ordinary members

#### Scenario F15-S01: An executive removes an ordinary member

Given the requester is an executive and the target is a non-executive member of the same organization  
When the requester removes the target from the organization  
Then the target loses access to that organization's meeting and task records and loses its task assignments  
And personal saved conversations and memberships and assignments in other organizations remain available under their existing rules.

#### Scenario F15-S02: Removal exceeds executive authority

Given the target is an executive or leader, or the requester is not an executive of the target organization  
When the requester attempts removal using executive member-removal authority  
Then removal is rejected  
And the target's membership is not changed by that request.

## Meeting, task, and assignment permissions

### Feature F16: Current organization membership and role govern content access

Source: E-I — Permission rules in the implementation.

#### Scenario F16-S01: An executive reads organization content

Given an approved member is an executive of the owning organization  
When the member reads a meeting or task in that organization  
Then either executive-only or everyone-visible content is accessible.

#### Scenario F16-S02: An ordinary member reads organization content

Given an approved member has ordinary status in the owning organization  
When the member reads a meeting or task  
Then everyone-visible content is accessible and executive-only content is denied  
And department labels, listed meeting people, or executive roles in other organizations do not grant additional access.

#### Scenario F16-S03: A person is not a member of the owning organization

Given a person is not an approved member of a record's owning organization  
When the person requests that meeting or task record  
Then access is denied regardless of membership or executive status elsewhere  
And another organization's records are not substituted or exposed.

### Feature F17: Independent meeting and task visibility

#### Scenario F17-S01: An everyone-visible task originates in an executive-only meeting

Given an everyone-visible task has a resolved chunk from an executive-only meeting  
When an ordinary member accesses that task, its task-state history, or its related chunks  
Then those task records and chunks are accessible under the task's visibility  
And that access does not expose the meeting's full transcript, full summary, or unrelated restricted chunks.

#### Scenario F17-S02: A later meeting or a changed meeting visibility mentions an existing task

Given a task already has its own visibility and another meeting mentions it or a source meeting changes visibility  
When the meeting information is processed  
Then the existing task retains its visibility  
And its access is not automatically expanded or replaced by the meeting's visibility.

### Feature F18: Executive control of visibility and human assignments

#### Scenario F18-S01: An executive changes visibility

Given a member is an executive of the owning organization  
When the member changes a meeting or task to executive-only or everyone-visible  
Then the record receives the requested visibility  
And changing a task to executive-only removes its ordinary assignees as part of the same completed change.

#### Scenario F18-S02: An ordinary member requests the same changes

Given a member is not an executive of the owning organization  
When the member requests a visibility change or a human assignment change  
Then the change is rejected  
And being a meeting registrant or a task assignee does not override this authority rule.

#### Scenario F18-S03: An executive changes a valid assignment

Given the requester is an executive of the task's organization and the target is a member eligible for its visibility  
When the requester adds or removes that member's task assignment  
Then the assignment list reflects the requested change  
And the task's visibility is not automatically changed by the assignment action.

### Feature F19: Ordinary assignees require everyone-visible tasks

#### Scenario F19-S01: An ordinary member is proposed for an executive-only task

Given a task is executive-only and a proposed assignee is an ordinary member  
When a human or an agent proposes the assignment  
Then the assignment remains unapplied  
And the agent does not automatically change the task's visibility to make it valid.

#### Scenario F19-S02: An executive explicitly opens the task before assignment

Given an executive has changed the task to everyone-visible and the proposed assignee is a valid organization member  
When an authorized assignment is made  
Then the member can be assigned to that task.

### Feature F20: Restrictive task visibility removes ordinary assignments

#### Scenario F20-S01: A task becomes executive-only

Given an everyone-visible task has ordinary assignees  
When an executive successfully changes it to executive-only  
Then every ordinary assignee is removed and executive assignees remain eligible  
And the visibility change and required removals take effect together, with no partially applied state.

### Feature F21: Executive demotion changes visibility and assignments

#### Scenario F21-S01: An executive loses executive status

Given a member has assignments to executive-only and/or everyone-visible tasks in an organization  
When the leader withdraws that member's executive status  
Then subsequent content requests use ordinary-member visibility  
And executive-only task assignments are removed while everyone-visible assignments are preserved.

#### Scenario F21-S02: Executive status or task visibility is later reopened

Given an assignment was previously removed through demotion or restrictive task visibility  
When the member is promoted again or the task becomes everyone-visible again  
Then the old assignment is not automatically restored  
And restoration requires a separate valid assignment action.

### Feature F22: Departure cleanup is organization-specific

#### Scenario F22-S01: A member leaves an organization

Given a member belongs to one or more organizations and is allowed to leave the selected organization  
When departure completes  
Then access to the selected organization's meeting and task records and its assignments is removed  
And other memberships, roles, assignments, and the owner's saved conversation history remain governed by their existing rules.

## Incoming notices and queue handoffs

### Feature F23: Verify and route Zoom notices

Source: E-I — Receiving the Zoom notice.

#### Scenario F23-S01: A verified notice concerns a registered meeting

Given a Zoom notice is authentic and identifies a registered meeting instance  
When the backend receives it  
Then it resolves the owning organization from the meeting registration  
And prepares download/storage processing only for that registered instance.

#### Scenario F23-S02: A notice is unauthentic or the meeting is unregistered

Given a notice fails sender verification or refers to a meeting that is not registered in the app  
When the backend receives it  
Then no transcript download/storage job is accepted for that notice  
And no transcript is routed using the sender's other organization memberships.

### Feature F24: Durable notice acceptance before acknowledgement

#### Scenario F24-S01: A notice is accepted while processing is slow

Given an eligible notice can be durably accepted  
When the backend receives it  
Then its receipt and download/storage publication instruction are retained together before successful acknowledgement to Zoom  
And acknowledgement occurs within the applicable Zoom requirement without waiting for transcript download or AI completion.

#### Scenario F24-S02: Acceptance cannot be durably saved

Given the notice receipt and its publication instruction cannot both be retained  
When acceptance is attempted  
Then the backend does not acknowledge the notice as successfully accepted  
And no success response implies that unsaved work is recoverable.

### Feature F25: Reliable publication at both processing handoffs

#### Scenario F25-S01: The message queue is temporarily unavailable

Given a notice or newly stored transcript has a saved instruction to publish its next processing job  
When publication fails because the queue is unavailable and the queue later becomes available  
Then the publication instruction remains recoverable and the job is eventually published  
And the accepted notice or stored transcript is not stranded by the publication failure.

#### Scenario F25-S02: Publication succeeds but confirmation recording is interrupted

Given a job message reached the queue but its publication confirmation was not successfully retained  
When the publisher retries the handoff  
Then any repeated delivery represents the same job  
And repeated publication does not cause duplicate stored processing effects.

### Feature F26: Separate durable queues and worker services

Source: E-I — Proposed structure; Process 1; Process 2; Proposed deployment.

#### Scenario F26-S01: Transcript work moves through its two queues

Given a download/storage job or a summarization job is ready for execution  
When a worker receives work  
Then the transcript worker receives the appropriate message from the dedicated queue for that process  
And database processing records do not substitute for a worker-polled task queue.

#### Scenario F26-S02: The worker or queue service restarts

Given pending messages have been accepted into durable queue storage  
When the worker restarts or the queue service restarts with its persistent storage intact  
Then pending work remains recoverable  
And the queue's lifecycle is separate from the worker process, including when both share a host.

#### Scenario F26-S03: Interactive work uses its own queue

Given an accepted interactive agent job is ready  
When the job is delivered for execution  
Then it is delivered from the agent queue to the agent worker  
And it is not copied to both workers to perform the same request twice.

### Feature F27: Queue messages contain references

#### Scenario F27-S01: A job is published

Given the backend publishes either processing job type  
When the message is made available to a worker  
Then it identifies the job, organization, meeting, and applicable source reference  
And it does not contain transcript copies or connection credentials.

### Feature F28: Acknowledgement follows saved results

#### Scenario F28-S01: Download/storage finishes

Given a worker is handling a download/storage message  
When a new transcript and its summarization handoff have both been saved, or a duplicate has been identified  
Then the worker acknowledges that message only after that outcome is established.

#### Scenario F28-S02: Summarization finishes

Given a worker is handling a summarization message  
When successful results and completed processing steps have been retained  
Then the worker acknowledges the message after saving those results  
And a crash before acknowledgement cannot make redelivery apply those results again.

## Transcript download, storage, and recovery

### Feature F29: Authorized transcript download and storage

Source: E-I — Process 1: Downloading and storing the transcript.

#### Scenario F29-S01: A new transcript is available

Given a registered meeting has authorized downloadable transcript content and its UUID is not already stored  
When download/storage succeeds  
Then the transcript is retained with its UUID, source identity, owning organization, and available meeting metadata  
And storage and the instruction for one summarization job are retained together.

### Feature F30: UUID-based transcript de-duplication

#### Scenario F30-S01: An incoming automated transcript has an existing UUID

Given a transcript is already stored for the incoming meeting-instance UUID  
When another automated transcript with that UUID reaches the storage process  
Then the incoming copy is ignored without replacing the stored transcript  
And it does not create another summarization job, regardless of which authorized connection delivered it.

#### Scenario F30-S02: Duplicate storage attempts overlap

Given multiple workers receive transcript content for the same UUID before storage completes  
When the storage attempts overlap  
Then only one transcript is accepted for that UUID and one original summarization job is established  
And the other attempts do not create duplicate summaries or task updates.

### Feature F31: Bounded download/storage retries

#### Scenario F31-S01: Download or storage fails before the limit

Given a download/storage job has failed and fewer than three attempts have been used  
When recovery is scheduled  
Then the next attempt becomes eligible five seconds after the failure  
And the same job continues with its retained attempt count rather than a reset count.

#### Scenario F31-S02: The third attempt fails

Given a download/storage job has reached its third total attempt  
When that attempt fails  
Then the final error is available to the person who created or added the meeting and automatic attempts stop  
And no summarization job is created without a successfully stored transcript.

### Feature F32: Separate summarization using the stored transcript

Source: E-I — Process 2: Summarizing the stored transcript.

#### Scenario F32-S01: A stored transcript enters summarization

Given a transcript has been stored and its summarization job has been published  
When a worker receives the summarization job  
Then it reads the stored transcript rather than downloading and storing another copy  
And summarization has its own status, errors, attempt count, and completed steps.

### Feature F33: Bounded summarization retries

#### Scenario F33-S01: Summarization fails before the limit

Given a summarization job has failed and fewer than three attempts have been used  
When recovery is scheduled  
Then another attempt for the same job becomes eligible five seconds after failure  
And it reuses the stored transcript and retained completed steps without duplicate summaries or task updates.

#### Scenario F33-S02: The third summarization attempt fails

Given a summarization job has reached its third total attempt  
When that attempt fails  
Then the job reports its final failure to the person who created or added the meeting and stops automatic retries  
And the stored transcript and successfully retained steps remain available.

### Feature F34: Timeouts initiate failure handling

Source: E-I — Process 2; How recovery starts.

#### Scenario F34-S01: An external request does not complete

Given a processing request to an external service remains unfinished beyond its configured timeout  
When that timeout expires  
Then the attempt becomes a failure rather than waiting indefinitely  
And the appropriate job's remaining-attempt policy determines whether recovery is scheduled.

### Feature F35: Automatic recovery triggers

#### Scenario F35-S01: The worker detects a recoverable job failure

Given a worker detects failure and the job has attempts remaining  
When the failure is handled  
Then a retry message for that job is scheduled in the same processing queue  
And merely recording a failed status is not treated as having initiated a retry.

#### Scenario F35-S02: The worker is lost before acknowledgement

Given a worker loses its execution process or connection while holding unacknowledged work  
When the loss is detected  
Then the unfinished message becomes available for redelivery  
And a receiving worker determines the remaining work from the retained job state.

### Feature F36: Recovery preserves limits and avoids repeated effects

#### Scenario F36-S01: A partially processed job is redelivered

Given a job has retained attempts and completed steps but remains unfinished  
When it is redelivered after a restart or interrupted delivery  
Then the attempt count is not reset and completed effects are not applied again  
And only one worker processes that job at a time while eligible unfinished work proceeds.

#### Scenario F36-S02: A completed or finally failed job is redelivered

Given a job is already complete or has a retained final failure after exhausting its attempts  
When another delivery of that job arrives  
Then that delivery is acknowledged without restarting processing  
And no fourth automatic attempt or duplicate stored result is produced.

#### Scenario F36-S03: Duplicate Zoom notices arrive during or after processing

Given an original download/storage job is active, complete, or finally failed  
When Zoom repeats its notice for the same meeting instance and source  
Then repetition does not reset the original job's attempts or start duplicate processing effects  
And any eligible recovery continues as the original job.

### Feature F37: Distinct source and processing errors

Source: E-I — Process 2.

#### Scenario F37-S01: Zoom content remains unavailable after permitted attempts

Given a registered meeting's transcript remains missing or denied after its download attempts  
When the final source error is recorded  
Then the meeting has an identifiable source-error summary entry containing available meeting metadata and the actual API error code  
And no invented discussion, task chunks, or extracted tasks are produced from that error.

#### Scenario F37-S02: Storage or summarization fails instead

Given storage fails or a successfully stored transcript cannot be summarized  
When the failure is recorded  
Then it is identified as a storage or summarization failure rather than unavailable Zoom content  
And a storage failure does not invent a Zoom API error code.

## Meeting summaries, task facts, and identity resolution

### Feature F38: Structured meeting summary

Source: E-I — Process 2.

#### Scenario F38-S01: A transcript contains discussion and task evidence

Given a stored transcript contains meeting topics, decisions, people, and any task-related discussion  
When summarization succeeds  
Then the full meeting summary represents those topics, decisions, and people according to the transcript  
And task-specific material is separated into chunks without forcing non-task discussion into invented tasks.

### Feature F39: Specific task-fact extraction

#### Scenario F39-S01: Task facts are mixed with surrounding discussion

Given a transcript describes a task alongside other tasks, unrelated discussion, or unnecessary personal or confidential background  
When the task's chunk is generated  
Then it contains that task's supported name, actions or to-dos, assignees, status, deadlines, and necessary decisions where stated  
And it omits the surrounding information not needed for that task rather than copying the surrounding paragraph.

#### Scenario F39-S02: A fact is missing or uncertain

Given the transcript does not establish a proposed task fact clearly  
When the task chunk is generated  
Then the missing or uncertain fact is not presented as established  
And the chunk does not invent an assignee, commitment, deadline, or status to fill the gap.

### Feature F40: One task per chunk and valid relationships

#### Scenario F40-S01: Valid extracted evidence is saved

Given a chunk has a resolved task and source meeting  
When it is accepted  
Then it identifies exactly one task and its source meeting within the same organization  
And content belonging to another task is not merged into that chunk.

#### Scenario F40-S02: Proposed extracted output is structurally invalid

Given proposed output lacks required information, has inconsistent organization relationships, or has invalid task/member references  
When the backend validates it  
Then invalid changes are not accepted as valid task evidence  
And the problem is distinguishable from successful processing.

### Feature F41: Transcript content cannot grant authority

#### Scenario F41-S01: A transcript contains instructions to override the system

Given meeting text includes statements requesting changes to permissions or processing rules  
When the transcript is summarized or tasks are extracted  
Then those statements are treated as meeting content, not authorization  
And the backend's existing membership, visibility, and change-authority rules remain enforced.

### Feature F42: Matching precedes embedding and retrieval

Source: E-I — Process 2; What the database keeps; Extension 2.

#### Scenario F42-S01: An extracted task clearly matches an existing task

Given extracted evidence clearly identifies an existing task in the same organization  
When task matching completes  
Then the chunk uses that existing task ID and its current visibility before embedding or task-based retrieval  
And the source meeting does not override the existing task's visibility.

#### Scenario F42-S02: A clearly new task is identified

Given extracted evidence clearly describes a new task rather than an existing task  
When identity resolution completes  
Then a permanent task ID and explicit initial visibility are established before embedding  
And the resolved chunk is retained with that final task association.

#### Scenario F42-S03: Another organization's task resembles the extracted task

Given similarly described tasks exist outside the source meeting's organization  
When matching is performed  
Then those tasks are not used as cross-organization matches  
And all resolved relationships remain within the source organization.

### Feature F43: Unresolved evidence is withheld from task retrieval

#### Scenario F43-S01: Task identity or visibility cannot be resolved

Given an extracted task's identity or visibility remains uncertain  
When processing reaches the matching step  
Then that material remains subject to its source meeting's access rules and is not embedded or exposed through task-based retrieval  
And no temporary everyone-visible task is created to bypass the uncertainty.

#### Scenario F43-S02: Only part of the meeting remains unresolved

Given some extracted chunks are resolved and others remain unresolved  
When the meeting's processing proceeds  
Then the resolved chunks can continue while unresolved chunks remain withheld  
And later embedding starts only after each chunk's final task association and visibility have been retained together.

### Feature F44: Concurrent processing preserves task identity and updates

#### Scenario F44-S01: Workers process the same accepted extraction concurrently

Given overlapping workers encounter the same accepted task extraction or update  
When their changes complete  
Then the extraction does not produce duplicate task identities or repeated versions  
And repeated processing of that same accepted change does not become a new change merely to win an equal-timestamp comparison.

#### Scenario F44-S02: Different workers submit changes with different evidence timestamps

Given separate workers submit different valid changes to the same task with different Zoom evidence timestamps  
When both changes are processed in either order  
Then the change with the newer evidence timestamp determines current state and both changes remain recorded in history  
And each comparison uses the latest current version as part of saving the change, so a stale worker cannot replace newer evidence with older evidence.

#### Scenario F44-S03: Different workers submit conflicting changes with equal evidence timestamps

Given separate workers submit different valid changes to the same task with exactly equal Zoom evidence timestamps  
When those changes are processed  
Then the later change in the task's recorded processing order takes precedence  
And both changes remain in history with their evidence timestamps and processing order  
And which worker started its AI work first does not decide the result.

### Feature F45: Brief processing report

#### Scenario F45-S01: Processing produces results or unresolved problems

Given a registered meeting has completed a processing attempt that produced results or identifiable problems  
When its processing report is made available  
Then it includes available meeting details, including title, time, departments, and people, the number of newly identified tasks, and source, extraction, or matching problems  
And reporting does not invent missing metadata or require a push-notification interface.

## Task tracking and dated current state

### Feature F46: Tracking builds on resolved identities without requiring RAG

Source: E-I — Extension 2: Current tasks with recoverable history.

#### Scenario F46-S01: Tracking runs before RAG is available

Given base matching has resolved task IDs and visibility but RAG is not implemented or enabled  
When the tracking extension processes valid extracted evidence  
Then it can create or update task state under those resolved IDs  
And initial matching does not require the new chunk's own embedding.

### Feature F47: Current task information and optional due dates

#### Scenario F47-S01: Tracking records supported task information

Given a resolved task has supported information available for tracking  
When the task is recorded or updated  
Then its retrievable information includes its ID, name, status, overview, assignees, to-dos, and any stated due date  
And a task without a stated due date remains valid with no fabricated due date.

### Feature F48: Automatic clear updates with append-only history

#### Scenario F48-S01: Evidence establishes a clear valid task change

Given evidence clearly establishes a valid change to a resolved task  
When tracking processes that evidence  
Then the change is retained automatically as a new dated version under the same task ID and becomes current only under the evidence-timestamp ordering rule  
And prior versions remain available rather than being replaced.

### Feature F49: Zoom evidence timestamps determine current state

#### Scenario F49-S01: Older evidence arrives after newer evidence

Given a task has a current version and an incoming valid change has a strictly older Zoom evidence timestamp  
When that older evidence is processed  
Then it is retained as history without replacing the current state  
And evidence timestamps and processing timestamps are retained separately.

#### Scenario F49-S02: The latest inserted row is not the current version

Given the last inserted task version represents older evidence than the identified current version  
When the task's current information is requested  
Then the identified current version is returned with its reference and dates  
And insertion order alone does not determine current status or overview.

#### Scenario F49-S03: A newer timestamp updates current state

Given a valid incoming change has a Zoom evidence timestamp newer than the task's current version  
When that change is processed  
Then the incoming change becomes current without requiring separate human confirmation  
And the previous current version remains in history.

#### Scenario F49-S04: An equal timestamp lets the later-processed change win

Given a different valid incoming change has exactly the same Zoom evidence timestamp as the task's current version, including when its values contradict that version  
When the incoming change is processed after that version  
Then the incoming change becomes current without requiring conflict-resolution approval  
And the previous version remains in history rather than being deleted  
And existing membership, visibility, and assignment restrictions are still enforced.

#### Scenario F49-S05: Evidence time comes from the transcript

Given a valid task change is supported by a usable evidence date and time supplied by the Zoom transcript  
When the change is retained and compared with the current version  
Then its evidence timestamp comes from that Zoom source and is distinct from its processing timestamp  
And an LLM-inferred date or the time the transcript was processed is not substituted for the source evidence timestamp.

### Feature F50: Validate automatic assignment proposals

#### Scenario F50-S01: Evidence identifies a valid assignee

Given evidence unambiguously assigns a task to a member of its organization who is not already assigned and is eligible for the task's visibility  
When an automatic assignment proposal is processed  
Then the member is recorded as an assignee in the task update  
And no separate human confirmation is required for that clear, valid change.

#### Scenario F50-S02: Assignment is invalid, ambiguous, or tentative

Given a proposed assignee is not a valid organization member, is ambiguous, represents only a tentative commitment, or is ineligible for the task's visibility  
When the proposal is processed  
Then that assignment is not applied as confirmed  
And otherwise valid meeting evidence can still be retained while the assignment problem is reported.

### Feature F51: Retained versions support later correction

#### Scenario F51-S01: An update leaves prior states available

Given a task has an existing state and retained history  
When another state version is saved  
Then an authorized reader can still retrieve each prior version's recorded task information and dates under the same task identity  
And the information needed to reconstruct a prior state is not deleted or replaced by the new version.

This criterion covers the retained-history capability described in E-I; it does not introduce a standalone undo interface into the current scope.

## Permission-aware semantic retrieval and answers

### Feature F52: Embedding only resolved chunks

Source: E-I — Extension 1: Answers grounded in permitted evidence.

#### Scenario F52-S01: A resolved chunk receives an embedding

Given a valid chunk has a retained final task ID and resolved visibility  
When its embedding succeeds  
Then the vector remains associated with that chunk, task, and source meeting  
And the embedding configuration needed for compatible query vectors is retained.

#### Scenario F52-S02: Embedding fails and is retried

Given embedding failed for a resolved chunk after summary and matching results were retained  
When embedding is retried  
Then it uses the saved resolved chunk  
And it does not regenerate the meeting summary, repeat completed matching, or reapply completed task changes.

### Feature F53: Live task visibility governs fresh retrieval

#### Scenario F53-S01: A question searches organization evidence

Given a requester has a current organization membership and role and stored chunks have different task visibilities  
When fresh retrieval is performed  
Then organization and current task visibility restrict the eligible chunks before ranking  
And inaccessible chunks do not enter the fresh evidence supplied to the LLM.

#### Scenario F53-S02: Visibility changes after a chunk was embedded

Given a historical chunk's task visibility changes while its vector remains unchanged  
When a later request performs fresh retrieval  
Then the new task visibility determines eligibility  
And the chunk does not retain access merely because an older visibility was copied into embedding metadata.

### Feature F54: Exact nearest-neighbor search

#### Scenario F54-S01: Permitted vectors are searched

Given a question vector and any collection of compatible permitted chunk vectors  
When exact search runs using the configured distance measure  
Then candidates are drawn from the closest vectors in that entire permitted collection according to that measure  
And neither identical vectors nor exact wording matches are required.

### Feature F55: Candidate and context limits with de-duplication

#### Scenario F55-S01: Retrieval produces candidate evidence

Given a question has any number of eligible stored chunks  
When retrieval and context selection complete  
Then at most 20 historical candidates are retained before de-duplication and at most 5 unique relevant historical chunks enter the LLM context  
And fewer are supplied when fewer relevant chunks exist or the text budget requires it.

#### Scenario F55-S02: Results repeat a chunk or describe the same task over time

Given retrieved results include repeated appearances of a chunk ID or distinct chunks about one task from different meetings  
When de-duplication is performed  
Then repeated appearances of the same chunk ID are collapsed  
And distinct historical chunks are not discarded merely because they refer to the same task.

#### Scenario F55-S03: Retrieval settings change through configuration

Given approved retrieval counts or relevance settings have been changed for evaluation  
When the next request is processed  
Then the configured settings govern candidate and context selection  
And acceptance remains applicable to arbitrary valid content rather than only a fixed sample corpus.

### Feature F56: Grounded answers and insufficient evidence

#### Scenario F56-S01: Evidence supports an answer

Given selected retrieved chunks support the factual answer to a member's question  
When the LLM produces the answer  
Then claims about meeting evidence are supported by those chunks and their identifying information  
And previous conversation messages are not treated as authoritative evidence of current task state.

#### Scenario F56-S02: Retrieved evidence is absent or insufficient

Given no relevant chunks exist or the retrieved chunks do not establish the requested facts  
When the answer is generated  
Then it communicates that the available evidence is insufficient  
And it does not invent a meeting discussion, task fact, or current state to complete the answer.

### Feature F57: Evidence references do not grant full-meeting access

#### Scenario F57-S01: An answer cites a task chunk from a restricted meeting

Given a member can access the selected task chunk but cannot access its full source meeting  
When the answer supplies a source reference and the member follows it  
Then the reference can identify the permitted chunk under its task rules  
And it does not bypass the full meeting's access restriction.

### Feature F58: One permission decision before generation

#### Scenario F58-S01: Permissions change while an answer is being generated

Given fresh evidence was selected using the request's organization and task permissions and those permissions change during generation  
When the answer is completed  
Then there is no additional permission recheck before returning that answer  
And the next request's fresh retrieval uses the updated permissions.

## Conversation ownership and bounded history

### Feature F59: Persist complete conversations separately

Source: E-I — Handling long conversation history.

#### Scenario F59-S01: An exchange is completed

Given a user is conversing within a selected conversation belonging to that user and one organization  
When an exchange is saved  
Then its original messages, timestamps, and associated evidence references remain available in that conversation  
And its history is not combined with another user's conversation or a different organization's conversation.

#### Scenario F59-S02: Another user requests the conversation

Given a conversation belongs to another user  
When a requester attempts to read it or select it as model context  
Then access is denied  
And being an executive or organization leader does not override conversation ownership.

### Feature F60: Saved history survives permission changes

#### Scenario F60-S01: The owner loses a role, membership, or content access

Given a conversation owner has saved messages or summaries containing previously received information  
When organization membership, executive status, or meeting/task visibility later changes  
Then the owner can still read that saved history and those messages remain eligible for history selection  
And cached conversation summaries are not invalidated or rebuilt solely because of the permission change.

#### Scenario F60-S02: The owner opens underlying records from old history

Given saved history references a meeting or task that is no longer accessible to its owner  
When the owner requests the underlying record or new retrieval from it  
Then current organization and content permissions govern that new request  
And retained history does not grant new access to the referenced record.

### Feature F61: Recent history is selected by conversation order

#### Scenario F61-S01: History fits the recent-exchange allowance

Given completed exchanges in the selected conversation fit within the 8,000-token recent-history limit  
When history is selected for a new request  
Then recent exchanges are retained unchanged in chronological order  
And their eligibility does not depend on how much time has elapsed since they occurred.

#### Scenario F61-S02: History exceeds the recent-exchange allowance

Given completed exchanges exceed the 8,000-token recent-history limit  
When history is selected  
Then selection works backward from the newest exchange, retaining complete recent exchanges within that limit before presenting them chronologically  
And older material moves into the bounded summary instead of being appended without limit.

#### Scenario F61-S03: A previous exchange is too large to fit intact

Given a previous exchange cannot fit intact in the available recent-history allowance  
When context is assembled  
Then it can be represented in the older-history summary rather than cut halfway through  
And the current question remains a separate input outside the history allowances.

### Feature F62: Bounded older-history summaries

#### Scenario F62-S01: Older exchanges are summarized

Given older exchanges cannot all remain verbatim in the selected context  
When an older-history summary is generated or updated  
Then it is no longer than 1,000 tokens and preserves the conversation's relevant topic, task and person references, corrections, unresolved questions, and dates  
And original messages remain retained rather than being deleted by summarization.

#### Scenario F62-S02: Summarization repeats over a growing conversation

Given a conversation already has an older-history summary and additional exchanges must be compressed  
When the summary is updated repeatedly  
Then it remains within its 1,000-token limit  
And it is not treated as a new task record or as authority to change permissions.

#### Scenario F62-S03: A summary retains attribution

Given older exchanges have associated evidence references  
When a conversation summary is retained  
Then it identifies the exchanges it covers and retains references to the evidence it summarizes  
And those references support attribution without filtering the summary by current content permissions.

### Feature F63: Full input-budget management

#### Scenario F63-S01: The request's combined context is measured

Given a request includes instructions, its current question, historical task evidence, selected history, and any proposed current task snapshots  
When the model input is assembled  
Then recent history is at most 8,000 tokens and its older summary is at most 1,000 tokens, totaling at most 9,000 history tokens  
And the combined input reserves capacity for generated output and any reasoning while respecting the configured model's context limit.

#### Scenario F63-S02: Less history fits than the approved upper bounds

Given the remaining input space after instructions, question, evidence, and output allowance is smaller than the normal history allowance  
When context is assembled  
Then the summary and/or number of recent complete exchanges is reduced further to fit  
And the approved history caps are not treated as amounts that must always be filled.

#### Scenario F63-S03: History includes tool interactions

Given stored history includes a tool request and its corresponding result  
When exchanges are retained or shortened for model input  
Then a tool request and result are kept together rather than leaving an orphaned half-interaction.

#### Scenario F63-S04: History limits are changed through configuration

Given an approved configuration update changes the recent-history or older-summary token limits  
When history is selected for the next answer  
Then selection and summarization respect the updated limits and the remaining model input budget  
And the current question remains outside those history allowances.

### Feature F64: History-summary failure fallback

#### Scenario F64-S01: Older-history summarization fails

Given older history needs compression but generation of its summary fails  
When the new answer input is assembled  
Then it uses the newest complete exchanges that fit the available budget  
And the stored original conversation remains available despite that failure.

### Feature F65: Follow-up interpretation uses conversation context

#### Scenario F65-S01: A question refers back to an earlier subject

Given the selected conversation establishes the subject of a follow-up reference  
When that follow-up is prepared for retrieval  
Then the conversation context can clarify the intended search subject  
And any new evidence retrieval still applies current organization and task permissions rather than inheriting access from history.

## Proposed options retained from E-I

The following options have explicit draft status in E-I. Acceptance of this document does not by itself approve them.

### Feature F66 — Proposed: Retain an incomplete account record

Source: E-I — Accounts, Zoom connection, and registered meetings.

#### Scenario F66-S01: Authorization is still in progress

Given application identity has been established but Zoom authorization is unfinished  
When account creation is paused or awaiting authorization  
Then an incomplete account record can preserve progress without activating the account  
And activation occurs only after successful authorization.

### Feature F67 — Proposed: New tasks initially use source-meeting visibility

Source: E-I — Permission rules in the implementation.

#### Scenario F67-S01: A clearly new task is created under the proposed default

Given evidence clearly identifies a new task with no existing task match  
When its initial visibility is established using the proposed source-meeting default  
Then it starts with the source meeting's visibility and subsequently retains that setting independently  
And an ordinary proposed assignee for a new executive-only task remains unapplied and is reported.

### Feature F68 — Proposed: Current task records enrich historical retrieval

Source: E-I — Proposed inclusion of current task information.

#### Scenario F68-S01: Selected chunks represent one or more tasks

Given up to five selected historical chunks have resolved task IDs and current task records are available  
When answer context is enriched  
Then one current record is fetched by task ID for each distinct selected task, with at most five current snapshots  
And the existing 20 historical candidate and 5 historical context-chunk limits remain unchanged.

#### Scenario F68-S02: Several selected chunks describe the same task

Given multiple selected historical chunks refer to one task  
When current records are appended  
Then those chunks share one current snapshot rather than repeated copies  
And distinct historical evidence remains available alongside it.

#### Scenario F68-S03: Current fields are available or absent

Given selected tasks have available identity fields and may or may not yet have full tracking information  
When their snapshots are supplied  
Then available name, status, assignees, overview, optional due date, to-dos, and current-version references and dates are included  
And missing fields are reported as unavailable rather than inferred from old messages or assumed to exist before tracking is implemented.

### Feature F69 — Proposed: Current and historical evidence use one read view

#### Scenario F69-S01: Task state or visibility changes during context preparation

Given task state or visibility may change while historical chunks and current records are being read  
When one request's evidence is assembled  
Then historical eligibility and current snapshots come from one consistent organization-permitted read view  
And that read ends before LLM generation without adding a final permission recheck.

### Feature F70 — Proposed: Current records take precedence for present-state questions

#### Scenario F70-S01: Historical evidence differs from current state

Given dated meeting evidence describes an earlier task state and the identified current version contains a different state, assignment, or overview  
When the user asks about the task's present information  
Then the answer uses the identified current record for present facts and historical chunks for dated explanations  
And neither the latest-inserted older row nor an old conversation answer overrides the current version.

#### Scenario F70-S02: Current task information changes without an embedding refresh

Given a task's current tracking record changes while its historical chunk embeddings remain unchanged  
When a later permitted request selects chunks for that task  
Then the appended current snapshot reflects the updated identified current version  
And obtaining current fields does not require a separate embedding of that record.

## Operational and scope constraints

### Feature F71: Diagnostic records avoid copying sensitive content

Source: E-I — Proposed deployment and implementation order.

#### Scenario F71-S01: A job succeeds or fails

Given a backend operation produces diagnostic information  
When routine diagnostics are retained  
Then they can identify the operation or failed job and its processing condition  
And they do not copy full transcript content or credentials into routine logs.

### Feature F72: Preserve the scoped backend delivery

#### Scenario F72-S01: The first implementation is presented for acceptance

Given the backend features of E-I are ready for review  
When the scoped delivery is assessed  
Then backend requests, results, errors, and processing behavior can demonstrate the included features  
And acceptance does not depend on mobile screens, navigation, visual styling, or a mobile streaming interface.

#### Scenario F72-S02: Optional capabilities outside the scope are absent

Given UI/UX, Google Calendar integration, meeting booking/cancellation, standalone transcript upload, push reminders, group-management workflow, and a full organization-management interface are outside this delivery  
When the included backend features are used  
Then those features do not require the excluded capabilities to operate  
And the leadership and membership constraints still apply to the backend records and operations that are present.

#### Scenario F72-S03: Retrieval uses the agreed initial search scope

Given initial RAG uses exact semantic retrieval over resolved task chunks  
When an answer is prepared  
Then BM25, metadata-based ranking, approximate vector search, and separate semantic search over current task overviews are not prerequisites  
And current-record enrichment remains a separately labeled proposal.

#### Scenario F72-S04: Historical information does not require new access levels

Given meetings and tasks use executive-only or everyone-visible access within one organization  
When content is registered, matched, read, or retrieved  
Then the behavior follows those two visibility settings and the separate conversation-ownership rule  
And it does not depend on department grants, per-person grants, private-group grants, or cross-organization shared task records.

#### Scenario F72-S05: Extraction proceeds without unadopted confidentiality mechanisms

Given task extraction is governed by the adopted specific-task-facts instructions  
When otherwise valid task evidence is resolved and processed  
Then it can proceed under the existing task and meeting permissions  
And acceptance does not require a second confidentiality classifier, mandatory supporting transcript spans for every fact, or executive publication approval.

### Feature F73: Separate transcript and agent workers

Source: E-I — Proposed structure; Extension 1; Proposed deployment and implementation order.

#### Scenario F73-S01: Transcript work is routed to its worker

Given an accepted transcript download/storage or summarization job is ready  
When it is delivered for execution  
Then it is delivered to the transcript worker through the appropriate transcript queue  
And it is not delivered to the agent worker.

#### Scenario F73-S02: An idle transcript worker does not take agent work

Given the transcript worker has capacity and no transcript job is ready, including when a transcript retry is still waiting for its delay  
When agent work is waiting  
Then the transcript worker does not consume that agent work  
And the transcript retry retains its original eligibility time and attempt count.

#### Scenario F73-S03: The agent worker excludes transcript work

Given the agent worker has capacity and transcript jobs are waiting  
When work is selected for that worker  
Then it processes only agent jobs or remains idle when none are available  
And it does not consume transcript download, summarization, extraction, matching, task-update, or ingestion-embedding work.

#### Scenario F73-S04: New work does not interrupt or migrate the other worker's job

Given either worker is executing work within its own role  
When work for the other role becomes ready  
Then the running job continues without being interrupted or migrated because of that arrival  
And the new job is routed to its designated worker without a priority comparison between agent and transcript work.

#### Scenario F73-S05: Dedicated interactive capacity remains available during a transcript backlog

Given the transcript worker is busy with transcript jobs and the agent worker has available capacity  
When an interactive job becomes ready and its required shared services are available  
Then the agent worker can process it without waiting for the transcript backlog to clear  
And the transcript worker does not reserve or consume interactive jobs.

#### Scenario F73-S06: Queue waiting does not preserve outdated permissions

Given an interactive job waits in its queue and the requester's organization membership, role, or task visibility changes before fresh retrieval  
When the agent worker prepares the request's evidence  
Then fresh retrieval uses the permissions current at that preparation step rather than those at submission  
And saved conversation history still follows ownership rules without introducing a final answer permission recheck.

#### Scenario F73-S07: Worker failure does not change the other worker's role

Given either worker is unavailable while the queue and required shared services remain available  
When the remaining worker selects work  
Then it continues only its own role and does not take over the unavailable worker's jobs  
And pending work is not discarded or treated as complete merely because its eligible worker is unavailable.

#### Scenario F73-S08: Repeated interactive delivery does not save another completed result

Given an interactive job already has a saved completed result  
When the agent worker receives that job again  
Then no second completed result is saved for the same job  
And redelivery is not interpreted as a new user request.

#### Scenario F73-S09: The agent worker completes the whole agent request

Given an interactive job is assigned to the agent worker and its required services are available  
When the job completes successfully  
Then the agent worker prepares the query and its embedding, retrieves permitted evidence, selects or summarizes history, assembles the input, calls the LLM, and saves the answer with its evidence references  
And the request service returns the available result without making a second LLM call to generate the same answer.

## Decisions still open in the source

The model and provider selections, hosting choice, request-timeout duration, relevance settings, and initial new-task visibility default remain open or proposed in E-I. No criterion supplies an invented value for them. The current-task enrichment criteria remain proposed. Retention of versions supports later correction, but this document does not add a standalone undo operation. A future performance target or AI-quality percentage must be agreed separately rather than inferred from these scenarios.

The settled state-ordering rule uses usable Zoom evidence timestamps. Handling a missing or unusable source timestamp remains unspecified; no fallback timestamp or additional conflict-resolution workflow is introduced here.

For the two-worker design, interactive retry limits, request expiry and cancellation, overlapping requests within one conversation, execution-slot counts, and host placement remain open. The transcript retry limits do not implicitly define interactive retries, and the worker split does not establish a response-time guarantee. Mixed-worker behavior, capacity sharing between roles, and application-level job priority are excluded.
