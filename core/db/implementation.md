# Database implementation plan

## Authority and scope

design_proposal.md defines the five-table schema, constraints, indexes, and deletion rules. This plan implements database creation and complete database deletion only. Runtime Python, conversation queries, message conversion, and request behavior are specified in ../harness/implementation.md.

Use PostgreSQL 16 and its native psql client. core/db is a directory of SQL setup files, not a Python package. Users, Organizations, and Belongs remain in the agreed schema; this does not add identity-management APIs or Python CRUD helpers.

## Planned files

Paths are relative to the repository root. Only these SQL files are planned under core/db.

| File to create | Input | Modify | Output | Responsibility |
| --- | --- | --- | --- | --- |
| core/db/create.sql | PostgreSQL administrative connection and explicitly supplied application database name | Creates the application database, then its five tables, constraints, and indexes | Complete empty application database, or the native PostgreSQL error | Run explicitly with psql. Database creation happens outside the schema transaction; connect to the new database and create its schema in one transaction. Fail on an existing conflicting database rather than dropping or resetting it. |
| core/db/delete.sql | PostgreSQL administrative connection and explicitly supplied application database name | Drops that entire application database | Database removed, or the native PostgreSQL error | Run explicitly with psql from a maintenance database after application connections have closed. Do not delete individual records, terminate sessions automatically, or target other databases. |

The create script contains the complete schema, not a second copy of runtime queries. Neither script is executed here. Database connection credentials come from runtime configuration or psql connection parameters and are not embedded in these files. PostgreSQL must already be installed and the setup connection must have the required database privileges.

No Python migration runner, package marker, seed program, or migration-history table is planned. Existing users are provisioned separately through SQL before using chat; the chat API only checks their existence.

## Schema implementation

### Table definitions

Implement exactly these fields. Names here are logical names from the proposal; consistent unquoted SQL identifiers can use the same names in lowercase.

| Table | Fields |
| --- | --- |
| Requests | request_id: integer generated-always identity primary key; user_id: required UUID; request_uuid: required unique UUID; provider: required nonblank varchar; model: required nonblank varchar; request_ts: required timestamptz |
| Messages | message_id: integer generated-always identity primary key; request_id: required integer; message_type: required text restricted to human, ai, or tool; message_data: required JSONB; message_ts: required timestamptz; error: required Boolean; err_msg: nullable text |
| Users | user_id: UUID primary key; user_name: required varchar; sign_up_ts: required timestamptz |
| Organizations | org_id: UUID primary key; org_name: required varchar; leader_id: required UUID; register_ts: required timestamptz |
| Belongs | user_id: UUID; org_id: UUID; both required and together the primary key; position: required PostgreSQL enum with exactly Member and Executive |

Requests and Messages each have their own identity sequence starting at one. Do not require gap-free numbers. UUID values are supplied by the caller; the DDL does not generate the public request UUID. Use varchar without a length limit; do not invent name or model length restrictions. Required user and organization names do not imply an additional nonblank constraint.

Requests.provider and Requests.model store the request's selected labels. No runner configuration, provider-URL lookup, or credential table is added.

Belongs.position is supplied explicitly, without a default, and applies only to that user/organization pair. A user can be Member in one organization and Executive in another. Multiple Executives can belong to one organization. Organizations.leader_id remains the only leadership field; do not add a Leader enum value or a second leadership flag.

### Constraints and indexes

| Relationship or constraint | Implementation responsibility |
| --- | --- |
| Requests.user_id → Users.user_id | Foreign key; user deletion cascades to requests |
| Messages.request_id → Requests.request_id | Foreign key; request deletion cascades to messages |
| Belongs.user_id → Users.user_id | Foreign key; successful user deletion cascades to memberships |
| Belongs.org_id → Organizations.org_id | Foreign key; organization deletion cascades to memberships |
| Organizations.leader_id → Users.user_id | Foreign key; deletion of a referenced leader is restricted |
| Organizations(leader_id, org_id) → Belongs(user_id, org_id) | Composite foreign key; deferrable, initially immediate; removal of a referenced leader membership is restricted immediately |
| Membership position | Required enum with exactly Member and Executive; the membership primary key remains (user_id, org_id) |
| Leader position | Additional database validation requires the referenced Belongs row to have position Executive and rejects demotion of a current leader to Member; the membership foreign key alone does not enforce this |
| Referenced-key updates | No automatic update cascade; identifiers are treated as immutable |
| Message body | JSONB requires valid JSON; no additional object-shape or embedded-type consistency check |
| Error explanation | error false requires err_msg null; error true permits null and does not require nonblank text |
| History indexes | Ordinary B-tree indexes on Requests(user_id, request_id) and Messages(request_id, message_id) |
| Primary and unique keys | Use their automatically supplied indexes; do not create duplicate indexes |

