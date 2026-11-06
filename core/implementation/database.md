# Database implementation

The approved [request parsing and logging plan](request_logging.md) supersedes this document's Requests table, indirect message ownership, request indexes, save_request function, and audit-before-action rules. This document otherwise describes the existing implementation baseline. The planned schema uses direct Messages.user_id ownership and logging-only API requests; the Zoom Credentials addition is specified in [zoom.md](zoom.md).

## Scope and authority

This document records the final PostgreSQL 18 schema and database module design for the chat prototype. [AGENTS.md](../../AGENTS.md) supplies the approved prototype boundaries; [database contracts](../archive/db_description.md) describe storage behavior. [Server and chat implementation](server_chat.md) defines the request lifecycle and complete production function catalog.

The schema contains eight tables. Chat uses Users, Requests, and Messages. Organization, meeting, and task tables retain their agreed constraints, but their management APIs and processing code are outside this milestone. SQL identifiers are unquoted lowercase names.

## Files and responsibilities

Paths are relative to the repository root. Runtime Python files live under core/utils/db; SQL setup remains under core/db; this directory contains design documentation only.

| File | Responsibility |
| --- | --- |
| core/db/create.sql | Create the named database, connect to it, and create all types, tables, constraints, indexes, and the development identity |
| core/db/delete.sql | Drop the named application database from a maintenance connection; fail if connections remain |
| core/utils/db/common.py | Shared existing-user check and generic API request recording |
| core/utils/db/harness_db.py | Conversation reads and ordered prepared-row writes using caller-owned connections |
| core/archive/db_description.md | Database behavioral contracts |
| core/bin/create_db.sh | Load source.sh, derive the maintenance connection from DATABASE_DSN, and execute create.sql through psql |
| core/bin/delete_db.sh | Load source.sh, derive the maintenance connection from DATABASE_DSN, and execute delete.sql through psql |
| core/implementation/database.md | Final database schema and design |
| core/implementation/server_chat.md | Final runtime filesystem, function catalog, and server/chat design |

The utils.db directory is a Python namespace package without __init__.py. Both Python database modules have no project-module imports and use parameterized SQL with native psycopg JSONB adaptation. Neither imports utils.harness, utils.verify, handlers, or main.

## Enum types

| Type | Values | Columns |
| --- | --- | --- |
| enum_position | Member, Executive | belongs.position |
| enum_visibility | executives, all | meetings.meeting_visibility, tasks_history.task_visibility |
| enum_task_status | incomplete, complete | tasks_history.status |
| enum_meeting_file_status | pending, ready, error | meetings.transcript_status, meetings.summary_status |

Types are declared before their tables. all means current approved members of the owning organization; executives restricts access to its Executives. Meeting visibility and task visibility are independent.

## Database schema

Every identity below is integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY. Each table has its own sequence starting at one. IDs need not be gap-free and historical identifiers must not be reused. Unless explicitly marked nullable, every column is NOT NULL; defaults exist only where stated.

### users

| Column | Type | Constraint or default |
| --- | --- | --- |
| user_id | integer | Identity primary key |
| user_name | varchar(30) | UNIQUE; no default |
| first_name | text | No default |
| last_name | text | No default |
| sign_up_ts | timestamptz | Explicit account creation time |

### organizations

| Column | Type | Constraint or default |
| --- | --- | --- |
| org_id | integer | Identity primary key |
| org_name | varchar | UNIQUE; no declared length limit |
| leader_id | integer | References users.user_id ON DELETE RESTRICT |
| register_ts | timestamptz | Explicit organization creation time |

The composite foreign key (leader_id, org_id) references belongs(user_id, org_id), with ON DELETE RESTRICT and DEFERRABLE (immediate by default). The API enforces that the leader is an Executive member of that organization.

### belongs

| Column | Type | Constraint or default |
| --- | --- | --- |
| user_id | integer | References users.user_id ON DELETE CASCADE |
| org_id | integer | References organizations.org_id ON DELETE CASCADE |
| position | enum_position | Supplied explicitly; no default |

PRIMARY KEY (user_id, org_id) permits one membership per user/organization pair. Positions belong to memberships, so one user may have different positions in different organizations. Multiple Executives are allowed; leadership is represented only by organizations.leader_id.

### requests

| Column | Type | Constraint or default |
| --- | --- | --- |
| request_id | integer | Identity primary key |
| user_id | integer | References users.user_id ON DELETE CASCADE |
| request_api_name | text | Supplied by the handler; chat for POST /chat |
| request_args | jsonb | Parsed API arguments; no extra shape constraint |
| request_ts | timestamptz | Captured at handler entry |

