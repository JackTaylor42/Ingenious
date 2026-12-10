# Database implementation

> Use the [custom-role change plan](custom_roles.md#data-and-authorization) for the planned roles table, visibility arrays, organization rebuild, and task-source behavior.


## Scope and authority

This document records the final PostgreSQL 18 schema and database module design for the chat prototype. [AGENTS.md](../../AGENTS.md) supplies the approved prototype boundaries; [database contracts](../archive/db_description.md) describe storage behavior. [Server and chat implementation](server_chat.md) defines the request lifecycle and complete production function catalog.

The schema contains nine tables: users, sessions, credentials, organizations, belongs, messages, meetings, tasks, and tasks_history. Chat uses Users and directly owned Messages; API requests exist only as safe log metadata. Organization, meeting, and task tables retain their agreed constraints. Their implemented management APIs and manual summary writer are specified in information.md and zoom.md; this document records their database ownership and source-history rules. SQL identifiers are unquoted lowercase names.

## Files and responsibilities

Paths are relative to the repository root. Runtime Python files live under core/utils/db; SQL setup remains under core/db; this directory contains design documentation only.

| File | Responsibility |
| --- | --- |
| core/db/create.sql | Create the named database, connect to it, and create all types, tables, constraints, indexes, and the development identity |
| core/db/delete.sql | Drop the named application database from a maintenance connection; fail if connections remain |
| core/utils/db/users.py | Account creation/login reads, existence checks, and deletion SQL |
| core/utils/db/sessions.py | Session lookup/row lock by user_id, upsert, refresh, and deletion |
| core/utils/db/credentials.py | Credential reads, ordered group locks, upsert, shared update/deletion |
| core/utils/db/harness_db.py | Conversation reads and ordered prepared-row writes using caller-owned connections |
| core/archive/db_description.md | Database behavioral contracts |
| core/bin/create_db.sh | Load source.sh, derive the maintenance connection from DATABASE_DSN, and execute create.sql through psql |
| core/bin/delete_db.sh | Load source.sh, derive the maintenance connection from DATABASE_DSN, and execute delete.sql through psql |
| core/implementation/database.md | Final database schema and design |
| core/implementation/server_chat.md | Final runtime filesystem, function catalog, and server/chat design |

The utils.db directory is a Python namespace package without __init__.py. Database modules use parameterized SQL and native psycopg JSONB adaptation where needed. They import no handlers, information helpers, common authentication, harness modules, or main. insert_task calls snapshot insertion functions within its own module.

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
| password_hash | text | Required salted scrypt hash; no default |
| sign_up_ts | timestamptz | Explicit account creation time |

password_hash stores `scrypt$131072$8$1$<salt_hex>$<hash_hex>` with a random 16-byte salt and 64-byte derived hash. Calculation preserves UTF-8 characters and uses a 256 MiB memory allowance. The admin seed stores only the encoded hash generated once by the runtime hash_password function. No plaintext password or additional provisioning system is stored.

### sessions

| Column | Type | Constraint or default |
| --- | --- | --- |
| session_id | integer | Identity primary key |
| user_id | integer | UNIQUE; references users.user_id ON DELETE CASCADE |
| ticket | text | SHA-256 hash of the random login ticket |
| start_time | timestamptz | Most recent successful login time |
| end_time | timestamptz | Current expiration time |

All fields are required with no defaults other than identity. Login uses ON CONFLICT (user_id) DO UPDATE to replace the ticket and both times while preserving session_id. Authentication locks the user_id row and compares its stored ticket hash before capturing UTC time. Valid requests refresh only end_time using GREATEST(end_time, authentication time plus one hour). Expiration and logout delete by user_id only after matching the stored ticket under that same row lock. Session changes commit before domain work or an expired-session 401. The unique user_id constraint supplies its lookup index; add no duplicate index. Account deletion cascades its session.

### credentials

| Column | Type | Constraint or default |
| --- | --- | --- |
| user_id | integer | References users.user_id ON DELETE CASCADE |
| issuer | text | Backend supplies zoom |
| issuer_user_id | text | Verified external user ID |
| access_token | text | Current token shared by the identity group |
| refresh_token | text | Current refresh token shared by the identity group |
| access_token_expires_at | timestamptz | Token request start time plus expires_in |
| created_at | timestamptz | DEFAULT clock_timestamp(); reset on reconnect, preserved by shared token refresh |

All columns are NOT NULL. PRIMARY KEY (user_id, issuer) permits one account per issuer per user. The nonunique credentials_issuer_user_idx on (issuer, issuer_user_id) permits multiple users to connect the same Zoom identity. Each user must authorize their own association. Successful connect/refresh replaces token fields on every matching association in one transaction. Group mutations lock existing rows in user_id order FOR NO KEY UPDATE. Definite refresh rejection deletes that group and commits before returning 403. Account deletion cascades only that user's row. App client secrets remain environment-only. See [Zoom](zoom.md) for protocol classification and accepted authorization races.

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

### messages

| Column | Type | Constraint or default |
| --- | --- | --- |
| message_id | integer | Identity primary key |
| user_id | integer | References users.user_id ON DELETE CASCADE |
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
| meeting_zoom_uuid | text, nullable | Actual selected Zoom session UUID; not globally unique |
| meeting_zoom_number | bigint | Recognizable non-PMI Zoom number; frontend validation allows positive integers below 10**11 |
| zoom_occurrence_id | text, nullable | Selected scheduled recurring occurrence; preserve as a string |
| meeting_zoom_link | text | Not unique |
| scheduled_time | timestamptz | Supplied explicitly |
| actual_time | timestamptz, nullable | Actual Zoom start time |
| transcript_status | enum_meeting_file_status | DEFAULT 'pending' |
| summary_status | enum_meeting_file_status | DEFAULT 'pending' |
| meeting_visibility | enum_visibility | Supplied explicitly; no default |
| org_id | integer | References organizations.org_id ON DELETE CASCADE |
| user_id | integer | Historical registrant ID; no foreign key |
| meeting_registered_time | timestamptz | DEFAULT CURRENT_TIMESTAMP |

has_happened remains derived from actual_time IS NOT NULL. The partial unique index meetings_pending_org_zoom_number_unique permits at most one row per (org_id, meeting_zoom_number) while actual_time IS NULL. Completed meetings and registrations in separate organizations do not conflict with that rule. No UUID-only index or legacy-conversion code is added.

For manual retrieval, load organization identity and summary_status alongside meeting access; reject summary_status ready before changing the association/file. In the short association transaction, acquire the existing organization row lock and check for another meeting with the same org_id and actual UUID, excluding the selected meeting_id and without filtering by file statuses. Reject a match with 409 and Zoom session is already assigned to another meeting in this organization. without mutations. Retries on the same meeting and reuse across organizations remain allowed. After this check succeeds, save the verified meeting_zoom_uuid, actual_time, and transcript_status pending in that transaction. Release the organization lock before summary retrieval or file writing. After saving its file, commit ready, or attempt error on failure. A separate process-local meeting guard owns the whole retrieval; it does not require a persistent database lock or new table. Manual APIs derive org_id from the internal meeting ID rather than requiring it from the frontend.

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

## Manual summary storage and source histories

POST /meetings/summary uses the existing nine-table schema. The extraction request requires request-only args.timezone: the handler converts stored actual_time using zoneinfo.ZoneInfo and supplies its local calendar date to the model. Keep actual_time as its existing timestamptz instant and due_date as date. Do not store the supplied timezone, add a column/table, or convert due dates again when reading for other users. Topics and decisions are string lists in SUMMARY_DIRECTORY/{meeting_id}.json, not new columns. The final file also stores people_mentioned and not_applied, with roster-verified user IDs, usernames, first names, and last names. It stores no created tasks or error_reason. The temporary tool file at TMP_DATA_DIRECTORY/summary/{submitted_meeting_id}.json (relative settings resolve under core/) includes all proposed task fields and is separate from the final artifact.

For every applicable grouped project outcome, insert one tasks row with the meeting's org_id, then one complete tasks_history row with meeting_id as source, editor NULL, status incomplete, inherited meeting visibility, and the submitted name, overview, due date, to_dos, and assignee IDs. due_date remains PostgreSQL date, with no time/timezone; to_dos remains ordered text[] without per-step IDs or states; concrete grouped actions can retain their source-supported owners and individual deadlines in this text. A group uses the combined matched responsible user IDs and an explicitly stated overall deadline or null. Let existing identity and timestamp defaults apply. The writer does not match/update existing tasks. insert_task(connection, org_id, by_meeting, source_id, snapshot) inserts the stable row and awaits its initial history. It delegates to insert_meeting_snapshot for by_meeting true, otherwise insert_manual_snapshot; source_id is respectively the meeting or editor ID. set_meeting_summary_status updates the selected meeting. These SQL functions return database results without committing or deciding permissions.

Reload current organization membership before applying results. Unknown IDs fail the extraction. Under executives-only meeting visibility, a task with any Member assignee is skipped into not_applied; other eligible tasks are inserted. Skipped tasks get no database IDs. Store exactly task_name, overview, to_dos, due_date, and expanded assignees in not_applied, with no task/history IDs. Zero created tasks is a successful ready result when extraction is otherwise valid.

One handler-owned transaction locks the organization, reloads the roster, writes the final JSON, inserts all applicable tasks/histories, then sets summary_status ready and commits. On failure, roll back all task/history inserts and attempt summary_status error in a separate transaction. A final file may remain after database failure; no file rollback or cross-resource atomicity is promised. Summary generation and transcript retrieval share process-local meeting_guards by meeting_id. The final summary transaction locks the organization; no database lock is held during model execution. Cross-process/crash coordination remains excluded.

An unavailable file when transcript_status was ready instead changes transcript_status to error and leaves summary_status unchanged. Pending/error source statuses reject without status changes. summary_status ready rejects further extraction and transcript replacement. No new status value, processing flag, error-detail column, migration, or schema reset is introduced.

Created tasks continue to use their latest snapshots in meeting reads. load_meeting_related_tasks includes current assignee person objects, retaining historical missing-user IDs and shared ordering, rather than querying names once per task. Stored people_mentioned and skipped-task names remain generation-time snapshots and need no current-users query.

## Name normalization

Store user_name, first_name, last_name, and org_name in lowercase on insertion and update. Normalize names in the calling handler/provisioning code before passing them to database functions; information organization creation/search uses Python lowercase and strips surrounding whitespace. SQL helpers store/search the supplied normalized values and do not repeat normalization. Already lowercase seed literals need no redundant conversion.

Plain UNIQUE constraints compare stored values; they do not normalize arbitrary direct SQL. Manual provisioning and fixtures follow the same lowercase rule. Account handlers normalize names before creation/login SQL; no separate to_lower helper is needed. This rule excludes meeting_title, enum labels, prompts, and serialized messages. No extra nonblank or length constraint applies to names beyond the declared user_name limit.

## Leadership constraints

The organizations_leader_membership composite foreign key requires the current leader to belong to the organization. It is deferrable, immediate by default, and immediately restricts removal of the referenced membership.

The Executive position is enforced by API code, not a trigger. Organization creation inserts the leader's Executive membership. Member-role changes reject the current Leader as a target. Leadership transfer promotes the recipient to Executive before changing leader_id in the same transaction; the former Leader remains Executive. Removal, departure, and account deletion reject a current Leader.

Existing Information mutation handlers lock the organization row FOR NO KEY UPDATE before final permission/current-state validation and hold it through commit or rollback. Manual Zoom association uses its separately documented short lock. The summary writer shares meeting_guards with source retrieval and locks the organization only for final application, never across model execution. It does not recheck actor authority after the model call. Other participating mutations in that organization wait; ordinary reads and previews do not acquire the lock. Database functions receive the caller's connection. Direct SQL and future processing writers must preserve the same leadership rules; the database no longer independently checks the Executive position. The former check_executive_leader function and both Executive-leader triggers are removed.

Creating an organization requires a transaction that explicitly defers only organizations_leader_membership, inserts the organization with its real existing leader, and inserts that leader's Executive membership using the returned org_id. Commit validates membership existence; the API supplies the correct position.

Deleting a current leader or their referenced membership is restricted. Deleting an organization removes its memberships, meetings, and tasks; task deletion removes its history. Deleting a user removes their session, messages, credentials, and ordinary memberships. Historical meeting registrants, source meeting IDs, editor IDs, and assignee arrays are preserved. Referenced-key updates do not cascade; IDs are treated as immutable.

## Indexes

| Index | Columns | Purpose |
| --- | --- | --- |
| messages_user_message_idx | messages(user_id, message_id) | Read a user's conversation in admitted message order |
| tasks_history_task_history_idx | tasks_history(task_id, task_history_id) | Select the latest task snapshot |

Primary and unique keys supply their own indexes. Application SQL names columns rather than these index names; PostgreSQL selects indexes when useful. Chat reads filter user_id and order by message_id alone. There are no duplicate key indexes or JSONB analytics/search indexes.

## Database function table

All database functions take an existing connection. They never borrow, commit, roll back, or close it; the caller owns its transaction and lifetime.

| Function | File | Inputs | Database work | Result |
| --- | --- | --- | --- | --- |
| insert_user | users.py | Connection, normalized names, password hash, signup time | Insert on username conflict DO NOTHING | New ID or null |
| load_user_password | users.py | Connection, normalized username | Read user_id and password_hash only | Internal row or null |
| load_session | sessions.py | Connection, user_id | User session FOR UPDATE read | ticket and end_time row or null |
| upsert_session | sessions.py | Connection, user_id, ticket hash, start/end times | Insert or update on user_id conflict | None |
| refresh_session | sessions.py | Connection, user_id, requested end | Locked-user GREATEST update | None |
| delete_session | sessions.py | Connection, user_id | Locked-user deletion | Affected count |
| check_user | users.py | Connection, user_id | Parameterized user-existence read | Boolean |
| load_user_messages | harness_db.py | Connection, user_id | Read Messages directly by user_id | Rows ordered by message_id ascending alone |
| save_messages | harness_db.py | Connection, user_id, ordered prepared row dictionaries | Ordered message inserts with Jsonb(message_data) | Message IDs in input order before caller commit |

Pure conversion lives in core/utils/harness/agent.py. db_message accepts a finalized HumanMessage, AIMessage, or ToolMessage and a record timestamp, preserves the complete message_to_dict envelope, validates standard JSON serialization, and returns message_type, message_data, message_ts, error, and err_msg. tool_error_description preserves actual nonblank text, JSON-encodes nonempty structured content, or returns NULL without inventing a diagnosis. Neither converter performs database I/O. Database modules have no project-module imports.

validate_api_request generates a UUID string before JSON parsing, authenticates protected calls and commits session changes in a short pool context, and logs only correlation ID, fixed operation, verified user ID, and UTC arrival time. Creation/login/logout use session-independent parsing helpers before their handler-owned credential logic; the common parser serves the other protected calls and returns user_id and args. Neither inserts a Request or audits args as JSONB. Chat validates its prompt, takes the user guard with that ID, rechecks user existence, and saves its HumanMessage under user_id before reading history. Native HumanMessage.id remains the correlation string; it never orders history.

Initial input and final generated batches commit separately while the same user guard is held. Finalization prepares canonical rows before acquisition, inserts only the current generated suffix in one atomic batch, and commits before reporting completion. There are no save retries, cancellation shields, compensating deletes, or commit readback. Invalid/busy calls produce no messages; previously committed input survives later failure. Only chat writes Messages.

The five credential SQL helpers take caller-owned connections and never commit or make HTTP/permission decisions. Ordered group locks remain held through refresh and shared persistence. A definite refresh rejection deletes only that issuer/identity and commits before the caller raises 403. Temporary failures roll back. Connection upsert and shared token replacement are one transaction; reconnecting resets only that user/issuer row’s created_at; shared token updates preserve other rows’ timestamps.

## Item SQL and access boundaries

The complete organization/member/task/meeting SQL catalog is in [information.md](information.md). load_users replaces the old displayed-person query name; load_user_password reads login fields. list_organization_members and list_user_organizations return identity data plus one effective position, already ordered by SQL. insert_organization inserts both the organization and its initial Executive leader membership in one caller transaction.

load_task_row reads stable task identity/org_id; load_task_detail reads the latest full snapshot/org_id. load_meeting_row returns stored meeting columns; load_meeting_detail returns display metadata/org_id. Single-item loaders, task histories, and history counts take an item ID without org_id. Read access helpers derive organization from that row. Ordinary mutation helpers first lock frontend org_id, match stored ownership, check Executive authority, and then load needed details. There are no require_task/require_meeting wrappers.

load_organization_tasks keeps optional meeting_id, assignee_id, and task_visibility filters and returns preview fields only. load_meeting_related_tasks returns current linked task previews, expanded assignees, and created_by_meeting by comparing the earliest overall and earliest linked snapshot IDs. Neither query returns overview/to_dos; full details are fetched separately when preparing writes. History joins expose meeting_visibility and meeting_title without redundant source org_id.

set_zoom_transcript_status(connection, meeting_id, status) updates exactly one meeting using WHERE meeting_id = %s and returns the affected count. It takes an integer, not an array. set_meeting_summary_status has the same single-item pattern. SQL functions make no permission decisions and do not commit.

## Meeting and task consumption rules

The implemented meeting/task APIs use the ownership and latest-snapshot rules below. Task matching and incoming updates to existing tasks remain future work; the current summary writer creates new tasks only.

- One meeting row starts as an upcoming registration with a nullable actual UUID. The Zoom add API verifies the connected host, organization authority, visibility, and selected scheduled entry. Manual retrieval later associates a verified actual session; it does not infer an exact recurring occurrence from that session. Reused numbers and links remain allowed under the pending organization/number rule.
- Display meeting time with COALESCE(actual_time, scheduled_time). Derive transcript filenames from meeting_id rather than storing them.
- Current task state is the highest task_history_id for that task. Select the latest snapshot before filtering visibility or assignees. Its visibility governs the whole task, all older history, and related chunks; older public snapshots cannot provide a fallback. Tasks without history have no effective visibility and are excluded from visibility-filtered reads.
- For deferred task-matching/update work, compare incoming meeting actual_time with the current snapshot's task_history_ts. Skip the update if the snapshot is newer; otherwise append a full snapshot subject to source uniqueness. A task without history has no prior cutoff. Missing actual_time has no scheduled_time fallback for this comparison.
- Known limitation: delayed processing can skip newer meeting evidence when an earlier meeting's snapshot was created after that newer meeting occurred. Snapshot ID order and this creation-time cutoff are the agreed rules.
- Current organization membership and role determine authorization. Historical assignment IDs do not grant access; departure, demotion, or visibility changes preserve earlier snapshots.

## Database setup and development identity

PostgreSQL 18 and psql are user-provisioned. A running instance and a login role such as ingenious with CREATEDB permission are prerequisites. The user supplies DATABASE_DSN with host, port, application dbname, user, and authentication; TEST_DATABASE_DSN identifies a separate initialized test database and is never replaced by the application DSN.

Both database shell scripts first source core/bin/source.sh. Both use Bash to extract host, port, dbname, and user from the space-separated keyword-format DATABASE_DSN and pass explicit host, port, username, and database-name flags to psql. Their initial connection uses dbname=postgres. Extracted values must be unquoted and contain no spaces; an optional password setting is passed through PGPASSWORD, otherwise authentication comes from the environment. Neither invokes Python. Creation has no custom target blacklist; deletion retains the rejection of postgres, template0, and template1 as targets. Both execute the existing SQL through psql with ON_ERROR_STOP set by the SQL file, suppress raw output, and report fixed success/failure text without connection values or raw exceptions.

CREATE DATABASE runs outside a transaction. After connecting to the new database, create.sql creates the schema and development identity in one transaction. The seed defers only organizations_leader_membership, inserts user_name admin, first_name ingenious, last_name admin, organization ingenious, and the user's Executive membership and leadership. Generated IDs link those records; a fresh database gives the dev user ID 1. The seed stores the precomputed scrypt hash required for admin login. Additional users are created through POST /users/create; duplicate normalized usernames return 409 without changing the existing account.

Creation fails if the database already exists. Schema failure may leave the newly created database without the rolled-back schema; there is no automatic destructive cleanup. delete.sql drops the entire named database after backend connections close and does not terminate sessions automatically. Server startup never executes setup SQL. Changes to create.sql apply to fresh creation; existing databases are not automatically altered. User commands are documented in [core/README.md](../README.md).

## Excluded designs

- Separate identity/chat databases or required schemas; extra tables beyond the agreed nine; migration runners, setup.py, numbered migrations, migration-history tables, standalone seed programs, and startup schema execution.
- Additional identity/profile or conversation-purge APIs beyond the implemented account endpoints; automatic user creation during chat/authentication or automatic organization deletion with its leader.
- UUID primary keys or request_uuid; gap-free IDs; duplicated user/org ownership on Messages; conversation partitioning by organization; admission-order columns.
- Requests outcome/status fields, provider/model/key fields, APIKeys/Tools tables, backend routing tables, encrypted-key storage, or additional API-argument constraints.
- Separate Context, Replies, ToolCalls, Assignments, checkpoint, transcript, embedding, durable-job, crash-recovery, or analytics stores.
- Parent-message links, request-local turn keys, global provider tool-call uniqueness, tool-result-to-AI foreign keys, or separate copies of native message payloads.
- Per-token/attempt message rows, pending placeholders, partial-result/status enums, durations, per-attempt tracking, message expiry, soft deletion, and sign-in history. Session expiration is separately required by the sessions contract.
- JSON object/type consistency checks, duplicate reply/tool columns, fabricated error explanations, and credential scanning/redaction of stored content.
- Task visibility on tasks, independently permissioned older snapshots, evidence-time ordering, an evidence timestamp, a current-snapshot pointer, or separate assignee state.
- Foreign keys that erase historical registrants, editors, assignees, or source meeting IDs; unique task names, meeting room numbers, or join links.
- A Leader enum/flag, nullable or placeholder leaders, nonmember/Member leaders, duplicate indexes, and new common database helpers without callers.
- Stream, timeout, queue, fallback-candidate, or SSE bookkeeping in the schema. Transient queue items are never stored as Messages.


## Current Zoom setup and exclusions

Connection/access, registration, manual transcript retrieval, and manual summary extraction are implemented as specified in [zoom.md](zoom.md). The complete decisions and excluded alternatives are in [zoom_description.md](zoom_description.md). Current setup uses explicit database reconstruction through create.sql; old transition scripts are historical, not an extra prerequisite.

- Decided to not add a stored has_happened Boolean; derive it from actual_time.
- Decided to not add global UUID uniqueness, an unused UUID-only index, a host-ID column, or a durable meeting-guard table.
- Decided to not add legacy UUID conversion, identifier backfill, conflict-repair code, or migrations for this prototype reconstruction.
- Decided to not allow two different internal meetings in one organization to share an assigned actual UUID; check under the existing organization lock rather than adding a new schema constraint.

## Excluded manual summary schema choices

- Decided to not add decisions columns, new task tables/statuses, a timezone-bearing due date, stored request timezone, or structured/per-step to-do records. The named request timezone affects date interpretation only.
- Decided to not identify generated snapshots as manual edits or commit individual task creations separately.
- Decided to not store applied-task copies, generic diagnostics, or error_reason in the final summary file.
- DO NOT add task matching, distributed coordination, filesystem rollback, or schema reconstruction for this feature. Summary generation uses the existing shared meeting guard.
