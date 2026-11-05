# Minimal agent harness database schema

## Purpose and decision record

The milestone-specific exceptions in [AGENTS.md](../../AGENTS.md) govern the approved manual setup, user-owned conversation, and task-history ordering decisions described here. Broader meeting-assistant requirements remain outside this prototype’s overrides.

This document records the agreed database schema, storage rules, ruled-out designs, and remaining database concerns. It contains no SQL or implementation code. Request execution, streaming, tools, limits, and error delivery are described in [the harness design](../harness/description.md).

The workbook **DB Schema (1).xlsx** (already deleted), reviewed on October 13, 2026, supplied the initial structure. Later decisions removed stored API keys. The latest confirmed design replaces Replies and ToolCalls with one Messages table and removes Request_Context from Requests. Messages stores the canonical conversation data in LangChain's serialized representation. Do not keep the previous text/tool payloads or a second message snapshot alongside it.

There are eight tables: Requests, Messages, Users, Organizations, Belongs, Meetings, Tasks, and Tasks_history. Users owns Requests, Requests owns Messages, and Belongs associates Users with Organizations. Each organization has a required leader who is a current member. Organizations owns Meetings and Tasks; Tasks owns its complete history snapshots.

There is one conversation per user across their organization memberships. Record each parsed API request first; for chat, acquire the guard with request_id and save its HumanMessage next. Save generated AI messages and successful or errored tool results together after the entire agent run completes. Do not save partial replies or interruption batches. The current design adds meeting identities and task snapshots, with assignees stored in each snapshot. Transcript content, RAG, embeddings, Zoom connection storage, role-management APIs, durable job-queue, and automatic crash-recovery tables remain outside this database change. Meeting registration and Zoom instance matching will be designed separately; recurring meetings are not excluded by this schema.

The meeting and task decisions below record the confirmed changes to the earlier scope in Exhibit E-H. In particular, current task state follows the highest task_history_id, and automated updates use the agreed creation-time cutoff rather than a separate evidence timestamp.

## Tables and relationships

### Requests

One row records a frontend API call after its handler successfully parses the documented input and validates the existing user. The shared envelope contains integer user_id and an args object; chat uses args.prompt.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| request_id | integer | Database-generated identity; primary key | Identifier for the API call, chat guard ownership, and related Messages. |
| user_id | integer | Required; references Users.user_id | User making the request. |
| request_api_name | text | Required; assigned by the handler | API name; POST /chat records chat. |
| request_args | JSONB | Required; supplied explicitly | Parsed API arguments; chat stores its original prompt here. |
| request_ts | timestamptz | Required | Backend arrival timestamp captured once. |

Requests contains exactly these five attributes. There is no request_uuid, provider, model, API key, status, error, or error-message column. The backend generates request_id and the handler supplies request_api_name; neither comes from the frontend body. The backend selects runners from TOML and resolves keys from environment variables. Record only arguments belonging to the handler's documented contract, not raw headers or arbitrary unparsed body fields.

Persist this row before the API action. For chat, use its returned request_id to claim the per-user guard, then create and save HumanMessage in a separate transaction before history loading or any provider call. The HumanMessage uses the string form of request_id as its serialized message ID. The prompt is intentionally stored in both request_args and HumanMessage: one is the recorded API input and the other is the canonical conversation representation. History comes from Messages rather than reconstructing text from request_args.

Invalid envelopes, blank chat prompts, and unknown users leave no Requests or Messages rows. A parsed chat request rejected by the busy-user guard retains its Request but has no human message. Later message-saving or execution failure also retains the recorded Request; all-candidate startup failure retains both saved Request and HumanMessage. Request-only records and records for other APIs do not enter chat history. Do not create assistant placeholders or separate rows for failed routing candidates. This recording convention adds no other API endpoints.

Equal prompt text does not deduplicate calls. Capture request_ts on arrival and save it after parsing and existing-user validation; no second request identifier is generated.

### Messages