These are the only five columns. Requests records API input independently of chat admission or outcome. It supplies the guard owner and serialized HumanMessage ID; it does not determine conversation order.

### messages

| Column | Type | Constraint or default |
| --- | --- | --- |
| message_id | integer | Identity primary key |
| request_id | integer | References requests.request_id ON DELETE CASCADE |
| message_type | text | CHECK IN ('human', 'ai', 'tool') |
| message_data | jsonb | Complete native message_to_dict envelope, including type and data |
| message_ts | timestamptz | Message-record creation time |
| error | boolean | Explicit outcome |
| err_msg | text, nullable | CHECK (error OR err_msg IS NULL) |

Successful messages have NULL err_msg. Error messages may lack an explanation. JSONB enforces valid JSON, without an additional object-shape or embedded-type consistency check. Native content blocks and metadata remain intact; one row stores one finalized message, never one stream delta.

### meetings

| Column | Type | Constraint or default |
| --- | --- | --- |
| meeting_id | integer | Identity primary key |
| meeting_title | text | No default or declared length limit; empty text allowed |
| meeting_zoom_uuid | text | Globally UNIQUE Zoom instance identifier |
| meeting_zoom_number | bigint | Not unique |
| meeting_zoom_link | text | Not unique |
| scheduled_time | timestamptz | Supplied explicitly |
| actual_time | timestamptz, nullable | Actual Zoom start time |
| transcript_status | enum_meeting_file_status | DEFAULT 'pending' |
| summary_status | enum_meeting_file_status | DEFAULT 'pending' |
| meeting_visibility | enum_visibility | Supplied explicitly; no default |
| org_id | integer | References organizations.org_id ON DELETE CASCADE |
| user_id | integer | Historical registrant ID; no foreign key |
| meeting_registered_time | timestamptz | DEFAULT CURRENT_TIMESTAMP |

The file statuses are independent, including summary ready while transcript is not ready. For transcript_status, ready means the transcript file was saved and is available. For summary_status, ready means both summary generation and task processing are complete; file availability alone is insufficient. error means the corresponding download or processing failed. There are no cross-column transition constraints or retry/error-detail fields.

### tasks

| Column | Type | Constraint or default |
| --- | --- | --- |
| task_id | integer | Identity primary key |
| org_id | integer | References organizations.org_id ON DELETE CASCADE |

Tasks stores stable identity and ownership. All changing state, including task_visibility, belongs to tasks_history.

### tasks_history

| Column | Type | Constraint or default |
| --- | --- | --- |
| task_history_id | integer | Identity primary key |
| task_id | integer | References tasks.task_id ON DELETE CASCADE |
| meeting_id | integer, nullable | Historical source meeting ID; no foreign key |
| editor | integer, nullable | Historical user_id of a manual editor; no foreign key |
| task_name | text | CHECK (btrim(task_name) <> '') |
| status | enum_task_status | Supplied explicitly; no default |
| task_visibility | enum_visibility | Supplied explicitly; no default |
| overview | text | Empty text allowed |
| due_date | date, nullable | No default |
| to_dos | text[] | DEFAULT ARRAY[]::text[] |
| assignees | integer[] | DEFAULT ARRAY[]::integer[]; historical user IDs without foreign keys |
| task_history_ts | timestamptz | DEFAULT clock_timestamp(); insertion time rather than transaction start |

UNIQUE (task_id, meeting_id) permits at most one snapshot per task/source meeting. Ordinary NULL semantics permit multiple manual snapshots. The named check tasks_history_source_required uses CHECK (num_nonnulls(meeting_id, editor) = 1): meeting-created snapshots supply only meeting_id; manual snapshots supply only editor. Both absent and both present are rejected.

Each row is a complete snapshot, including all assignees. to_dos stores descriptions without separate completion states. Processing code validates source organization, editor authorization, and current assignee eligibility and removes duplicate assignee IDs. Historical IDs confer no current permission.

## Name normalization

Store user_name, first_name, last_name, and org_name in lowercase on insertion and update. Normalize names in the calling handler/provisioning code before passing them to database functions; information organization creation/search uses Python lowercase and strips surrounding whitespace. SQL helpers store/search the supplied normalized values and do not repeat normalization. Already lowercase seed literals need no redundant conversion.

Plain UNIQUE constraints compare stored values; they do not normalize arbitrary direct SQL. Manual provisioning and fixtures follow the same lowercase rule. The current chat runtime checks integer IDs and has no name-based writer or search, so it needs no separate to_lower helper. This rule excludes meeting_title, enum labels, prompts, and serialized messages. No extra nonblank or length constraint applies to names beyond the declared user_name limit.

