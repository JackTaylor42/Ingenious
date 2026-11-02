# Database implementation plan

## Authority and scope

The approved local chat prototype exceptions in ../../AGENTS.md govern explicit create.sql/delete.sql setup and the current conversation/task schema decisions.

[description.md](description.md) defines the eight-table schema, constraints, indexes, and deletion rules. This plan defines explicit database creation/deletion and the placement of runtime database modules. Exact runtime function contracts, message conversion, and request behavior remain specified in ../harness/implementation.md. Requests is now the generic frontend API record with API name and JSONB arguments; request_id supplies ownership without a request UUID. The existing meeting/task tables, integer user and organization IDs, and first_name/last_name fields remain unchanged.

Use PostgreSQL 18 and its native psql client, as approved during implementation. Enum types are named enum_position, enum_visibility (shared by both visibility columns), and enum_status. core/db contains SQL setup files and runtime database modules. core/ is the backend root; db uses a namespace package without __init__.py. Users, Organizations, and Belongs remain in the agreed schema; this does not add identity-management APIs or Python CRUD helpers.

## Planned files

Paths are relative to the repository root. The SQL scripts and runtime database modules below are planned under core/db; exact Python contracts remain in the harness plan.

| File to create | Input | Modify | Output | Responsibility |
| --- | --- | --- | --- | --- |
| core/db/create.sql | PostgreSQL administrative connection and explicitly supplied application database name | Creates the application database, then its eight tables, constraints, and indexes | Complete empty application database, or the native PostgreSQL error | Run explicitly with psql. Database creation happens outside the schema transaction; connect to the new database and create its schema in one transaction. Fail on an existing conflicting database rather than dropping or resetting it. |
| core/db/delete.sql | PostgreSQL administrative connection and explicitly supplied application database name | Drops that entire application database | Database removed, or the native PostgreSQL error | Run explicitly with psql from a maintenance database after application connections have closed. Do not delete individual records, terminate sessions automatically, or target other databases. |
| core/db/common.py | Read connection and user_id | No database writes | check_user returns Boolean | Shared database operations; currently check_user only |
| core/db/harness_db.py | Pool or read connection and request/message inputs | Chat Request/Message reads and writes | save_request, load_user_messages, save_messages outcomes | Plain SQL; use local db_message/tool_error_description before message insertion |

The create script contains the complete schema, not a second copy of runtime queries. Neither script is executed here. Database connection credentials come from runtime configuration or psql connection parameters and are not embedded in these files. PostgreSQL must already be installed and the setup connection must have the required database privileges.

No Python migration runner, package marker, seed program, or migration-history table is planned. Existing users are provisioned separately through SQL before using chat; the chat API only checks their existence.

## Environment setup for database work

From the repository root, source ./core/bin/source.sh in Bash or Zsh before running backend or database-test commands. It activates the shared core/.venv and exports settings from the user's core/.env. The user supplies DATABASE_DSN for the application database and TEST_DATABASE_DSN for a separate test database. The coding agent may load that populated file through source.sh or start.sh for authorized backend commands and tests. It must not inspect, search, diff, or display credential-file contents or resolved secret values, print credential-bearing environment values, or enable shell tracing while loading credentials. Use synthetic temporary settings when verifying changes to the shell scripts themselves.

Use uv sync --project core when dependencies need provisioning. After sourcing, python -m pytest -c core/test/pyproject.toml core/test --database uses the same environment as the server. core/bin/start.sh calls source.sh automatically before launching the API. Detailed shell invocation and optional environment-file arguments are specified in ../harness/implementation.md under Environment setup and launch.

PostgreSQL and its databases must already be running and initialized for connection-based tests. Administrative creation/deletion SQL remains an explicit psql operation against the intended maintenance connection; neither source.sh nor start.sh creates or deletes databases. Backend Python reads exported variables rather than opening .env itself. Do not use the application DATABASE_DSN as a test fallback or print either connection value.