One row represents one LangChain conversation message, rather than one retry attempt or streamed token.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| message_id | integer | Database-generated identity; primary key | Internal message identifier and conversation ordering key across the user’s chat requests. |
| request_id | integer | Required; references Requests.request_id | Request during which the message was recorded. |
| message_type | text | Required; human, ai, or tool | LangChain message discriminator. |
| message_data | JSONB | Required; valid JSON without an additional object-shape check | Complete LangChain message_to_dict representation, including its outer type and data body. |
| message_ts | timestamptz | Required | Backend timestamp when this message row was first created. |
| error | boolean | Required | False for human/AI messages and successful tool results; true for tool errors. |
| err_msg | text | Nullable; must be null when error is false | Actual tool-error explanation when supplied; may be null when error is true. |

Messages contains only these seven attributes. There is no separate reply_metadata, reply text, tool argument/result column, parent-reply column, per-attempt counter, or completion timestamp.

The current harness records human, ai, and tool messages. These are LangChain type names: ai is not the provider-native assistant role string. The schema restricts message_type to these three values. The fixed backend system prompt is supplied separately for each run rather than copied into each request's stored history.

message_data stores the complete message_to_dict representation; message_type separately records its outer type for the row. Pass the stored representations in their recorded order to messages_from_dict without building another envelope or rewriting native fields. No custom provider-specific serialization format or second database copy is required.

Retain the JSON-compatible serialized message fields supplied by LangChain, including content, tool_calls, additional_kwargs, response_metadata, usage_metadata, and message identifiers when applicable. Preserve provider-native content blocks, their order, and opaque signatures. Use finalized message types rather than persisting each AIMessageChunk as a separate history row. Do not add embedded-type consistency checks or drop/stringify fields to bypass a serialization failure; let ordinary serialization/database errors propagate.

The serialized representation can itself contain both provider-native tool descriptors and normalized tool_calls. This is framework-level representation, not an additional copy in Replies, ToolCalls, or a snapshot attribute. Do not create additional copies of large text or tool results in other columns or tables.

The human message's content stores the original args.prompt and retains formatting. An ai message holds the assistant's content and any tool requests it generated. A tool message holds the corresponding result in content, together with tool_call_id, name, and its framework status. Provider call IDs stay in these fields; message_id must not replace them.

Do not add a backend runner's API key, model client, configuration, transport object, or authorization headers to constructed conversation rows. Do not add a credential scanner or rewrite stored conversation content. Diagnostic response metadata is retained without interpreting provider stop reasons for output-limit handling; native metadata is not a reason to add provider/model columns to Requests.

### Message outcomes

A finalized human message has error false and err_msg null. Empty or whitespace-only prompts are rejected during handler parsing with no database records.

A normally completed ai message has error false and err_msg null. Reaching the configured output-token allowance alone does not mark a message as an error. If agent execution fails or is cancelled, discard unsaved generated messages rather than saving partial AI responses as errors.

Keep assistant messages and tool interactions in LangChain's live state until the entire run completes. Read final output once, then prepare only the current request's generated messages for final saving. Already committed rows remain unchanged after a later failure or cancellation.

A tool-result message has error false for success and error true when its final ToolMessage status is error, including SDK-generated invocation errors or terminal invalid-call repair. Preserve actual result content without aggregating attempt history or adding an outcome envelope. Derive err_msg from actual error content; empty or blank content yields null, and nonempty structured content is represented as JSON text without changing message_data. The MVP has no tool retry-exhaustion or blocked-call messages.

There are no pending assistant/tool rows, placeholder message bodies, nullable error outcomes, or running/complete/partial/error message-status columns. Save finalized generated messages in one ordered transaction after successful agent completion.

### Users

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| user_id | integer | Database-generated identity; primary key | Application user identifier. |
| first_name | text | Required | User's first name. |
| last_name | text | Required | User's last name. |
| sign_up_ts | timestamptz | Required | Backend timestamp when this user record was created. |

Trusting a supplied user_id does not create a new user automatically. Capture sign_up_ts once when the user record is created, including creation of a seeded user, and do not update it on sign-in or chat requests. This supersedes sign_in_ts and the proposed latest-sign-in interpretation. No sign-in timestamp or sign-in history is stored. User-creation endpoint implementation remains outside this database description.

### Credential storage