## Leadership constraints

The organizations_leader_membership composite foreign key requires the current leader to belong to the organization. It is deferrable, immediate by default, and immediately restricts removal of the referenced membership.

The Executive position is enforced by API code, not a trigger. Organization creation inserts the leader's Executive membership. Member-role changes reject the current Leader as a target. Leadership transfer promotes the recipient to Executive before changing leader_id in the same transaction; the former Leader remains Executive. Removal, departure, and account deletion reject a current Leader.

Every organization-owned API mutation locks the organization row FOR NO KEY UPDATE before reading permissions or current task state, holding it through commit or rollback. Other participating mutations in that organization wait; ordinary reads and previews do not acquire the lock. Database functions receive the caller's connection. Direct SQL and future processing writers must preserve the same leadership rules; the database no longer independently checks the Executive position. The former check_executive_leader function and both Executive-leader triggers are removed.

Creating an organization requires a transaction that explicitly defers only organizations_leader_membership, inserts the organization with its real existing leader, and inserts that leader's Executive membership using the returned org_id. Commit validates membership existence; the API supplies the correct position.

Deleting a current leader or their referenced membership is restricted. Deleting an organization removes its memberships, meetings, and tasks; task deletion removes its history. Deleting a user removes their requests, messages, and ordinary memberships. Historical meeting registrants, source meeting IDs, editor IDs, and assignee arrays are preserved. Referenced-key updates do not cascade; IDs are treated as immutable.

## Indexes

| Index | Columns | Purpose |
| --- | --- | --- |
| requests_user_request_idx | requests(user_id, request_id) | Locate a user's request records |
| messages_request_message_idx | messages(request_id, message_id) | Join messages to their requests |
| tasks_history_task_history_idx | tasks_history(task_id, task_history_id) | Select the latest task snapshot |

Primary and unique keys supply their own indexes. Application SQL names columns rather than these index names; PostgreSQL selects indexes when useful. Chat reads still order by message_id alone across all matching requests. There are no duplicate key indexes or JSONB analytics/search indexes.

## Database function table

All database functions take an existing connection. They never borrow, commit, roll back, or close it; the caller owns its transaction and lifetime.

| Function | File | Inputs | Database work | Result |
| --- | --- | --- | --- | --- |
| check_user | common.py | Connection, user_id | Parameterized user-existence read | Boolean |
| save_request | common.py | Connection, user_id, API name, submitted args, arrival timestamp | Insert Request using Jsonb(request_args) | Assigned request_id before caller commit |
| load_user_messages | harness_db.py | Connection, user_id | Read chat Requests joined to Messages | Rows ordered by message_id ascending alone |
| save_messages | harness_db.py | Connection, request_id, ordered prepared row dictionaries | Ordered message inserts with Jsonb(message_data) | Message IDs in input order before caller commit |

Pure conversion lives in core/utils/harness/agent.py. db_message accepts a finalized HumanMessage, AIMessage, or ToolMessage and a record timestamp, preserves the complete message_to_dict envelope, validates standard JSON serialization, and returns message_type, message_data, message_ts, error, and err_msg. tool_error_description preserves actual nonblank text, JSON-encodes nonempty structured content, or returns NULL without inventing a diagnosis. Neither converter performs database I/O. Database modules have no project-module imports.

parse_api_input opens one pool.connection() context for user checking and Request insertion. Only after successful context exit does it publish request.state.request_id. Unknown users receive 422 without a Request. Chat validates its prompt afterward; invalid prompts retain the committed Request without Messages.

The chat handler prepares the HumanMessage row before acquiring its write connection, then calls save_messages with a one-row list. A separate connection reads history after the input commit. save_model_response repairs/selects the canonical final messages, captures one datetime.now(UTC) record timestamp, converts all messages before acquisition, and saves the ordered prepared rows through one connection context. An empty batch follows the same caller context. Under the pool's default autocommit=False, successful context exit commits the whole batch; a later insert failure rolls back earlier inserts. Helpers add no nested transaction blocks.

Request recording, initial HumanMessage saving, and the final message batch commit separately. Every message write runs under the user's guard. History filters request_api_name = 'chat' through an inner join, excludes request-only records, and never reconstructs prompts from request_args. Final saving never resaves loaded history. There are no save retries, cancellation shields, compensating deletes, or commit readback.

## Meeting and task consumption rules

These contracts govern future consumers; meeting/task runtime code is outside the chat milestone.