## Schema implementation

### Table definitions

Implement exactly these fields. Names here are logical names from the proposal; consistent unquoted SQL identifiers can use the same names in lowercase.

| Table | Fields |
| --- | --- |
| Requests | request_id: integer generated-always identity primary key; user_id: required integer; request_api_name: required text; request_args: required JSONB; request_ts: required timestamptz |
| Messages | message_id: integer generated-always identity primary key; request_id: required integer; message_type: required text restricted to human, ai, or tool; message_data: required JSONB; message_ts: required timestamptz; error: required Boolean; err_msg: nullable text |
| Users | user_id: integer generated-always identity primary key; first_name: required text; last_name: required text; sign_up_ts: required timestamptz |
| Organizations | org_id: integer generated-always identity primary key; org_name: required varchar; leader_id: required integer; register_ts: required timestamptz |
| Belongs | user_id: integer; org_id: integer; both required and together the primary key; position: required PostgreSQL enum with exactly Member and Executive |
| Meetings | meeting_id: integer generated-always identity primary key; meeting_zoom_uuid: required globally unique text; meeting_zoom_number: required bigint; meeting_zoom_link: required text; scheduled_time: required timestamptz; actual_time: nullable timestamptz; meeting_visibility: required visibility enum without a default; org_id: required integer; user_id: required integer; meeting_registered_time: required timestamptz default CURRENT_TIMESTAMP |
| Tasks | task_id: integer generated-always identity primary key; org_id: required integer; task_visibility: required visibility enum without a default |
| Tasks_history | task_history_id: integer generated-always identity primary key; task_id: required integer; meeting_id: nullable integer; task_name: required nonblank text; status: required task_status enum without a default; overview: required text allowing empty text; due_date: nullable date; to_dos: required text[] default ARRAY[]::text[]; assignees: required integer[] default ARRAY[]::integer[]; task_history_ts: required timestamptz default CURRENT_TIMESTAMP |

Users, Organizations, Requests, Messages, Meetings, Tasks, and Tasks_history each have their own identity sequence starting at one. Belongs retains its composite primary key. Do not require gap-free numbers or reuse deleted IDs; historical references can survive deletion of their source records. All user, organization, and leader references use integer. Generate request_id in PostgreSQL and return it to the handler; no request_uuid column or UUID generation remains. meeting_zoom_uuid is Zoom's text identifier. Use varchar without a length limit; do not invent name length restrictions. Required first_name, last_name, and organization names do not imply an additional nonblank constraint. task_name is explicitly nonblank.

Requests has exactly five columns: request_id, user_id, request_api_name, request_args, and request_ts. The generic frontend envelope is user_id plus args; the handler supplies request_api_name (chat for POST /chat), and request_args stores the parsed args object. Keep the existing user foreign key and validate the user before inserting. Add no default API name, request type enum, extra args-shape constraint, or request UUID. Provider/model routing labels and API keys remain excluded. Runner definitions belong to backend TOML and keys to environment variables. Native serialized message metadata remains unchanged.

Belongs.position is supplied explicitly, without a default, and applies only to that user/organization pair. A user can be Member in one organization and Executive in another. Multiple Executives can belong to one organization. Organizations.leader_id remains the only leadership field; do not add a Leader enum value or a second leadership flag.

Create one PostgreSQL visibility enum containing exactly executives and all, shared by Meetings.meeting_visibility and Tasks.task_visibility. all means approved members of the owning organization. Create the task_status enum containing exactly incomplete and complete. Task visibility is independent of meeting visibility and governs the task's complete history and related task chunks; there is no task_history_visibility.

Each Tasks_history row is a complete snapshot. Store task_name, overview, due_date, status, to_dos, and the complete assignee set there; Tasks holds only stable identity, ownership, and visibility. to_dos contains descriptions without individual completion states. There is no Assignments table or separate task evidence timestamp.

