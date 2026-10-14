# Minimal agent harness database schema

## Purpose and decision record

This document records the agreed database schema, storage rules, ruled-out designs, and remaining database concerns. It contains no SQL or implementation code. Request execution, streaming, tools, limits, and error delivery are described in [the harness design](../harness/description.md).

The workbook **DB Schema (1).xlsx**, reviewed on October 13, 2026, supplied the initial structure. Later decisions removed stored API keys. The latest confirmed design replaces Replies and ToolCalls with one Messages table and removes Request_Context from Requests. Messages stores the canonical conversation data in LangChain's serialized representation. Do not keep the previous text/tool payloads or a second message snapshot alongside it.

There are five tables: Requests, Messages, Users, Organizations, and Belongs. Users owns Requests, Requests owns Messages, and Belongs associates Users with Organizations. Each organization has a required leader who is a current member.

There is one conversation per user across their organization memberships. It includes interrupted assistant text and successful or errored tool results. This milestone introduces no transcript, RAG, task-tracking, role-management, durable job-queue, or automatic crash-recovery tables.

## Tables and relationships

### Requests

One row stores metadata for a validated, accepted API request.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| request_id | integer | Database-generated identity; primary key | Internal identifier referenced by Messages. |
| user_id | UUID | Required; references Users.user_id | Owner of the request and conversation. |
| request_uuid | UUID | Required; unique | Backend-generated public identifier for the incoming call. |
| provider | varchar | Required; nonblank | Provider selected for this request. |
| model | varchar | Required; nonblank | Model selected under that provider. |
| request_ts | timestamptz | Required | Backend arrival timestamp captured once. |

Requests contains only these six attributes. It has no query text, credential, status, error, or error-message column. The user query appears once in the request's human message. Request existence means acceptance, not successful generation.

Rejected, empty-query, and first-startup-failed calls leave no Requests or Messages rows. On acceptance, persist the request, its human message, and the initial assistant-message record before output delivery or tool execution. The acceptance procedure belongs to the harness document.

Generate a fresh request_uuid for each incoming API call. Equal query text does not deduplicate repeated calls. Capture request_ts on arrival even though row insertion waits for acceptance.

### Messages

One row represents one LangChain conversation message, rather than one retry attempt or streamed token.

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| message_id | integer | Database-generated identity; primary key | Internal message identifier and within-request ordering key. |
| request_id | integer | Required; references Requests.request_id | Request during which the message was recorded. |
| message_type | text | Required | LangChain message discriminator, such as human, ai, or tool. |
| message_data | JSONB | Required; a JSON object | Serialized message fields, including its content and available metadata. |
| message_ts | timestamptz | Required | Backend timestamp when this message row was first created. |
| error | boolean | Nullable while the outcome is pending | False for normal finalization; true for failure or interruption. |
| err_msg | text | Nullable | Concise error/interruption explanation; required when error is true. |

Messages contains only these eight attributes. There is no separate reply_metadata, reply text, tool argument/result column, parent-reply column, per-attempt counter, or completion timestamp.

The current harness records human, ai, and tool messages. These are LangChain type names: ai is not the provider-native assistant role string. Other message types can use the same table if later supported; the application validates them. The fixed backend system prompt is supplied separately for each run rather than copied into each request's stored history.

message_data is the data component of LangChain's message_to_dict representation; message_type is its outer type component. Restore an ordered row by forming a dictionary with type equal to message_type and data equal to message_data, then use messages_from_dict on the ordered list. No custom provider-specific serialization format or second database copy is required.

Retain the JSON-compatible serialized message fields supplied by LangChain, including content, tool_calls, additional_kwargs, response_metadata, usage_metadata, and message identifiers when applicable. If the serialized body also contains its own type field, keep it consistent with message_type. Preserve provider-native content blocks, their order, and opaque signatures. Use finalized message types rather than persisting each AIMessageChunk as a separate history row.

The serialized representation can itself contain both provider-native tool descriptors and normalized tool_calls. This is framework-level representation, not an additional copy in Replies, ToolCalls, or a snapshot attribute. Do not create additional copies of large text or tool results in other columns or tables.

The human message's content stores the original accepted query and retains formatting. An ai message holds the assistant's content and any tool requests it generated. A tool message holds the corresponding result in content, together with tool_call_id, name, and its framework status. Provider call IDs stay in these fields; message_id must not replace them.