There is no APIKeys table or credential ownership foreign key. The frontend supplies no API key, provider, or model. Backend TOML contains runner labels, weights, and API-key environment-variable names, while actual keys come only from backend environment variables. Do not persist keys in any table or deliberately constructed serialized message data or err_msg. Runtime routing and credential handling belong to the harness description; no runner configuration table is added.

### Organizations

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| org_id | integer | Database-generated identity; primary key | Organization identifier. |
| org_name | varchar | Required | Organization name. |
| leader_id | integer | Required; references Users.user_id; must also belong to this organization | Current organization leader; never null. |
| register_ts | timestamptz | Required | Organization registration timestamp. |

Every organization has a non-null leader who is a current Executive member. Enforce membership with an additional composite foreign key from Organizations.(leader_id, org_id) to Belongs.(user_id, org_id), using the existing membership primary key. Constraint triggers validate Executive position after organization insertion or leader reassignment and after membership insertion or position changes. Reject deletion of a Belongs row while that user is the organization's current leader. Reassign the organization to another existing Executive before removing the former leader's membership or demoting that member. Never clear leader_id to null.

Organization creation has a circular relationship: the organization needs its leader's membership, and the membership needs the organization. Make the composite membership foreign key and Executive-position constraint triggers DEFERRABLE INITIALLY IMMEDIATE. The creation transaction explicitly defers these named checks, inserts the organization with its required leader, then inserts the matching Executive Belongs row and verifies both requirements at commit. Deferred trigger functions re-read the organization's current leader and current membership position rather than validating captured earlier row values; a deleted organization needs no leadership check. Retain RESTRICT for deletion of referenced membership rows; deletion restrictions are not deferred. The leader's Users record must already exist. This preserves the non-null rule without placeholder memberships or leaders. These checks are immediate by default, but PostgreSQL also permits explicitly deferring them in other transactions.

Both leadership-check paths first take the same organization's row lock, then check its current leader's membership using a fresh database read. At the default Read Committed isolation level, a check that waited sees the preceding transaction's committed change. Hold that lock until commit or rollback so concurrent leadership transfers and executive demotions cannot both pass using conflicting views. Ordinary reads remain available, and membership foreign-key checks can still hold their compatible reference locks. A check for an organization already deleted returns normally; a failed leadership check rejects the transaction.

These are relational integrity rules; they introduce no authorization or role-management features.

### Belongs

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| user_id | integer | Part of the composite primary key; references Users.user_id | Organization member. |
| org_id | integer | Part of the composite primary key; references Organizations.org_id | Organization joined by that member. |
| position | membership-position enum | Required; Member or Executive; no default | Role in this organization; a current leader must be Executive. |

One row represents one membership. The composite primary key prevents duplicate membership rows and permits a user to belong to multiple organizations. Membership does not partition or filter chat history in this harness. A row identifying an organization's current leader cannot be removed while that leadership reference remains.

### Meetings

One row represents one actual Zoom meeting instance. A reused room or recurring series can share a meeting number or join link across instances; the Zoom instance UUID identifies the individual session.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| meeting_id | integer | Database-generated identity; primary key | Internal meeting identifier. |
| meeting_title | text | Required; no default | Meeting title without a declared length limit. |
| meeting_zoom_uuid | text | Required; globally unique | Zoom meeting-instance identifier, including across organizations; not PostgreSQL's native UUID type. |
| meeting_zoom_number | bigint | Required; not unique | Zoom's numeric meeting ID. |
| meeting_zoom_link | text | Required | Zoom join URL. |
| scheduled_time | timestamptz | Required | Scheduled meeting start, replacing meeting_time. |
| actual_time | timestamptz | Nullable | Actual meeting start obtained from Zoom transcript/source metadata. |
| transcript_status | enum_meeting_file_status | Required; defaults to pending | Availability of the transcript file. |
| summary_status | enum_meeting_file_status | Required; defaults to pending | Availability of the summary file, independent of transcript status. |
| meeting_visibility | visibility enum | Required; executives or all; no default | Independent meeting visibility within its organization. |
| org_id | integer | Required; references Organizations.org_id; deletion cascades | Owning organization, supplied explicitly at registration. |
| user_id | integer | Required; no foreign key | Historical identifier of the user who registered the meeting. |
| meeting_registered_time | timestamptz | Required; defaults to CURRENT_TIMESTAMP | Meeting registration timestamp. |