### Constraints and indexes

| Relationship or constraint | Implementation responsibility |
| --- | --- |
| Requests.user_id → Users.user_id | Foreign key; user deletion cascades to requests |
| Messages.request_id → Requests.request_id | Foreign key; request deletion cascades to messages |
| Belongs.user_id → Users.user_id | Foreign key; successful user deletion cascades to memberships |
| Belongs.org_id → Organizations.org_id | Foreign key; organization deletion cascades to memberships |
| Organizations.leader_id → Users.user_id | Foreign key; deletion of a referenced leader is restricted |
| Organizations(leader_id, org_id) → Belongs(user_id, org_id) | Composite foreign key; deferrable, initially immediate; removal of a referenced leader membership is restricted immediately |
| Meetings.org_id → Organizations.org_id | Foreign key; organization deletion cascades to meetings |
| Tasks.org_id → Organizations.org_id | Foreign key; organization deletion cascades to tasks |
| Tasks_history.task_id → Tasks.task_id | Foreign key; task deletion cascades to snapshots |
| Meetings.user_id | Historical integer identifier without a foreign key; user deletion preserves the meeting and registrant ID |
| Tasks_history.meeting_id | Nullable historical integer identifier without a foreign key; meeting deletion preserves the snapshot and meeting ID |
| Tasks_history.assignees | Historical integer array without user foreign keys; user deletion preserves prior snapshots' assignee IDs |
| Zoom meeting instance | UNIQUE (meeting_zoom_uuid), globally rather than scoped to org_id; meeting_zoom_number and meeting_zoom_link are not unique |
| Task snapshot source | UNIQUE (task_id, meeting_id); ordinary null semantics allow multiple manual snapshots without a source meeting |
| Task name | Required nonblank text, enforced with a check such as btrim(task_name) <> '' |
| Visibility and task status | Required enum values supplied explicitly; no defaults |
| Task snapshot arrays | Required to_dos and assignees arrays with empty-array defaults; assignee deduplication and eligibility validation remain runtime responsibilities |
| Task and source organization | No additional history org_id or composite meeting foreign key; correct source association is a runtime responsibility |
| Membership position | Required enum with exactly Member and Executive; the membership primary key remains (user_id, org_id) |
| Leader position | AFTER ROW constraint triggers validate Executive membership on Organizations INSERT or UPDATE OF leader_id and Belongs INSERT or UPDATE OF position; DEFERRABLE INITIALLY IMMEDIATE; both lock the affected organization with FOR NO KEY UPDATE before a fresh role read; reject a surviving organization's non-Executive leader |
| Referenced-key updates | No automatic update cascade; identifiers are treated as immutable |
| Message body | Store the complete LangChain message_to_dict representation, including outer type and data body; JSONB requires valid JSON, with no additional object-shape or embedded-type consistency check |
| Error explanation | error false requires err_msg null; error true permits null and does not require nonblank text |
| History indexes | Ordinary B-tree indexes on Requests(user_id, request_id) and Messages(request_id, message_id) |
| Task history index | Ordinary B-tree index on Tasks_history(task_id, task_history_id), supporting latest-snapshot selection by descending history ID |
| Primary and unique keys | Use their automatically supplied indexes; do not create duplicate indexes |

Create the membership-position enum before Belongs and the visibility and task_status enums before their tables. Create Users before its references, create Organizations and Belongs, then add the composite leader-membership constraint and Executive-position constraint triggers after both tables exist. The triggers share one validation function that first selects the affected Organizations row by org_id with FOR NO KEY UPDATE, retaining its current leader_id. If no organization remains, return normally. After acquiring the lock, use a separate SQL statement to read that leader's current Belongs.position and require Executive; otherwise raise a constraint violation. At PostgreSQL's default READ COMMITTED isolation level, this separate statement sees changes committed while lock acquisition waited. Keep the function VOLATILE so its queries use fresh snapshots. Do not validate deferred events using a captured earlier leader_id or position. Add Requests and Messages with their ownership constraints, Meetings and Tasks after Organizations, and Tasks_history after Tasks. Run type, table, constraint, and index creation as one schema transaction after connecting to the newly created application database. The schema must not add a message/request status column, pending message result row, APIKeys table, Tools table, JSONB analytics index, or checkpoint store. Tasks_history.status is the agreed task completion enum.