Never serialize a model client, request configuration, transport object, API key, or authorization headers. Remove credential-bearing transport metadata before storage. Diagnostic response metadata is retained without interpreting provider stop reasons for output-limit handling.

### Message outcomes and pending records

A finalized human message has error false and err_msg null. Empty or whitespace-only queries are rejected at the API boundary with no database records.

A normally captured ai message has error false. A provider/backend failure or frontend disconnection during that message has error true and a nonblank err_msg; retain captured content and available metadata. Reaching the configured output-token allowance alone does not mark a message as an error.

Finalize an assistant message before executing its tools. Later interruption must not change an already finalized assistant message's outcome. Unfinished tool-result messages are finalized separately as errors; successful saved results remain unchanged.

A tool-result message has error false for eventual success, even if earlier attempts failed. It has error true for exhausted failure, a blocked call, or interruption. Retain retry history inside its result content and keep the ToolMessage's status consistent with the overall error flag.

Pending assistant or tool-result rows use error null and err_msg null. Their message_data is a valid placeholder body of the appropriate type, with empty content and available identifiers; it is updated in place when the complete or interrupted outcome is captured. A pending tool placeholder retains its original tool_call_id and tool name. Do not replay pending placeholders as completed results.

There is no running/complete/partial/error status column. The Boolean outcome and nullable pending state replace the earlier status proposal.

### Users

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| user_id | UUID | Primary key | Application user identifier. |
| user_name | varchar | Required | User's display name. |
| sign_up_ts | timestamptz | Required | Backend timestamp when this user record was created. |

Trusting a supplied user_id does not create a new user automatically. Capture sign_up_ts once when the user record is created, including creation of a seeded user, and do not update it on sign-in or chat requests. This supersedes sign_in_ts and the proposed latest-sign-in interpretation. No sign-in timestamp or sign-in history is stored. User-creation endpoint implementation remains outside this database description.

### Credential storage

There is no APIKeys table or credential ownership foreign key. API keys supplied for execution are not persisted in any table, including serialized message data or err_msg. Runtime credential handling belongs to the harness description.

### Organizations

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| org_id | UUID | Primary key | Organization identifier. |
| org_name | varchar | Required | Organization name. |
| leader_id | UUID | Required; references Users.user_id; must also belong to this organization | Current organization leader; never null. |
| register_ts | timestamptz | Required | Organization registration timestamp. |

Every organization has a non-null leader who is a current member. Enforce membership with an additional composite foreign key from Organizations.(leader_id, org_id) to Belongs.(user_id, org_id), using the existing membership primary key. Reject deletion of a Belongs row while that user is the organization's current leader. Reassign the organization to another existing member before removing the former leader's membership. Never clear leader_id to null.

Organization creation has a circular relationship: the organization needs its leader's membership, and the membership needs the organization. Make the composite membership foreign key DEFERRABLE INITIALLY IMMEDIATE. During creation only, defer its insertion check, insert the organization with its required leader and the matching Belongs row in one transaction, and verify membership at commit. Retain RESTRICT for deletion of referenced membership rows; deletion restrictions are not deferred. The leader's Users record must already exist. This preserves the non-null rule without placeholder memberships or leaders.

These are relational integrity rules; they introduce no authorization or role-management features.

### Belongs

| Attribute | Type | Required and relational rules | Meaning |
| --- | --- | --- | --- |
| user_id | UUID | Part of the composite primary key; references Users.user_id | Organization member. |
| org_id | UUID | Part of the composite primary key; references Organizations.org_id | Organization joined by that member. |

One row represents one membership. The composite primary key prevents duplicate membership rows and permits a user to belong to multiple organizations. Membership does not partition or filter chat history in this harness. A row identifying an organization's current leader cannot be removed while that leadership reference remains.

## Identifiers, ordering, and history reconstruction

Use native UUID values for users, organizations, and public request identifiers. request_id and message_id remain integer primary keys with PostgreSQL GENERATED ALWAYS identity allocation, starting at one and increasing independently for each table. The application does not compute next IDs. Gaps after rollback or failed insertion are valid; identities are not global arrival or commit clocks.

All recorded instants use timestamptz. Order a user's requests by request_ts, with request_uuid as a deterministic tie-breaker. Equal timestamps do not establish actual arrival order. Within each request, order Messages by message_id, not by response completion time or provider call ID.