Return COALESCE(actual_time, scheduled_time) when a caller needs the meeting time. Keep both stored values. Do not store a transcript filename; derive it from meeting_id. A duplicate meeting_zoom_uuid is rejected even when the attempted registration selects another organization.

The registrant must be the Zoom host. Host identity and the supplied organization are validated during registration, outside these SQL constraints. The historical user_id remains unchanged after account deletion and may no longer identify a Users row.

Both file-status columns share enum_meeting_file_status with exactly pending, ready, and error. pending means the file is not yet ready; ready means it was successfully saved and is available; error means downloading or generating it failed. No cross-column dependency is enforced: summary_status may be ready regardless of transcript_status. These fields describe file availability, not task completion. Meeting-processing runtime remains deferred. meeting_title is neither unique nor subject to an additional nonblank or lowercase constraint.

### Tasks

One row represents one task's stable identity and organization. Its changing name, state, and visibility belong to Tasks_history.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| task_id | integer | Database-generated identity; primary key | Stable internal task identifier. |
| org_id | integer | Required; references Organizations.org_id; deletion cascades | Owning organization. |

Meetings.meeting_visibility and Tasks_history.task_visibility share enum_visibility with the same two values. all means approved members of the owning organization; executives means only its current executives. Task visibility is independent of source-meeting visibility. Access to a task grants access to all its history and related task chunks, but not the full source meeting. The latest history row supplies effective visibility for the entire task; older rows do not have independent access rules. A task without history has no effective visibility and is excluded from visibility-filtered reads. Current membership, role, and assignment eligibility checks remain runtime responsibilities; an assignee identifier alone does not grant access.

### Tasks_history

Each row stores a complete task snapshot, including the full assignee set and to-do list. Changes append another snapshot instead of overwriting earlier state.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| task_history_id | integer | Database-generated identity; primary key | Snapshot identifier and current-state ordering key. |
| task_id | integer | Required; references Tasks.task_id; deletion cascades | Task represented by this snapshot. |
| meeting_id | integer | Nullable; no foreign key | Historical source meeting identifier; null for a snapshot without a source meeting. |
| editor | integer | Nullable historical user_id; no foreign key | User who created the history row; may be null for a meeting-created snapshot. |
| task_name | text | Required; nonblank | Task name at this snapshot. |
| status | enum_task_status enum | Required; incomplete or complete; no default | Completion state supplied explicitly for this snapshot. |
| task_visibility | enum_visibility | Required; executives or all; no default | Visibility at this snapshot; the latest snapshot governs the whole task and all history. |
| overview | text | Required; empty text allowed | Task overview at this snapshot. |
| due_date | date | Nullable | Optional due date. |
| to_dos | text[] | Required; defaults to an empty array | List of to-do descriptions; no per-item completion state. |
| assignees | integer[] | Required; defaults to an empty array; no user foreign keys | Complete historical assignee IDs. |
| task_history_ts | timestamptz | Required; defaults to CURRENT_TIMESTAMP | Snapshot creation time, not meeting evidence time. |

Enforce UNIQUE (task_id, meeting_id), allowing at most one snapshot per task from a given meeting. Ordinary PostgreSQL unique semantics permit multiple snapshots with null meeting_id. Preserve meeting_id when a meeting is deleted, so the uniqueness constraint continues to identify that historical source.

Require num_nonnulls(meeting_id, editor) = 1 on every snapshot. A manual snapshot supplies editor and no meeting_id; a meeting-created snapshot supplies meeting_id and no editor. Both NULL and both non-NULL are rejected. editor is a historical user identifier, retained after account deletion without a user foreign key, like historical meeting registrants and assignees. Processing code validates the current editor and authorization before writing; task-history runtime remains deferred.

There is no Assignments table. Snapshot creation removes duplicate assignee IDs and validates current membership and eligibility. Account deletion preserves the assignee IDs in prior snapshots. Current assignment cleanup on departure, demotion, or visibility changes must not erase historical snapshots or treat historical assignments as current authorization.