Both trigger paths use that same organization-row lock, held until commit or rollback. FOR NO KEY UPDATE serializes leadership validation while remaining compatible with the FOR KEY SHARE locks used by membership foreign-key checks; FOR UPDATE would block those checks unnecessarily. Plain SELECT reads remain unblocked. Keep leadership transactions limited to their database changes; add no application lock service, wait loop, or custom lock timeout.

Organization creation explicitly defers the initially immediate leader-membership foreign key and Executive-position constraint triggers until commit. Ordinary leader reassignment and membership-position changes are checked at statement end by default. Explicit deferral is also available in other transactions; it is not inherently restricted to organization creation. Removal of a current leader's membership remains restricted immediately. Deleting an organization can remove its own memberships, while deleting a membership still referenced as leader by a surviving organization is rejected.

Organization deletion also cascades to its Meetings and Tasks; task deletion cascades to Tasks_history. Historical meeting and user identifiers are not cleared or cascaded on source deletion. These historical references must not be reused for another meeting or user.

### Meeting and task runtime contracts

These rules describe how the agreed schema is consumed; this change does not implement registration, processing, or API code.

- A Meetings row represents one actual Zoom instance. Registration must verify that the authenticated registrant is its host and validate the supplied organization and visibility. Advance registration and recurring-instance binding remain deferred; the schema does not ban reused rooms or recurring sessions.
- scheduled_time replaces meeting_time. actual_time is nullable and records actual meeting start from Zoom transcript/source metadata. Return COALESCE(actual_time, scheduled_time) when displaying meeting time. Derive a transcript filename from meeting_id rather than storing it.
- Select the current task snapshot by task_id with ORDER BY task_history_id DESC LIMIT 1. Do not sort current snapshots by timestamps or meeting time. Select each task's latest snapshot before filtering assignees for current-assignment searches.
- Compare an incoming meeting's actual_time with that current snapshot's task_history_ts. If the snapshot is newer, skip the task update; otherwise append a complete snapshot, respecting UNIQUE (task_id, meeting_id). A task without a snapshot has no prior timestamp to compare. Do not substitute scheduled_time for missing actual_time in this check.
- Known limitation: delayed processing can cause newer meeting evidence to be skipped when an earlier meeting's snapshot was created after the newer meeting occurred. This rare case is accepted. The current-state ID order is not an evidence-time ordering rule.
- Validate current organization membership, role, source association, and assignee eligibility in processing code. Remove duplicate assignee IDs before storing a snapshot. Historical assignment IDs do not grant current access. Assignment cleanup on departure, demotion, or visibility changes preserves earlier snapshots.
- These confirmed decisions supersede the earlier evidence-time ordering rule for this database design. Do not add an evidence timestamp, current-snapshot pointer, separate Assignments table, or per-history visibility to restore that earlier design.

## Dependencies and execution boundaries

The scripts run through psql and have no Python imports. Database creation and deletion are explicit setup operations. The server reads DATABASE_DSN from its backend environment for an already-created PostgreSQL database and does not import or execute these scripts during a request or application startup.