Create the membership-position enum before Belongs. Create Users before its references, create Organizations and Belongs, then add the composite leader-membership constraint and Executive-position validation after both tables exist. Add Requests and Messages with their ownership constraints. Run type, table, constraint, and index creation as one schema transaction after connecting to the newly created application database. The schema must not add a status column, pending result row, APIKeys table, Tools table, JSONB analytics index, or checkpoint store.

The creation-time membership and Executive-position checks are deferred only during organization creation. Membership removal and demotion of a current leader remain restricted immediately. Deleting an organization can remove its own memberships, while deleting or demoting a membership still referenced as leader by a surviving organization is rejected.

## Dependencies and execution boundaries

The scripts run through psql and have no Python imports. Database creation and deletion are explicit setup operations. The server receives the connection configuration for an already-created database and does not import or execute these scripts during a request or application startup.

Runtime persistence belongs to core/harness/util/database/store.py. It depends on the schema defined here. This SQL directory has no dependency on FastAPI, LangChain, handlers, toolbox, or runtime persistence code. Complete database deletion is separate from the row-level cascades and leadership restrictions defined above.

## Schema feature ownership

| Proposal feature | Database creation responsibility | Runtime responsibility in the harness plan |
| --- | --- | --- |
| DBF-01 Store a request with an existing owner | Define Requests identity, UUID uniqueness, required fields, and owner foreign key | user_exists and save_accepted_input |
| DBF-02 Store a reconstructable finalized message | Define Messages fields, JSONB validity, required outcome, and nullable err_msg | Message conversion in util/llm/history.py; ordered inserts in util/database/store.py |
| DBF-03 Read one user's conversation in stable order | Create Requests(user_id, request_id) and Messages(request_id, message_id) indexes | load_user_history and restore_history |
| DBF-04 Preserve user identity and creation time | Define Users and its required creation timestamp | Chat reads user existence; no identity-creation or update helper |
| DBF-05 Enforce organization leadership and membership | Define the position enum, required leader and membership foreign keys, Executive leadership validation, uniqueness, and restricted leader removal/demotion | No organization-management functions or API in this scope |
| DBF-06 Delete by ownership without erasing unrelated chats | Define cascading and restricted row deletion; delete.sql separately removes the complete database | No individual-record deletion or conversation-purge API/helper in this scope |

Organization creation through SQL must establish the organization and its Executive leader membership in one transaction, deferring only the creation-time membership and Executive-position checks until commit. A current leader must already exist in Users. Ordinary leader reassignment, membership deletion, and leader demotion retain immediate checks. A new leader must already be Executive; assigning leadership does not automatically promote a Member or change the former leader's position. These are schema rules, not a reason to add identity.py.

## Build sequence

1. Implement create.sql with the position enum, exact five-table definitions, foreign keys, Executive-leader validation, checks, and indexes above.
2. Implement delete.sql for explicit complete application database deletion.
3. Point the harness pool at the created application database and provision the existing user rows needed for chat outside the API.
4. Implement runtime query and message functions in the locations specified in the harness plan.

## Decisions not to use

- Do not split Requests and Messages from Users, Organizations, and Belongs into separate physical databases or database files.
- Do not introduce separate identity and chat schemas as a requirement for these five tables.
- Do not add a status, error, or error-message field to Requests.
- Do not store the query again in Requests; its HumanMessage is the stored copy.
- Do not add user_id or org_id to Messages to duplicate ownership already available through Requests.
- Do not partition stored conversations by organization membership.
- Do not maintain separate Context, Replies, or ToolCalls payload tables.
- Do not use request-local turn IDs or request-and-turn composite keys for conversation storage.
- Do not use UUIDs as the internal primary keys of every request and message row; retain the separate request_uuid.
- Do not add parent_message_id, a parent-reply field, or a tool-result-to-AI foreign key to the current Messages schema.
- Do not impose global uniqueness on provider tool-call IDs.
- Do not store a second full message snapshot alongside message_data.
- Do not add a JSON object-shape check or compare an embedded type field with message_type; rely on JSONB for JSON validity.
- Do not add separate reply text, reply_metadata, tool arguments, or tool results columns alongside the canonical message body.
- Do not make one database message row represent one streamed token or one tool retry attempt.
- Do not add attempt_no, attempt history, tool duration, call-start time, or result-finish time columns.
- Do not add running, complete, partial, or error status enums.
- Do not create pending message rows with a null error value or empty result placeholders.
- Do not add APIKeys or Tools tables.
- Do not add backend runner or provider-URL lookup tables for the frontend's selection.
- Do not store encrypted API keys as a substitute for the agreed per-request credential handling.
- Do not require nonblank err_msg for every error or invent an explanation absent from the ToolMessage.
- Do not add a LangGraph checkpoint store or checkpoint tables for this conversation history.
- Do not add transcript, RAG, embedding, task-management, role-management, durable-job, or crash-recovery tables for this milestone.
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
- Do not place Python modules, runtime queries, message conversion, or HTTP handling under core/db.
- Do not run database creation or deletion during server startup or through a chat API.
- Do not add setup runners, migration frameworks, or future-feature SQL files for this scope.