Tasks_history obtains its organization through task_id. SQL does not enforce that a historical meeting_id exists or belongs to the task's organization; the processing code must maintain the correct association. No composite meeting foreign key or additional history org_id is added.

### Current task state and automated updates

Select a task's current snapshot using task_history_id DESC LIMIT 1, filtered by task_id. Do not use task_history_ts or meeting time to order current snapshots. Visibility-filtered reads must select the latest snapshot per task before checking task_visibility, including when reading older history or related chunks. Never search backward for an older visible snapshot. A search for tasks currently assigned to a user must select the latest snapshot per task before testing membership in assignees; searching all snapshots also finds past assignments.

For an incoming transcript, compare the meeting's actual_time with the current snapshot's task_history_ts. If the snapshot timestamp is newer than actual_time, skip the task update. Otherwise, create a new complete snapshot, subject to the source uniqueness constraint. A task without a snapshot has no previous timestamp to compare. The scheduled-time display fallback is not a substitute for actual_time in this comparison. No separate task evidence timestamp is stored.

Known limitation: delayed processing of one meeting can cause a later meeting's task update to be skipped when the first snapshot's creation time is newer than the second meeting's actual time. This rare case is accepted for this design. Snapshot IDs also provide deterministic current-state selection, not actual meeting chronology.

## Identifiers, ordering, and history reconstruction

Use integer primary keys for users, organizations, requests, messages, meetings, tasks, and task snapshots, with PostgreSQL GENERATED ALWAYS identity allocation starting at one and increasing independently for each table. Belongs retains its composite membership key. All user, organization, leader, task, and historical meeting references use matching integer types; Zoom meeting numbers use bigint. No request UUID is stored; meeting_zoom_uuid remains text. The application does not compute next IDs or reuse deleted IDs, because historical references can survive their source rows. Gaps after rollback or failed insertion are valid; identities are not global arrival or commit clocks.

All recorded instants use timestamptz; due_date is a date rather than an instant. Read all of the user's saved chat messages by integer message_id alone, after filtering through their chat Requests. Exclude request-only records and other API names. request_ts and message_ts remain metadata rather than ordering keys.

Allocate the database human-message ID when saving it after request recording and guard acquisition. Its serialized LangChain ID is the string form of the already recorded request_id. After the agent completes, insert the current request's generated messages sequentially in the final conversation's order. Do not allocate or reserve AI/tool message rows during execution. message_ts records row creation, not model-event arrival or tool duration.

This preserves the sequence human -> ai with tool requests -> matching tool results -> next ai even when tools finish out of order. The per-user guard covers every HumanMessage and generated-message insertion, so message IDs follow that user’s admitted execution order even when an earlier Request allocation stalls. Message IDs are not a general cross-user/commit clock. Request IDs remain API identities only. This needs no extra sequence column or new index. One assistant message can contain several tool requests and is followed by one tool-result message for each logical call.

For each request, after saving its human message:

1. Join Messages to Requests and filter by the selected user and request_api_name chat.
2. Order all matching Messages by message_id ascending across requests; do not group/sort by request_id first.
3. Take each complete LangChain representation from message_data unchanged.
4. Pass the ordered dictionaries to messages_from_dict.
5. Supply the fixed backend-controlled system prompt separately; the loaded history already includes the new prompt, so do not append it again.

Include saved tool-error messages from completed runs and accepted human messages whose runs did not complete. There are no pending placeholders or interrupted generated batches to reconstruct. Process-crash recovery remains outside scope.

Retain every assistant tool request and its matching result once. Each serialized tool_call_id must match the original ID in the preceding assistant's tool_calls. LangChain reconstruction does not infer these relationships from database identities.

Membership does not partition history or grant access to another user's conversation. Filter through Requests.user_id rather than adding a duplicate user_id attribute to Messages.

## Tool-result message contract

Tools are resolved through the code-defined runtime registry by tool name; there is no Tools table. The assistant message holds each tool's name, decoded arguments, and original provider call ID. The tool-result message holds the corresponding tool_call_id and name.