- One meeting row represents one actual Zoom instance. Registration verifies the authenticated registrant is its host and validates organization and visibility. Advance registration and recurring-instance binding are deferred; reused rooms and links remain allowed.
- Display meeting time with COALESCE(actual_time, scheduled_time). Derive transcript filenames from meeting_id rather than storing them.
- Current task state is the highest task_history_id for that task. Select the latest snapshot before filtering visibility or assignees. Its visibility governs the whole task, all older history, and related chunks; older public snapshots cannot provide a fallback. Tasks without history have no effective visibility and are excluded from visibility-filtered reads.
- Compare incoming meeting actual_time with the current snapshot's task_history_ts. Skip the update if the snapshot is newer; otherwise append a full snapshot subject to source uniqueness. A task without history has no prior cutoff. Missing actual_time has no scheduled_time fallback for this comparison.
- Known limitation: delayed processing can skip newer meeting evidence when an earlier meeting's snapshot was created after that newer meeting occurred. Snapshot ID order and this creation-time cutoff are the agreed rules.
- Current organization membership and role determine authorization. Historical assignment IDs do not grant access; departure, demotion, or visibility changes preserve earlier snapshots.

## Database setup and development identity

PostgreSQL 18 and psql are user-provisioned. A running instance and a login role such as ingenious with CREATEDB permission are prerequisites. The user supplies DATABASE_DSN with host, port, application dbname, user, and authentication; TEST_DATABASE_DSN identifies a separate initialized test database and is never replaced by the application DSN.

Both database shell scripts first source core/bin/source.sh. Both use Bash to extract host, port, dbname, and user from the space-separated keyword-format DATABASE_DSN and pass explicit host, port, username, and database-name flags to psql. Their initial connection uses dbname=postgres. Extracted values must be unquoted and contain no spaces; an optional password setting is passed through PGPASSWORD, otherwise authentication comes from the environment. Neither invokes Python. Creation has no custom target blacklist; deletion retains the rejection of postgres, template0, and template1 as targets. Both execute the existing SQL through psql with ON_ERROR_STOP set by the SQL file, suppress raw output, and report fixed success/failure text without connection values or raw exceptions.

CREATE DATABASE runs outside a transaction. After connecting to the new database, create.sql creates the schema and development identity in one transaction. The seed defers only organizations_leader_membership, inserts user_name admin, first_name ingenious, last_name admin, organization ingenious, and the user's Executive membership and leadership. Generated IDs link those records; a fresh database gives the dev user ID 1. Additional users are provisioned through explicit SQL.

Creation fails if the database already exists. Schema failure may leave the newly created database without the rolled-back schema; there is no automatic destructive cleanup. delete.sql drops the entire named database after backend connections close and does not terminate sessions automatically. Server startup never executes setup SQL. Changes to create.sql apply to fresh creation; existing databases are not automatically altered. User commands are documented in [core/README.md](../README.md).

## Excluded designs

- Separate identity/chat databases or required schemas; extra tables beyond the agreed eight; migration runners, setup.py, numbered migrations, migration-history tables, standalone seed programs, and startup schema execution.
- Identity, organization, meeting, task, individual-record deletion, or conversation-purge APIs/helpers in this milestone; automatic user creation or organization deletion with its leader.
- UUID primary keys or request_uuid; gap-free IDs; duplicated user/org ownership on Messages; conversation partitioning by organization; admission-order columns.
- Requests outcome/status fields, provider/model/key fields, APIKeys/Tools tables, backend routing tables, encrypted-key storage, or additional API-argument constraints.
- Separate Context, Replies, ToolCalls, Assignments, checkpoint, transcript, embedding, durable-job, crash-recovery, or analytics stores.
- Parent-message links, request-local turn keys, global provider tool-call uniqueness, tool-result-to-AI foreign keys, or separate copies of native message payloads.
- Per-token/attempt message rows, pending placeholders, partial-result/status enums, durations, per-attempt tracking, expiry, soft deletion, and sign-in history.
- JSON object/type consistency checks, duplicate reply/tool columns, fabricated error explanations, and credential scanning/redaction of stored content.
- Task visibility on tasks, independently permissioned older snapshots, evidence-time ordering, an evidence timestamp, a current-snapshot pointer, or separate assignee state.
- Foreign keys that erase historical registrants, editors, assignees, or source meeting IDs; unique task names, meeting room numbers, or join links.
- A Leader enum/flag, nullable or placeholder leaders, nonmember/Member leaders, duplicate indexes, and new common database helpers without callers.
- Stream, timeout, queue, fallback-candidate, or SSE bookkeeping in the schema. Transient queue items are never stored as Messages.