Allocate the human-message ID first, then the initial assistant-message ID. After an assistant's complete tool requests are available, reserve its tool-result message rows in the original tool-call order before concurrent execution begins. Update those reserved rows when results arrive. Allocate the next assistant-message ID after these results. message_ts stays at the row's initial creation time.

This preserves the sequence human -> ai with tool requests -> matching tool results -> next ai even when tools finish out of order. One assistant message can contain several tool requests and is followed by one tool-result message for each logical call.

For the next request:

1. Read only Requests belonging to the selected user, in request order.
2. Read their finalized Messages in message_id order within each request.
3. Form the LangChain type/data dictionary for each row from message_type and message_data.
4. Pass the ordered dictionaries to messages_from_dict.
5. Add the new user query and the fixed backend-controlled system prompt according to the harness contract.

Include finalized interrupted assistant messages and finalized errored tool messages. Reading finalized messages is not permission to silently ignore an unmatched pending tool result; interrupted outcomes must normally be finalized by cleanup. Process-crash recovery remains outside scope.

Retain every assistant tool request and its matching result once. Each serialized tool_call_id must match the original ID in the preceding assistant's tool_calls. LangChain reconstruction does not infer these relationships from database identities.

Membership does not partition history or grant access to another user's conversation. Filter through Requests.user_id rather than adding a duplicate user_id attribute to Messages.

## Tool-result message contract

Tools are resolved through the code-defined runtime registry by tool name; there is no Tools table. The assistant message holds each tool's name, decoded arguments, and original provider call ID. The tool-result message holds the corresponding tool_call_id and name.

A ToolMessage's message_data.content stores the whole logical result supplied to the model as a JSON string, including relevant retry history. It is not a display summary. Earlier attempt errors remain in the JSON even if the final outcome succeeds; in that case the tool-result message row's overall error is false. Attempt numbers may appear inside the JSON without an attempt_no database column.

The agreed exhausted-error payload contains these fields:

| Field | Meaning |
| --- | --- |
| status | error. |
| tool_name | Tool that failed. |
| code | TOOL_RETRIES_EXHAUSTED. |
| attempts | Three for an exhausted call; counts executions started. |
| attempts_err | Ordered errors, each with its attempt number, error type, and sanitized message. |
| instruction | Backend-authored recovery guidance to the LLM. |

The instruction is: "Do not repeat this tool call with the same arguments during this request. Use another available tool only if it can obtain the required information. Otherwise, finish with a concise explanation of the failure and what information could not be obtained. Do not invent a result."

The instruction is stored tool-result content, not a system-role message or a database status. Runtime enforcement and retry counts are defined in the harness document.

For an interrupted logical call, retain completed attempt errors and identify any in-flight attempt as interrupted. For example, if cancellation occurs during a third execution after two failures, preserve both prior errors and the interrupted third execution with error true. An interruption code such as REQUEST_DISCONNECTED must not claim three ordinary failures exhausted the retry allowance. Store the final interruption result even when the current run cannot deliver it; it enters the next history reconstruction.

The final stored result must agree with the middleware result when one is returned. A blocked new logical call appears in its assistant message and also receives its own matching tool-result message row. Successful and blocked-call JSON envelopes are defined below.

### Successful logical call

The JSON object encoded in a successful ToolMessage's content uses the following fields:

| Field | Value or meaning |
| --- | --- |
| status | success. |
| tool_name | The executed tool's model-facing name. |
| attempts | Number of execution attempts started, from one to three. |
| attempts_err | Ordered prior failed attempts; an empty array if none failed. Each entry retains attempt, type, and message. |
| data | The returned tool data in JSON-compatible form. |

The tool-result message row has error false and err_msg null, and the serialized ToolMessage has status success. A success on the third execution therefore retains two errors in attempts_err while reporting attempts as three. Store this same envelope as the model-visible tool result.

### Blocked logical call

The per-request exhausted-call block is approved. A newly requested call blocked because the same tool and arguments already exhausted retries in this request appears in its originating assistant message and receives a separate tool-result message row. Its JSON content contains status error, tool_name, code TOOL_CALL_BLOCKED, attempts zero, attempts_err as an empty array, and the same recovery instruction used by the exhausted-error envelope. No execution attempt is fabricated.

The tool-result message row has error true and err_msg explaining that the request-level exhausted-call block prevented execution. The serialized ToolMessage has status error. Direct equality of decoded argument objects for the same tool is the approved harness comparison; the assistant message stores the arguments and the tool message stores the result.