Store the actual framework ToolMessage through the complete LangChain serialization. Its content may be text or structured content supported by the SDK; do not require a JSON-string result envelope. Keep successful results and SDK-generated error ToolMessages unchanged. Do not add attempts, attempts_err, custom success/failure codes, or per-attempt tracking. Execute each requested tool call once; tool retries and repeated-call blocking are omitted from the MVP. Native tool execution and request-error behavior belong to the harness design.

After successful agent completion, final-history preparation adds an error ToolMessage for each unanswered invalid tool-call ID on the last AI message. These messages record malformed/truncated arguments, not executed tools. Do not invent missing IDs or invoke the model again for this repair. Runtime repair belongs to the harness; no extra database field, constraint, or table is needed.

Cancellation propagates through request execution. Do not create interrupted ToolMessages or save an interruption batch. If a completed run contains tool errors but the agent recovers or explains them, save those actual error messages in the normal final batch.

## Persistence rules

Save Requests with user_id, request_api_name, request_args, and request_ts after handler parsing and existing-user validation, before the API action. For chat, claim the guard with the returned request_id and save HumanMessage in a separate transaction. Load history only after that message save succeeds, so it contains the new human message exactly once. A busy-user rejection retains only its Request; later failures retain all previously committed input. Startup attempts share the one recorded request_id; do not create separate request rows for candidates. Do not create an initial assistant placeholder or reserve pending tool-result rows.

The harness opens SSE after input/history preparation and uses an in-memory queue between agent execution and frontend sending. Provider failures are delivered through SSE; queue items are not database records. Stream text from LangChain while it maintains the live conversation. After the entire agent run completes successfully, read the same run's final output once, apply terminal invalid-call repair, and select only the current request's generated AI/tool messages. Do not reconstruct history from chunks, repeatedly copy intermediate snapshots, save individual model/tool completions, or resave older history.

Save that generated batch in one transaction, inserting messages sequentially in final conversation order so integer message_id preserves the order. Store message_data, error, and err_msg together on each insert. The agent producer owns final history preparation and this save, outside provider fallback and agent-execution timing. Only after the final save returns successfully, including an empty generated batch, does it queue a completion marker for the frontend sender. The sender performs no database work and receives no final message list.

Failure or cancellation before final saving discards unsaved generated messages and leaves accepted input intact. Final saving uses an ordinary cancellable transaction: committed rows remain, and an uncommitted transaction uses normal database cleanup. Add no cancellation-time save, final-save protection, save retry, commit-outcome classification, compensating deletion, or tool re-execution after a storage failure.

Loss of unsaved conversation data in a process crash is accepted for this milestone; no durable per-attempt progress or automatic crash recovery is introduced.

No separate call-start/result-completion timestamp attributes remain. message_ts is the message row's creation timestamp. More detailed tool timing and tool analytics are not part of the confirmed schema.

## Constraints and indexes

Keep all eight tables' primary keys, the specified foreign keys, globally unique Meetings.meeting_zoom_uuid, unique Tasks_history(task_id, meeting_id), the task-history source check, and the required leader-membership relationship. Meetings.user_id, Tasks_history.meeting_id, Tasks_history.editor, and Tasks_history.assignees deliberately have no source foreign keys.

Requests has no provider/model fields or related nonblank constraints. Messages.message_type is restricted to human, ai, or tool. message_data relies on JSONB for valid JSON; add no object-shape or embedded-type consistency check. The handler validates the args object and chat prompt before recording; request_args relies on ordinary JSONB validity without an additional object-shape constraint.

For Messages, error is required. error false requires err_msg null; error true permits null or the actual supplied explanation without a nonblank requirement. ToolMessage status determines the tool row's outcome during runtime preparation, not through additional JSONB shape/type constraints.

The previous uniqueness constraint on Reply_ID with LLM_Tool_Call_ID no longer exists because Replies and ToolCalls are removed. Matching each assistant tool request to one result, preserving original call IDs, and preventing duplicate persistence of events are harness responsibilities. A conventional foreign key cannot reference a tool request embedded in an assistant JSON array. Do not impose global uniqueness on provider tool-call IDs.

Primary keys and unique constraints supply their own unique B-tree indexes. Do not duplicate them. Add these ordinary B-tree indexes for the established read path:

| Table | Ordered attributes | Purpose |
| --- | --- | --- |
| Requests | user_id, request_id | Find one user’s requests for ownership/filtering; request_id does not determine conversation order. |
| Messages | request_id, message_id | Read the request's messages in their recorded order. |
| Tasks_history | task_id, task_history_id | Read a task's snapshots and select the highest snapshot ID. |

Belongs already has its composite primary-key index. JSONB search indexes and extra tool-reporting indexes are unnecessary for current history replay.

## Retention and deletion

Retain records indefinitely by default. No expiry job, soft-delete flag, or deletion endpoint is implemented by this design document. If an explicit deletion is performed, use these relationships:

| Child reference | On parent deletion | Reason |
| --- | --- | --- |
| Requests.user_id to Users | CASCADE | Delete the user's requests and all dependent messages. |
| Messages.request_id to Requests | CASCADE | Messages belong to the deleted request. |
| Belongs.user_id to Users | CASCADE | Remove memberships when leadership constraints allow user deletion. |
| Belongs.org_id to Organizations | CASCADE | Remove the deleted organization's memberships; leave user chat history intact. |
| Meetings.org_id to Organizations | CASCADE | Delete the organization's registered meetings. |
| Tasks.org_id to Organizations | CASCADE | Delete the organization's tasks and their snapshots. |
| Tasks_history.task_id to Tasks | CASCADE | Snapshots belong to the deleted task. |
| Organizations.leader_id to Users | RESTRICT | Reassign leadership or delete affected organizations before deleting their current leader. |
| Organizations.(leader_id, org_id) to Belongs.(user_id, org_id) | RESTRICT | Prevent removing the current leader's membership. |

Treat identifiers as immutable and use NO ACTION for parent identifier updates. The leader-membership foreign key is deferrable for the organization-creation insertion check; deletion restrictions remain immediate.

Deleting a non-leading user cascades through Requests, Messages, and Belongs without a separate history purge. If that user leads an organization, reassign it to another current Executive or explicitly delete the organization first. Otherwise user deletion is rejected and its cascades roll back. User deletion does not implicitly delete organizations.

Deleting a user preserves Meetings.user_id, Tasks_history.editor, and the historical assignees arrays. Deleting a meeting preserves Tasks_history.meeting_id and task_history_ts unchanged. Deleting an organization removes its Meetings and Tasks; deleting its Tasks cascades to their Tasks_history rows. No separate assignment rows exist to cascade.

A conversation-only purge can delete that user's Requests as a unit and cascade through Messages. Do not expose arbitrary message deletion as a history-editing feature; removing a tool request or result can break the provider's message sequence.

## Implementation boundary

The confirmed Requests and Messages attribute sets supersede the previous schema. Their serialized storage also preserves non-text message content when returned, without a second full-message copy. Cross-provider/model compatibility still depends on the relevant integration and is a harness concern, not a guarantee made by serialization.

Database creation and complete deletion are specified in [database implementation](../server&chat_implementation/database.md); runtime message conversion and persistence are specified in [server and chat implementation](../server&chat_implementation/server_chat.md). This document supplies their behavioral and storage contracts without creating tables, adding a migration framework, or executing deletions.

## Technical references