Runtime persistence belongs to db/common.py for check_user and db/harness_db.py for save_request, load_user_messages, and save_messages. save_request records user_id, request_api_name, request_args, and request_ts in one transaction and returns request_id. Every frontend handler calls it after parsing and existing-user validation, before its action. Chat then claims its guard with request_id, creates HumanMessage with str(request_id) as its serialized ID, and passes that native message to save_messages before history loading or provider calls. save_messages calls its local db_message before borrowing a connection, then inserts the prepared message in one transaction. The same function accepts the final ordered AI/ToolMessage list and saves the whole list in one transaction. A busy chat request retains its Request without a Message. Bind request_args and message_data dictionaries through psycopg.types.json.Jsonb. Chat history reads only chat Requests joined to Messages, excluding request-only records, and orders all matching rows by Messages.message_id ascending without a request_id sort prefix. All chat message inserts run under the user guard, so request recording can remain before guard acquisition. The SQL scripts have no Python dependencies. db.common is independent; db.harness_db defines db_message and tool_error_description locally. Both database modules have no project-module imports; neither imports harness, handlers, or main. Complete database deletion is separate from row-level cascades and leadership restrictions.

## Schema feature ownership

| Proposal feature | Database creation responsibility | Runtime responsibility in the harness plan |
| --- | --- | --- |
| DBF-01 Record a parsed API request with an existing owner | Define Requests identity, API name, JSONB arguments, timestamp, and owner foreign key | check_user and save_request; chat later uses save_messages |
| DBF-02 Store a reconstructable finalized message | Define Messages fields, JSONB validity, required outcome, and nullable err_msg | save_messages calls its local db_message and owns the ordered inserts in db/harness_db.py |
| DBF-03 Read one user's conversation in stable order | Create Requests(user_id, request_id) and Messages(request_id, message_id) indexes | load_user_messages orders by message_id alone, then restore_history |
| DBF-04 Preserve user identity and creation time | Define Users and its required creation timestamp | Chat reads user existence; no identity-creation or update helper |
| DBF-05 Enforce organization leadership and membership | Define the position enum, required leader and membership foreign keys, Executive-position constraint triggers, uniqueness, and restricted leader membership removal | No organization-management functions or API in this scope |
| DBF-06 Delete by ownership without erasing unrelated chats | Define cascading and restricted row deletion; delete.sql separately removes the complete database | No individual-record deletion or conversation-purge API/helper in this scope |
| Meeting instance storage | Define Meetings, globally unique Zoom instance identity, independent visibility, times, historical registrant ID, and organization cascade | Host verification, registration binding, and display-time fallback; implementation deferred |
| Task identity and snapshots | Define Tasks and Tasks_history, explicit visibility and status, complete snapshot fields, source uniqueness, historical reference retention, and task/organization cascades | Latest-ID selection, creation-time cutoff, snapshot writes, assignment eligibility, and authorization; implementation deferred |

Organization creation through SQL must establish the organization and its Executive leader membership in one transaction, explicitly deferring the leader-membership foreign key and Executive-position constraint triggers until commit. A current leader must already exist in Users. Insert Organizations with the real leader_id, obtain org_id with RETURNING, then insert Belongs with that org_id, leader user_id, and position Executive. Commit rejects either a missing membership or a non-Executive position. A new leader must already be Executive under ordinary immediate checks; assigning leadership does not change the new or former leader's position. These are schema rules, not a reason to add identity.py.

## Build sequence

1. Implement create.sql with the position, visibility, and task_status enums, exact eight-table definitions, foreign keys, Executive-position constraint triggers, checks, and indexes above.
2. Implement delete.sql for explicit complete application database deletion.
3. Point the harness pool at the created application database and provision the existing user rows needed for chat outside the API.
4. Implement runtime query and message functions in the locations specified in the harness plan.

## Decisions not to use