### Interrupted logical call

Keep the error-envelope fields status, tool_name, code, attempts, attempts_err, and instruction. Use REQUEST_DISCONNECTED for detected frontend disconnection, REQUEST_DEADLINE_EXCEEDED for the request deadline, and REQUEST_CANCELLED for other cancellation. The instruction explains that execution was interrupted and no completed result was captured; it must not invent tool data.

Attempts counts executions actually started, including an in-flight attempt, and can be zero if execution never began. Retain completed attempt errors; if an active attempt was interrupted, append its attempt number, an interruption error type such as CancelledError, and the sanitized reason. Cancellation during a retry wait does not fabricate the next attempt. Finalize the tool-result message with error true and a consistent err_msg; the serialized ToolMessage has status error.

Every finalized tool-result content string encodes a JSON object. The serialized ToolMessage's status and the result envelope's status are framework/model-visible fields inside message_data; they do not add a database status column. message_ts identifies row creation, not a separate execution-completion timestamp.

## Persistence rules

Persist the accepted Requests row, its human message, and initial assistant placeholder together before output delivery or tool execution. Rejected or first-startup-failed calls leave no conversation records.

Buffer each model message in memory while streaming its text. Save the accumulated serialized message body at model completion, failure, or interruption; do not write every token. Create a separate ai row for every subsequent model invocation.

Save the complete assistant message before tools execute. Reserve one pending tool-result row per logical call in original call order, then update it with the actual middleware-returned ToolMessage. Retries belong to the same logical call and do not produce extra result rows. A newly model-generated blocked call gets its own matching tool-result message.

Save message_data, error, and err_msg consistently in one database change on finalization. A normal terminal assistant response must be persisted before reporting success. Database failure must not be represented as a successfully persisted conversation.

Retry details and unsaved model chunks may remain in memory until finalization. Loss of those buffers in a process crash is accepted for this milestone; no per-attempt durable progress or automatic crash recovery is introduced.

No separate call-start/result-completion timestamp attributes remain. message_ts is the message row's creation timestamp. More detailed tool timing and tool analytics are not part of the confirmed schema.

## Constraints and indexes

Keep all five tables' primary keys and foreign keys, unique Requests.request_uuid, and the required leader-membership relationship.

Requests.provider and model, and Messages.message_type, must be nonblank. message_data must be a JSON object in the corresponding LangChain data format. Requests has no query-text database constraint because query validation occurs before acceptance and text is stored in Messages.

For Messages, error null means pending and requires err_msg null. error false requires err_msg null. error true requires a nonblank err_msg. Finalized tool messages must have a complete tool result and the corresponding framework success/error status.

The previous uniqueness constraint on Reply_ID with LLM_Tool_Call_ID no longer exists because Replies and ToolCalls are removed. Matching each assistant tool request to one result, preserving original call IDs, and preventing duplicate persistence of events are harness responsibilities. A conventional foreign key cannot reference a tool request embedded in an assistant JSON array. Do not impose global uniqueness on provider tool-call IDs.

Primary keys and unique constraints supply their own unique B-tree indexes. Do not duplicate them. Add these ordinary B-tree indexes for the established read path:

| Table | Ordered attributes | Purpose |
| --- | --- | --- |
| Requests | user_id, request_ts, request_uuid | Read one user's requests in deterministic order. |
| Messages | request_id, message_id | Read the request's messages in their recorded order. |

Belongs already has its composite primary-key index. JSONB search indexes and extra tool-reporting indexes are unnecessary for current history replay.

## Retention and deletion

Retain records indefinitely by default. No expiry job, soft-delete flag, or deletion endpoint is implemented by this design document. If an explicit deletion is performed, use these relationships:

| Child reference | On parent deletion | Reason |
| --- | --- | --- |
| Requests.user_id to Users | CASCADE | Delete the user's requests and all dependent messages. |
| Messages.request_id to Requests | CASCADE | Messages belong to the deleted request. |
| Belongs.user_id to Users | CASCADE | Remove memberships when leadership constraints allow user deletion. |
| Belongs.org_id to Organizations | CASCADE | Remove the deleted organization's memberships; leave user chat history intact. |
| Organizations.leader_id to Users | RESTRICT | Reassign leadership or delete affected organizations before deleting their current leader. |
| Organizations.(leader_id, org_id) to Belongs.(user_id, org_id) | RESTRICT | Prevent removing the current leader's membership. |