Identity columns and referential actions use [PostgreSQL 16 CREATE TABLE](https://www.postgresql.org/docs/16/sql-createtable.html) and [PostgreSQL 16 constraints](https://www.postgresql.org/docs/16/ddl-constraints.html). The message representation and restoration follow LangChain's [message_to_dict implementation](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/messages/base.py) and [messages_from_dict implementation](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/messages/utils.py).

## Choices not used, and why

| Alternative | Decision and reasoning |
| --- | --- |
| Separate Replies and ToolCalls payload tables | Superseded by the confirmed Messages table, which holds all conversation-message kinds in LangChain's data format and simplifies replay. |
| Request_Context in Requests | Removed. Generic API arguments now live in request_args; chat Messages retain the canonical HumanMessage representation. |
| reply_metadata as a separate attribute | Removed. Metadata is part of the canonical message_data. |
| A second full serialized message snapshot beside text/tool payload columns | Rejected duplication. Serialized message_data is now the primary storage location, not a second copy. |
| The earlier Context table with request-local Turn_Id and separate tool-call rows | Superseded by global integer message_id values attached to request_id. |
| A separate UUID for API requests | Use the database-generated request_id for request identity, chat guard ownership, and the serialized HumanMessage ID. |
| Sorting requests by timestamps | Order the user’s chat messages by message_id alone; retain request_ts as metadata. |
| Sorting messages by provider IDs or tool completion time | Insert the final generated batch in LangChain's conversation order; integer message_id preserves that order. |
| Time-of-day-only timestamp columns | Use timestamptz to retain the full instant. |
| Pending message rows, message-status enums, and separate partial/running states | Save finalized messages with required Boolean error and nullable err_msg; discard unsaved generated messages on failure/cancellation. Task snapshots separately use the incomplete/complete enum. |
| Status or error on Requests | Requests records parsed API input and identity, not a generation outcome. |
| One message row per token or retry attempt | Save complete AI/tool messages from the final conversation, without aggregating attempt history. |
| attempt_no as a database attribute or custom tool-result envelopes | Preserve actual framework ToolMessages without additional attempt tracking or result wrappers. |
| Separate tool-call start/result timestamp columns | The confirmed Messages schema has message_ts only. It does not promise per-tool duration reporting. |
| Incremental model/tool writes and cancellation-time persistence | Record Request, save the chat HumanMessage separately, then save one generated-message batch after successful completion; no placeholder updates or interruption batches. |
| A Tools table | Use the code-defined runtime tool registry. |
| LangGraph checkpoint tables | Store and reconstruct conversation messages in application tables rather than a second persistence system. |
| Organization-partitioned chat history | Maintain one conversation per user across memberships. |
| APIKeys, encrypted stored credentials, or credential ownership foreign keys | Resolve backend keys from environment variables without persisting them. |
| Provider/model/API-key attributes on Requests or database runner configuration | Requests stores identity, owner, API name, parsed arguments, and arrival time; TOML supplies routing configuration and never contains actual keys. |
| Recording malformed input or separate failed startup candidates | Reject malformed envelopes and blank prompts before recording. Keep one Request per parsed call from an existing user, even when its action is rejected; no candidate-specific rows. |
| Automatic history expiry | Retain history until explicit deletion. |
| Requiring a separate history purge before ordinary user deletion | User deletion cascades through Requests and Messages; current leadership references still require reassignment or organization deletion. |
| sign_in_ts and sign-in history | Store sign_up_ts once at user creation. |
| Nullable leaders or clearing a leader during membership deletion | leader_id is required; reject deleting the current leader's membership. |
| Allowing a leader outside the organization | Enforce the composite membership foreign key. |
| A parent-reply foreign key and dedicated tool-result columns | Not part of the confirmed Messages attributes. The harness validates tool request/result correlation inside serialized messages. |
| UUID user and organization IDs; a single user_name | Use generated integer IDs with first_name and last_name; all references follow those types. |
| Separate Assignments table | Store the full assignee integer array in each snapshot; validate eligibility and remove duplicate IDs during snapshot creation. |
| Task name stored only on Tasks or delta-only task history | Store the name and complete changing task state in every snapshot. |
| Independent task-history visibility | Visibility is recorded in every snapshot, but only the latest snapshot's value governs all snapshots and related chunks. |
| Cascading user or source-meeting deletion into task snapshots | Preserve historical assignee and meeting IDs without foreign keys; organization and task ownership deletions still cascade. |
| Separate task evidence timestamp or evidence-based current-state ordering | Use the agreed creation-time cutoff for incoming meetings and highest task_history_id for current state, accepting the delayed-processing limitation. |
| Persisting the frontend buffer, stream events, or runner errors | The in-memory producer/sender queue adds no table or outcome field. Save generated conversation only from successful final agent output. |
| Changing schema for SSE startup or per-agent timeout | These are harness behavior; retain the eight tables, five Requests attributes, and existing message-saving boundaries. |
| Sorting chat Messages by request_id before message_id | A Request can be recorded before another yet acquire the guard afterward. Order the filtered Messages by message_id alone to preserve admitted chat order and avoid reselecting an older saved turn. |