- Do not split Requests and Messages from Users, Organizations, and Belongs into separate physical databases or database files.
- Do not introduce separate identity and chat schemas as a requirement for these eight tables.
- Do not add a status, error, or error-message field to Requests.
- Do not restore chat history from request_args; it records API input, while Messages holds the canonical conversation.
- Do not add user_id or org_id to Messages to duplicate ownership already available through Requests.
- Do not partition stored conversations by organization membership.
- Do not maintain separate Context, Replies, or ToolCalls payload tables.
- Do not use request-local turn IDs or request-and-turn composite keys for conversation storage.
- Do not add a request_uuid or use UUIDs as request/message primary keys; use request_id for API identity, guard ownership, and the serialized HumanMessage ID.
- Do not add parent_message_id, a parent-reply field, or a tool-result-to-AI foreign key to the current Messages schema.
- Do not impose global uniqueness on provider tool-call IDs.
- Do not store a second full message snapshot alongside message_data.
- Do not add a JSON object-shape check or compare an embedded type field with message_type; rely on JSONB for JSON validity.
- Do not add separate reply text, reply_metadata, tool arguments, or tool results columns alongside the canonical message body.
- Do not make one database message row represent one streamed token or one tool retry attempt.
- Do not add attempt_no, attempt history, tool duration, call-start time, or result-finish time columns.
- Do not add running, complete, partial, or error message-status enums; Tasks_history separately requires incomplete and complete.
- Do not create pending message rows with a null error value or empty result placeholders.
- Do not add APIKeys or Tools tables.
- Do not add provider, model, API-key columns, or backend runner/provider-URL lookup tables; the frontend sends user_id and args, while backend configuration owns routing.
- Do not store encrypted API keys as a substitute for backend environment-variable credentials.
- Do not require nonblank err_msg for every error or invent an explanation absent from the ToolMessage.
- Do not add a LangGraph checkpoint store or checkpoint tables for this conversation history.
- Do not add transcript content, RAG, embedding, additional task-management, Zoom connection, role-management, durable-job, or crash-recovery tables beyond the agreed eight tables for this change.
- Do not add a separate Assignments table, task_history_visibility, or a task evidence timestamp.
- Do not retain task_name on Tasks or user_name on Users.
- Do not use UUIDs for user or organization IDs; meeting_zoom_uuid remains Zoom's text identifier.
- Do not add user foreign keys for historical meeting registrants or assignee arrays, or a meeting foreign key for historical source IDs.
- Do not clear a historical meeting_id or assignee ID when its source record is deleted.
- Do not make task names, Zoom meeting numbers, or join links unique.
- Do not order current task state by task_history_ts or meeting time; use task_history_id descending.
- Do not store time-of-day-only values in place of timestamptz.
- Do not require gap-free generated integer IDs.
- Do not duplicate indexes already supplied by primary keys or unique constraints.
- Do not add JSONB search indexes or tool-analytics indexes for the current full-history read path.
- Do not add automatic expiry or soft-delete fields.
- Do not require a separate chat-history purge before deleting an ordinary user.
- Do not automatically delete organizations along with their current leader.
- Do not allow a leader outside the organization's current membership.
- Do not allow a leader with position Member or add Leader as a third membership position; leadership is stored in Organizations.leader_id.
- Do not clear leader_id to null to permit removal of a leader's membership.
- Do not use placeholder leaders or memberships while creating an organization.
- Do not store sign_in_ts, a latest-sign-in timestamp, or sign-in history.
- Keep runtime SQL functions under core/db, message conversion in db.harness_db, and HTTP handling in handlers; do not import handlers/main from database modules.
- Do not run database creation or deletion during server startup or through a chat API.
- Do not add setup runners, migration frameworks, or future-feature SQL files for this scope.
- Do not add queue, stream-lifetime, timeout, provider-attempt, or SSE-error tables/columns for the producer/sender rewrite; it changes no schema.
- Do not write transient text/completed/error queue items as Messages or give each fallback candidate a new Request; runtime storage remains save_request plus initial/final save_messages calls.
- Do not add other common database helpers beyond check_user now; keep database modules independent of the harness/server modules.
- Do not add an admission-order field or reorder chat rows by request allocation; existing message IDs under the user guard define conversation order. DATABASE_DSN is runtime connection information, not a database directory.