Treat identifiers as immutable and use NO ACTION for parent identifier updates. The leader-membership foreign key is deferrable for the organization-creation insertion check; deletion restrictions remain immediate.

Deleting a non-leading user cascades through Requests, Messages, and Belongs without a separate history purge. If that user leads an organization, reassign it to another current member or explicitly delete the organization first. Otherwise user deletion is rejected and its cascades roll back. User deletion does not implicitly delete organizations.

A conversation-only purge can delete that user's Requests as a unit and cascade through Messages. Do not expose arbitrary message deletion as a history-editing feature; removing a tool request or result can break the provider's message sequence.

## Choices not used, and why

| Alternative | Decision and reasoning |
| --- | --- |
| Separate Replies and ToolCalls payload tables | Superseded by the confirmed Messages table, which holds all conversation-message kinds in LangChain's data format and simplifies replay. |
| Request_Context in Requests | Removed. Store the query once in the human-message row. |
| reply_metadata as a separate attribute | Removed. Metadata is part of the canonical message_data. |
| A second full serialized message snapshot beside text/tool payload columns | Rejected duplication. Serialized message_data is now the primary storage location, not a second copy. |
| The earlier Context table with request-local Turn_Id and separate tool-call rows | Superseded by global integer message_id values attached to request_id. |
| UUIDs for every internal message row | Retain compact integer request_id and message_id keys, with a distinct public request_uuid. |
| Sorting requests by UUID alone | request_ts establishes request order; request_uuid only breaks timestamp ties. |
| Sorting messages by provider IDs or tool completion time | Allocate message_id in logical message order before concurrent tool execution can reorder completion. |
| Time-of-day-only timestamp columns | Use timestamptz to retain the full instant. |
| Status enums and separate partial/running states | Use nullable error and err_msg. Save interrupted content as a finalized errored message. |
| Status or error on Requests | Requests records only accepted metadata; generation outcomes belong to Messages. |
| One message row per token or retry attempt | Buffer model output and store one logical result per tool call. Retain attempt history in the tool-result content. |
| attempt_no as a database attribute | Not required; attempt numbers remain inside the result envelope. |
| Separate tool-call start/result timestamp columns | The confirmed Messages schema has message_ts only. It does not promise per-tool duration reporting. |
| Periodic writes for every streamed token | Buffer and finalize at completion, failure, or interruption. |
| A Tools table | Use the code-defined runtime tool registry. |
| LangGraph checkpoint tables | Store and reconstruct conversation messages in application tables rather than a second persistence system. |
| Organization-partitioned chat history | Maintain one conversation per user across memberships. |
| APIKeys, encrypted stored credentials, or credential ownership foreign keys | Supply credentials per request without persisting them. |
| Recording empty-query or startup-rejected calls | Return the pre-stream error and leave no conversation rows. |
| Automatic history expiry | Retain history until explicit deletion. |
| Requiring a separate history purge before ordinary user deletion | User deletion cascades through Requests and Messages; current leadership references still require reassignment or organization deletion. |
| sign_in_ts and sign-in history | Store sign_up_ts once at user creation. |
| Nullable leaders or clearing a leader during membership deletion | leader_id is required; reject deleting the current leader's membership. |
| Allowing a leader outside the organization | Enforce the composite membership foreign key. |
| A parent-reply foreign key and dedicated tool-result columns | Not part of the confirmed Messages attributes. The harness validates tool request/result correlation inside serialized messages. |

## Implementation boundary

The confirmed Requests and Messages attribute sets supersede the previous schema. Their serialized storage also preserves non-text message content when returned, without a second full-message copy. Cross-provider/model compatibility still depends on the relevant integration and is a harness concern, not a guarantee made by serialization.

Implementation requires migrations, serializer/deserializer integration, persistence, and outcome validation. This document supplies their design and does not create tables or execute deletions.

## Technical references

Identity columns and referential actions use [PostgreSQL 16 CREATE TABLE](https://www.postgresql.org/docs/16/sql-createtable.html) and [PostgreSQL 16 constraints](https://www.postgresql.org/docs/16/ddl-constraints.html). The message representation and restoration follow LangChain's [message_to_dict implementation](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/messages/base.py) and [messages_from_dict implementation](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/messages/utils.py).
