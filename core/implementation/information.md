# Information API implementation plan

Current extension: [zoom.md](zoom.md) and [zoom_description.md](zoom_description.md) govern implemented Zoom registration/manual transcript retrieval and implemented POST /meetings/summary. Extraction derives organization from internal meeting_id, creates new meeting-sourced tasks, and changes the summary/read contracts below. The existing transcript guard remains unchanged; no extraction guard is added. Webhooks stay deprecated. Database setup uses explicit create.sql reconstruction.

The approved [request parsing and logging plan](request_logging.md) supersedes every Request insertion/audit commit and save_request reference below. All frontend handlers call parse_api_request for envelope/user validation and metadata-only logging; domain transactions and authorization remain as specified here. Account deletion cascades directly to Messages instead of through Requests. The detailed contracts describe the existing baseline except for the extraction, assignee-query, and summary-reader changes, which are now implemented.

## Scope and boundaries

The 28 existing Information POST APIs are the baseline. POST /meetings/summary and its documented /meetings/read changes from [zoom.md](zoom.md) bring the total to 29 implemented Information routes. Other API fields, status codes, ordering, and ownership remain unchanged. This revision replaces the earlier placement of validation and orchestration inside database modules.

The handler owns connections and action transactions. Every function under core/utils/db accepts a connection, performs parameterized database operations, and returns rows, IDs, counts, or a simple existence result. It does not acquire a pool connection, commit, normalize user input, decide permissions, compare proposed changes, assemble complete API responses, or raise business HTTP errors. Database exceptions propagate to the caller. Native constraints, SQL joins, latest-row selection, ordinary query filters, ordering, and aggregation remain database operations. load_people directly returns ordered Person-shaped rows, including missing-user rows through a left join, and load_organization_meetings returns its base response fields with registered_by already grouped in SQL. Neither makes permission or eligibility decisions; handlers still assemble complete API responses.

Reusable reasoning belongs under core/utils/information. These helpers may call SQL functions using the caller's connection, but contain no SQL or transaction ownership. Short checks and transformations unique to one endpoint stay directly inside that handler. Do not introduce one helper per condition or one wrapper per endpoint. A caller-owned connection preserves one transaction across role changes, task snapshots, and membership cleanup.

Reuse parse_api_input in core/utils/verify/verify.py for JSON/envelope/caller verification and Request recording. Its connection is external to check_user/save_request. Its Request commit precedes endpoint-specific argument validation and the separate action transaction. Reuse main.process_api_http_error for HTTP response formatting and the approved unexpected-error traceback logging; handle_unexpected_error middleware returns that response before Starlette rethrows. Add no other formatter or dispatcher. Main registers each API with its own explicit app.add_api_route call.

Use the existing Python/FastAPI/psycopg stack and ordinary functions/dicts. Add no dependencies, DTOs, ORM, query builder, service classes, migrations, caching, jobs, or retry machinery. This document changes the implementation plan, not runtime code.

## Folder and function ownership

All functions listed below are the complete information API inventory. Handler names and their input/return contracts are expanded in the final catalog. Existing chat-only files are outside this plan.

- **core/main.py** — preserve the 28 existing Information registrations and middleware; include handle_generate_meeting_summary as the 29th Information route.
- **core/handlers/** — HTTP handler functions only, no SQL and no extra parser definitions.
  - **organizations.py:** handle_read_organization, handle_list_organizations, handle_search_organizations, handle_register_organization, handle_delete_organization.
  - **members.py:** handle_add_member, handle_preview_member_role, handle_change_member_role, handle_transfer_leadership, handle_remove_member, handle_leave_organization.
  - **meetings.py:** existing meeting handlers plus handle_generate_meeting_summary; the complete extraction call sequence is in zoom.md.
  - **tasks.py:** handle_list_tasks, handle_create_task, handle_read_task, handle_read_task_history, handle_change_task_overview, handle_change_task_to_dos, handle_change_task_due_date, handle_change_task_status, handle_change_task_visibility, handle_change_task_assignees, handle_delete_task.
  - **users.py:** handle_delete_user.
- **core/utils/verify/verify.py** — reuse existing parse_api_input; change its check_user import when that query moves to users.py.
- **core/utils/db/** — SQL and database results only. Every function receives connection first.
  - **common.py:** existing save_request only.
  - **organizations.py:** get_organization, lock_organization, list_user_organizations, find_organization, list_all_organizations, list_user_led_organizations, insert_organization, update_organization_leader, delete_organization.
  - **members.py:** list_organization_members, list_member_positions, list_user_memberships, insert_membership, update_member_role, delete_membership.
  - **tasks.py:** load_organization_tasks, load_task_history, count_task_history, load_meeting_outcomes, insert_task, insert_snapshot, delete_task.
  - **meetings.py:** load_organization_meetings, set_meeting_visibility, delete_meeting.
  - **users.py:** existing check_user, load_people, delete_user.
- **core/utils/information/** — reusable reasoning and supporting functions; no SQL.
  - **access.py:** require_task, require_meeting.
  - **tasks.py:** validate_assignees, visibility_effects, change_task_field, remove_user_assignments.
  - **members.py:** remove_membership.
  - **meetings.py:** load_meeting_summary; read SUMMARY_DIRECTORY from the server environment.
- **core/db/create.sql and delete.sql** — schema/setup references; retain the leadership-membership foreign key, without Executive-leader triggers.
- **core/data/summary/<meeting_id>.json** — four-field final summary under configured SUMMARY_DIRECTORY, containing topics, decisions, stored people, and visibility-skipped tasks. The new writer is specified in zoom.md.
- **core/implementation/information_description.md and information.md** — behavioral contract and this plan.

The summary reader now belongs with the other non-database helpers in utils/information/meetings.py, replacing its previously proposed utils/meetings location. Directory configuration comes from the environment exported by the existing server launcher, not a new application-level .env loader. TRANSCRIPT_DIRECTORY is configured as data/transcript/ and SUMMARY_DIRECTORY as data/summary/. Both paths are relative to the server root core/, regardless of the process working directory: with these settings they resolve to core/data/transcript/ and core/data/summary/. The summary reader resolves SUMMARY_DIRECTORY against that server root and reads <meeting_id>.json. TRANSCRIPT_DIRECTORY is recorded for server configuration consistency; transcript reading/writing remains outside these information APIs.

### Dependencies and reuse

Database modules do not import one another, handlers, information helpers, verification, or main. They may join other tables in SQL without importing their Python modules. Consequently the old organization/member/task/user cycles disappear: common.py no longer needs non-audit functions as a circular-import workaround.

Information access imports only the task and meeting SQL modules for existence/organization reads. Information tasks imports information access and the task/member SQL modules for snapshot preparation and assignee eligibility. Information members imports information tasks and the membership SQL module. Information meetings uses standard-library file/JSON tools; the summary reader does no database or name lookup, and its old diagnostic filter is retired. Nothing imports a handler or main from these helpers. Handlers compose these functions and own the transaction.

| Shared helper | Reused by |
| --- | --- |
| parse_api_input | All 28 handlers; common envelope/caller checks and original-argument recording. |
| list_member_positions | Fetch derived positions for one or many users. Used by caller/target checks, assignment validation, and visibility effects. Callers interpret missing IDs and permissions; SQL acquires no explicit row lock and raises no HTTP errors. |
| lock_organization | Mutation handlers explicitly coordinate writes before reading membership or current state. Never checks permission or returns organization information. |
| require_task and require_meeting | Detail/history reads, updates, deletion, and visibility operations. |
| load_people | Current/historical assignees, editors, and preview removals, with ordering and deleted-person fallback returned directly by SQL. |
| validate_assignees | Task creation and assignment additions. |
| visibility_effects | Task visibility and meeting-linked visibility preview/application, one task's assignee IDs and visibility transition per call. Meeting handlers skip tasks already at the intended visibility and call it in a for loop for the others. |
| change_task_field | Four separate field-edit handlers; no universal editing API. |
| remove_user_assignments | Demotion, member removal, departure, and account deletion. |
| remove_membership | Member removal, departure, and account deletion. |
| load_organization_meetings | Fetch meeting metadata with ready-to-use meeting-list fields and nested registered_by for list/detail responses. |

Target-role comparison, promotion/demotion branching, Leader-transfer prerequisites, assignment add/remove conflicts, grouping task lists, and counting/projecting one endpoint's response are inline handler logic. No new change_member_role operation wrapper is needed.

## Common variables and record definitions

### Variables shared by functions

| Variable | Type and meaning |
| --- | --- |
| request | FastAPI Request; supplies JSON input, application pool, and request metadata. |
| pool | Existing psycopg AsyncConnectionPool at request.app.state.pool. |
| connection | Borrowed async dict-row connection. Its caller owns connection release and transaction completion. |
| user_id | Integer acting user from the top-level request. Not an assignee or target member. |
| args | Original submitted argument object returned by parse_api_input and already recorded. Each handler validates its own fields and derives normalized values/defaults for the action. |
| api_name | Fixed route name without its leading slash, such as organizations/read. Never supplied by the frontend. |
| request_ts | UTC timestamp captured before reading the body. |
| request_id | Integer committed by existing save_request; attach it to request.state for controlled logging. Never use it to order task history. |
| org_id | Integer organization selected by the frontend. |
| task_id | Integer stable task identity in that organization. |
| meeting_id | Integer internal meeting occurrence identity, not its Zoom number. |
| member_user_id | Integer target member whose role or membership is being changed. |
| new_leader_user_id | Integer existing member receiving leadership. |
| editor | Acting user ID stored on a manual snapshot, including assignment cleanup caused by the action. |
| actor_position | Current Member, Executive, or Leader string selected from list_member_positions for the acting user, or null when that ID is absent from the results. Read from the database for this operation, never accepted as a frontend claim. |
| target_position | Separate position selected from list_member_positions for a member being changed or receiving leadership, or null when absent. Never overwrite actor_position with this result. |
| args.position | Requested stored role for member-role APIs: Member or Executive. This is distinct from actor_position and target_position. Database writes, list_user_memberships, and roster SQL rows use stored Member/Executive roles; list_member_positions instead returns derived Member/Executive/Leader positions. |
| organization | Organization dictionary returned by get_organization: org_id, org_name, leader_id, register_ts. Read independently from locking and permission checks. |
| snapshot | Complete current/history task row dictionary described below. Internal and never returned wholesale. |

All fields listed as API arguments are required unless a default is explicitly given. Empty args still means an object. Reject Boolean values where an integer is required. Accept integer IDs representable by the database integer type; a well-formed but nonexistent ID receives the agreed 422 error. Normal names are lowercase. Meeting and task titles preserve capitalization.

### Person

| Field | Type and meaning |
| --- | --- |
| user_id | Integer current or historical user ID. |
| user_name | String unique username; null if the user no longer exists. |
| first_name | String first name; null if unavailable after deletion. |
| last_name | String last name; null if unavailable after deletion. |

Current roster entries have non-null names and add position, one of Member, Executive, or Leader. Derive Leader by comparing user_id with organizations.leader_id; never store it in belongs.position.

Person arrays sort by first_name, last_name, then user_name ascending. Deleted/unresolved users come last, sorted by user_id. Existing task/history endpoints may keep load_people for each snapshot's assignee IDs and individual editors. Planned /meetings/read instead consumes current assignee person objects from the existing linked-task query, eliminating its separate per-task name queries. people_mentioned and visibility-skipped assignees use the validated IDs/names stored at extraction time, without current-name queries. No general person cache or indexing helper is added.

### Internal complete task snapshot

This dictionary is returned by task SQL reads and require_task. It is internal and is never returned wholesale as an API response.

| Field | Type and meaning |
| --- | --- |
| task_id | Integer stable task ID. |
| org_id | Integer owning organization ID. |
| task_history_id | Integer snapshot ID; the highest ID determines current state. |
| task_name | String task name at this snapshot. |
| status | Stored incomplete or complete. |
| task_visibility | Stored all or executives. |
| overview | String overview at this snapshot. |
| due_date | Native date or null. |
| to_dos | Ordered string array. |
| assignees | Integer-ID array; API projection replaces IDs with Person objects. |
| meeting_id | Integer source meeting ID or null for a manual edit; retained after source deletion. |
| editor | Integer manual editor ID or null for a meeting-generated snapshot; retained after account deletion. |
| task_history_ts | Timezone-aware snapshot timestamp. |

History reads also return source_meeting_org_id as integer or null, source_meeting_visibility as all, executives, or null, and source_meeting_title as string or null from the left join. The handler decides whether source fields may be exposed. Exactly one of stored meeting_id and editor is non-null.

Changing fields are task_name, status, task_visibility, overview, due_date, to_dos, and assignees. Manual snapshot insertion copies these fields explicitly, supplies task_id and editor, and supplies no meeting_id. Never copy an old history ID, source meeting, editor, or timestamp into the inserted row. Let PostgreSQL allocate the history ID and insertion-time timestamp through clock_timestamp(); lock-wait time must not backdate a new snapshot to transaction start.

Latest means highest task_history_id per task. Select latest before visibility or assignment filtering. A task without a snapshot has no effective visibility and is unavailable to normal task reads. No endpoint here creates that incomplete state: task creation saves both rows together.

### Task list item

| Field | Type and meaning |
| --- | --- |
| task_id | Integer stable identity. |
| task_name | Latest string name. |
| task_visibility | Latest all or executives. |
| status | Latest incomplete or complete. |
| due_date | Latest date or null. |
| assignees | Ordered Person array from the latest snapshot's IDs. |

No history ID appears in a task-list item.

### Task detail

A task detail contains every Task list item field plus overview, a string; to_dos, an ordered string array; and history_count, the integer number of snapshots for the task. Do not include a history ID, sources, editor, or permission flags. Only /tasks/read returns this shape; mutation responses are empty.

### History entry

| Field | Type and meaning |
| --- | --- |
| task_history_id | Integer snapshot identity. |
| recorded_ts | Full timezone-aware timestamp from task_history_ts. |
| task_name | String name in that snapshot. |
| task_visibility | Snapshot's historical all or executives value. |
| status | Snapshot's incomplete or complete state. |
| overview | Snapshot overview string. |
| due_date | Snapshot date or null. |
| to_dos | Stored ordered string array. |
| meeting_id | Integer, included only if the historical meeting exists and is currently accessible. Otherwise omit the key. |
| meeting_title | String, included only with accessible meeting_id. Otherwise omit the key. |
| editor | Person object for manual history; null for meeting-generated history. Place after meeting_title in the documented projection. |
| assignees | Ordered Person array representing that historical assignee set. |

Latest task visibility authorizes the entire history. Never filter older entries by their historical visibility. Deleted editors retain their IDs with null names. For inaccessible/deleted source meetings, omit identity/title rather than fabricate a source. The frontend formats recorded_ts and computes differences between complete entries.

### Raw meeting record

This is the SQL result used by load_organization_meetings and require_meeting, not the frontend response. All fields are returned for both list and single-meeting queries.

| Field | Type and meaning |
| --- | --- |
| meeting_id | Integer internal meeting occurrence ID. |
| org_id | Integer owning organization. |
| meeting_title | String stored title. |
| meeting_zoom_uuid | String unique Zoom occurrence identifier. |
| meeting_zoom_number | 64-bit integer Zoom number. |
| meeting_zoom_link | String Zoom join link. |
| scheduled_time | Timezone-aware scheduled timestamp. |
| actual_time | Timezone-aware actual timestamp or null. |
| meeting_time | Timezone-aware actual_time when present, otherwise scheduled_time. |
| has_happened | Boolean: actual_time is not null. |
| meeting_registered_time | Timezone-aware registration timestamp. |
| meeting_visibility | Stored all or executives. |
| transcript_status | Stored pending, ready, or error; availability is expressed through this status. |
| summary_status | Stored pending, ready, or error; ready means both summary and tasks are ready. |
| registered_by | Person dictionary built in SQL: user_id is the integer historical registrant ID from meetings; user_name, first_name, and last_name are left-joined strings or null after account deletion. Always return the dictionary with all four keys, even when the user no longer exists. |

The SQL result includes every Meeting list item field directly, with registered_by already nested. Build it with a PostgreSQL JSONB object using meetings.user_id for the historical ID and the left-joined users columns for names; the existing database JSONB decoding returns a dictionary. Return no duplicate flat registrant columns. Other metadata remains available in the same row for detail and internal operations. No separate availability flags, summary file contents, or permission decisions are produced by this SQL function. The list handler selects the documented Meeting list item keys inline; detail selects those keys plus its Zoom fields, then adds summary/task/diagnostic data. No shared meeting-formatting helper is needed.

### Meeting list item

| Field | Type and meaning |
| --- | --- |
| meeting_id | Integer occurrence identity. |
| meeting_title | Full string title. |
| meeting_time | Actual timestamp if present, otherwise scheduled timestamp. |
| meeting_visibility | all or executives. |
| has_happened | Boolean: actual_time exists. Do not compare with the clock. |
| transcript_status | Stored pending, ready, or error. |
| summary_status | Stored pending, ready, or error. ready requires both summary and tasks to be complete. |
| registered_by | Person object preserving the historical registrant ID. |

No derived processing_status or Problem count is returned.

### Meeting task item and visibility-skipped task

A Meeting task item contains integer task_id, integer task_history_id, string task_name, status as incomplete or complete, due_date as a date or null, and assignees as an ordered Person array. Its values come from the latest snapshot. Preserve task_history_id here, unlike task list/detail. The linked-task query includes current assignee person objects; meeting reads do not fetch each task's names separately.

A not_applied entry has the same fields, but task_id and task_history_id are null because it was not inserted. task_name is nonblank, status is incomplete, and assignees contain the IDs and names stored from the validated generation-time roster. It represents only a task skipped because an executives-only meeting assigned it to an ordinary Member. There is no diagnostic message, generic omitted-material entry, existing-task diagnostic, or error_reason.

### Meeting detail

A Meeting detail contains all Meeting list item fields plus these fields directly, without summary/report wrappers. The summary/person/skipped-task changes are implemented alongside POST /meetings/summary.

| Field | Type and meaning |
| --- | --- |
| meeting_zoom_number | 64-bit integer Zoom number. |
| meeting_zoom_link | String Zoom link. |
| topics | String list or null when unavailable. |
| decisions | String list or null when unavailable. |
| people_mentioned | Stored Person list or null when unavailable. |
| tasks | Accessible linked Meeting task items from current database snapshots. |
| tasks_created_count | Integer accessible linked-task creation count for this meeting. |
| tasks_updated_count | Integer accessible linked-task update count for this meeting. |
| not_applied | Visibility-skipped task list or null when unavailable. |

Remove error_reason from the response and final artifact. Read the four artifact fields independently from database statuses. Missing files do not fail an otherwise successful meeting read or mutate statuses. Available lists may be empty; unavailable or individually malformed fields are null. Keep current meeting/task access checks and existing accessible creation/update counts; this new writer creates tasks only. Stored people and skipped-task names are not refreshed from users.

## Connection, validation, and error workflow

1. Handler awaits parse_api_input(request, fixed API name). The verifier opens its own short connection, passes it to check_user and save_request, exits the connection context to commit, sets request.state.request_id, and returns user_id/args. Invalid JSON is 400; invalid envelope, out-of-range actor ID, or unknown caller is 422 before recording. Unsupported JSONB audit values also return 422 with no saved Request.
2. The handler validates its own args and applies defaults, including deduplicating add and remove ID arrays before testing overlap/emptiness. It retains the audit record on 422. It performs simple local checks directly, including Member/Executive input values, date syntax, blank names, and assignment-array overlap/emptiness. No extra input parser is added.
3. The handler opens the action connection and transaction. Every SQL function/helper for this action receives that same connection. On normal exit the handler commits; on a raised error it rolls back uncommitted action writes. Ordinary reads and previews retain the original default Read Committed behavior; do not add Repeatable Read transactions or organization locks to solve concurrent-read consistency for this MVP. The earlier Request is independent, except that successful account deletion removes that caller's Requests and Messages through the agreed cascades.
4. For an existing-organization mutation, the handler explicitly calls lock_organization before list_member_positions or other membership/latest-snapshot reads used to authorize or apply the action. Account deletion may first discover membership IDs and reject existing leadership without writing; its final membership/leadership checks happen after locking all discovered organizations. Hold that organization row lock until action completion. get_organization retrieves organization information; list_member_positions retrieves user IDs and derived positions. Neither acquires the explicit lock or checks permission. Account deletion locks all affected organizations in ascending ID order before its final checks and changes. Self-joining still locks first, but permits a nonmember and therefore does not require existing membership. Registration creates a new row rather than locking an existing organization. Previews use no lock and do not reserve/compare later effects.
5. SQL functions return data, except lock_organization which returns None. list_member_positions returns user_id/position rows with Member, Executive, or Leader, omitting IDs without membership and raising no business error. Callers build a user_id-to-position lookup; a missing ID maps to None. Handlers interpret a missing actor/target position as the appropriate controlled 422 and compare non-null positions to enforce authority or filter visibility. Element-specific require helpers check only record existence and organization ownership. Other reasoning interprets missing rows, unchanged values, and conflicts. Do not move permission or validation decisions into db functions.
6. Return 200 data for reads/previews, 201 identifying data for creation, and an empty 204 Response for mutations. Errors use existing main.process_api_http_error, with only detail and the chosen HTTP status. No new error functions or response wrappers.

All IDs, including top-level user_id and endpoint arguments, must be actual integers in the PostgreSQL integer range -2147483648 through 2147483647, excluding Booleans. Input field order follows the catalog. Lowercase/trim organization names in handlers; normalize task names as agreed. Dates arrive as YYYY-MM-DD strings/null, are checked in handlers, and may be converted to native dates after original args were recorded. Keep to-do order and original overview text.

Expected failures: 400 malformed JSON; 422 invalid input, missing/forbidden data, insufficient authority, ineligible assignees, overlapping or empty add/remove arrays; 409 duplicates, unchanged values, already-assigned additions, absent removals, and unmet leadership/demotion prerequisites. Unexpected errors use the existing fixed 500 explanation. Each information handler translates recognized pool-acquisition or database-connection unavailability inline to controlled 503 with a fixed explanation. Its error boundary covers both parse_api_request's user lookup and the action connection/transaction, including transaction completion. The existing formatter otherwise classifies an unexpected database exception as 500. The shared verifier checks the acting integer ID range and uses the shared check_user helper; JSONB request-auditing errors no longer apply. Unexpected HTTP exceptions are logged once by process_api_http_error with their original message and traceback, while the frontend receives only the generic 500 explanation. handle_unexpected_error middleware returns that response without rethrowing before response start. Expected HTTPException logs retain fixed explanations without tracebacks. Existing SSE error handling remains controlled after streaming starts. Add no other classifier/error formatter. Cancellation propagates.

Nonexistent and inaccessible meetings/tasks use the same 422 detail, Requested item is unavailable. Preserve Already a member of this organization, Organization does not exist, and Transfer leadership of every organization you lead before deleting your account. DB uniqueness/FK errors are not HTTP errors: handlers translate the specifically expected conflict or prerequisite failure and otherwise let unexpected exceptions reach the current formatter.

## Existing shared runtime functions

Reuse these existing runtime functions without adding parsers or extra error formatters. Their descriptions make shared effects explicit; chat-only functions remain outside this plan.

### core/utils/verify/verify.py

#### parse_api_input

Parse the common envelope, verify the caller, and commit the original request before the action.

- **Inputs:** request: FastAPI Request; request_api_name: fixed route name string without leading slash.
- **Modifies:** Validate the acting user_id against PostgreSQL integer bounds, then open its own short connection, call check_user and save_request, commit the Request, and set request.state.request_id. Around save_request, translate InvalidTextRepresentation, UntranslatableCharacter, and UnicodeEncodeError to controlled 422; the connection context rolls back without exposing a request ID. Do not validate endpoint-specific args or mutate organization/task/meeting state.
- **Output:** Async dictionary containing user_id: integer and args: original dictionary. Malformed JSON raises 400; invalid envelope, out-of-range user ID, or unknown user raises 422 before recording. Unsupported JSONB audit values raise 422 with detail args contains values that cannot be stored as JSON.; no Request is saved. The existing formatter handles errors.

### core/main.py

#### lifespan

Supply the existing application database pool throughout server operation.

- **Inputs:** app: FastAPI application; existing startup configuration remains unchanged.
- **Modifies:** Initialize the existing application state, including app.state.pool. Manage the pool context until shutdown; information APIs reuse it without adding startup resources.
- **Output:** Async lifespan context manager yielding no response value. Configuration/startup failures propagate; no information-specific changes to this function.

#### process_api_http_error

Format application/HTTP errors through the existing shared response path.

- **Inputs:** request: FastAPI Request with optional state.request_id; error: exception raised during request handling.
- **Modifies:** Emit request ID when known, operation, status, and exception class. Expected HTTPException logs use fixed text without traceback. Unexpected HTTP exceptions log the original exception and traceback through exc_info=error. Do not write database state or put original error text in frontend responses.
- **Output:** Async JSONResponse containing detail: string. HTTP exceptions retain status/detail/headers; unexpected exceptions return 500 with the fixed explanation “Internal server error.”

#### handle_unexpected_error

Return unexpected HTTP errors through the existing formatter before the server logs them again.

- **Inputs:** request: FastAPI Request; call_next: middleware continuation that invokes the downstream application.
- **Modifies:** Await call_next inside an Exception boundary. On unexpected failure before response start, call process_api_http_error once and return its response without rethrowing. Expected HTTPException responses remain handled by their existing registration. Catch Exception, not BaseException, so cancellation propagates. Do not log separately in the middleware.
- **Output:** The downstream HTTP response on success or the formatter's generic 500 JSONResponse on unexpected failure. This boundary does not replace existing SSE handling after streaming starts or guarantee interception of body-send/transport failures.

## SQL function catalog

All functions below are async and perform parameterized SQL. Every input list includes the caller-owned connection; the function never acquires/closes it or commits/rolls back. Modifies describes database writes, locks, and transaction-setting changes, not business validation. Read-only means no database changes and no explicit row lock. Missing records return null or an empty array, not HTTP errors, except load_people which preserves requested missing user IDs with null names. Existence queries, counts, and write-row counts retain their documented Boolean or integer results; lock_organization returns None. Database exceptions propagate. All arrays contain dictionaries unless explicitly described as ID arrays. Returned columns are explicit; do not interpret “row” as an unspecified SELECT-all contract.

### core/utils/db/organizations.py

#### get_organization

Fetch organization information without locking or checking permission.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization ID.
- **Modifies:** Read-only. No lock argument and no explicit row lock.
- **Output:** Dictionary containing org_id: integer, org_name: string, leader_id: integer, register_ts: timestamp; null if absent. No HTTP error.

#### lock_organization

Coordinate mutations within one organization independently of authorization.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization ID.
- **Modifies:** Acquire FOR NO KEY UPDATE on the matching organization row until the caller commits or rolls back. Perform no permission checks or data changes. An absent row acquires no row lock; the caller separately checks existence or membership.
- **Output:** Async None in every normal case. Return no organization information, Boolean, or affected-row count. Database errors propagate; this function does not commit.

#### list_user_organizations

Fetch the organizations a user currently belongs to.

- **Inputs:** connection: caller-owned async database connection; user_id: integer member to look up.
- **Modifies:** Read-only.
- **Output:** Array containing org_id: integer, org_name: string, leader_id: integer, position: Member or Executive. No SQL ordering contract; the handler derives Leader and sorts by display role, then org_name ascending.

#### find_organization

Look up an exact normalized organization name.

- **Inputs:** connection: caller-owned async database connection; org_name: already trimmed, lowercase string.
- **Modifies:** Read-only.
- **Output:** Dictionary containing org_id: integer and org_name: string, or null. No fallback lookup here.

#### list_all_organizations

Fetch every organization name and ID for search fallback.

- **Inputs:** connection: caller-owned async database connection. No additional inputs.
- **Modifies:** Read-only.
- **Output:** Array containing org_id: integer and org_name: string, ordered by org_name ascending.

#### list_user_led_organizations

Find organizations whose leadership may prevent account deletion.

- **Inputs:** connection: caller-owned async database connection; user_id: integer proposed departing user.
- **Modifies:** Read-only.
- **Output:** Array containing org_id: integer, ordered by org_id ascending. The caller decides whether this blocks the action.

#### insert_organization

Create stable organization identity with the actual leader.

- **Inputs:** connection: caller-owned async database connection; org_name: normalized string; leader_id: integer existing user; register_ts: timezone-aware creation timestamp.
- **Modifies:** Defer only organizations_leader_membership for this transaction and insert one organizations row. The handler inserts the leader's Executive membership in the same transaction.
- **Output:** Integer generated org_id. No placeholder leader or promotion here.

#### update_organization_leader

Store an already-approved leadership transfer.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; leader_id: integer approved new leader.
- **Modifies:** Update only organizations.leader_id. No membership promotion or prerequisite check.
- **Output:** Integer affected-row count; zero when no organization matches.

#### delete_organization

Remove an organization and its organization-owned records.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization to remove.
- **Modifies:** Delete organizations row. Native cascades delete memberships, meetings, tasks, and task history; users and user-owned Requests/Messages remain.
- **Output:** Integer affected-organization-row count, excluding cascaded rows.

### core/utils/db/members.py

#### list_organization_members

Fetch current roster data without deriving display roles.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization.
- **Modifies:** Read-only; join belongs to users.
- **Output:** Array containing user_id: integer, user_name: string, first_name: string, last_name: string, position: Member or Executive. No SQL ordering contract; handler derives Leader and sorts role groups, then first_name, last_name, user_name ascending.

#### list_member_positions

Fetch current organization positions for one or many users, including derived leadership.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; user_ids: integer-ID array or null, default null. Null selects the whole roster; an empty array selects nobody. A single-user lookup passes a one-ID array. Repeated IDs produce one row per matching membership.
- **Modifies:** Read-only; join belongs and organizations. For each matching membership, derive Leader when user_id equals organizations.leader_id; otherwise use the stored belongs.position. Do not write Leader to the membership table, acquire an explicit row lock, validate eligibility, or make permission decisions.
- **Output:** Array of dictionaries containing user_id: integer and position: Member, Executive, or Leader, ordered by user_id ascending. IDs without membership, including nonexistent users, are omitted. A nonexistent organization returns an empty array. Callers use a user_id-to-position lookup and interpret an absent ID as None; no missing-user placeholder, Boolean, or HTTP error is returned. This replaces the separate single-user membership lookup.

#### list_user_memberships

Find every membership involved in account departure.

- **Inputs:** connection: caller-owned async database connection; user_id: integer departing user.
- **Modifies:** Read-only.
- **Output:** Array containing org_id: integer, user_id: integer, position: Member or Executive; org_id ascending.

#### insert_membership

Add a membership without overwriting an existing role.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; user_id: integer existing user; position: Member or Executive already chosen by caller.
- **Modifies:** Insert belongs row with ON CONFLICT DO NOTHING. No role changes or task cleanup.
- **Output:** Integer affected-row count: one when inserted, zero for an existing membership. Caller maps duplicates to 409.

#### update_member_role

Store an already-approved membership role.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; user_id: integer member; position: Member or Executive desired stored role.
- **Modifies:** Update only belongs.position. No validation, unchanged comparison, or assignment cleanup.
- **Output:** Integer affected-row count; zero if the membership is absent.

#### delete_membership

Remove one membership after the caller handles prerequisites.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; user_id: integer departing member.
- **Modifies:** Delete only the belongs row. No account deletion or task cleanup.
- **Output:** Integer affected-row count; zero if absent.

### core/utils/db/tasks.py

#### load_organization_tasks

Fetch complete current task state with fixed optional filters.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; task_ids: integer-ID array or null; meeting_id: integer or null; assignee_id: integer or null; task_visibility: all, executives, or null. All filters default null. Null task_ids means unrestricted; an empty array matches none.
- **Modifies:** Read-only. Choose highest task_history_id per task before assignment/visibility filtering. meeting_id matches any historical link through EXISTS; never only the creating meeting. Use fixed parameterized SQL, not a query builder.
- **Output:** Array of Internal complete task snapshots as defined above, ordered by task_id ascending. Every snapshot includes identity, latest visibility/status, content, assignments, source/editor, and timestamp. Tasks with no snapshot are omitted. Include assignee_people with current Person objects in shared person order, preserving missing IDs through a left join, for /meetings/read to consume without separate per-task name queries. Preserve the existing assignees ID array and other endpoint behavior. SQL makes no permission decisions.

#### load_task_history

Fetch every stored version of one task with source metadata.

- **Inputs:** connection: caller-owned async database connection; task_id: integer stable task ID already authorized by caller.
- **Modifies:** Read-only; left join source meetings.
- **Output:** Array of Internal complete task snapshots, including source_meeting_org_id: integer or null, source_meeting_visibility: all, executives, or null, and source_meeting_title: string or null. Order by task_history_id descending. The caller decides whether meeting_id/title may be exposed.

#### count_task_history

Count stored versions for task detail.

- **Inputs:** connection: caller-owned async database connection; task_id: integer task.
- **Modifies:** Read-only.
- **Output:** Integer snapshot count, including zero.

#### load_meeting_outcomes

Fetch history IDs needed to classify meeting-linked task outcomes.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; meeting_id: integer source meeting.
- **Modifies:** Read-only; include existing tasks in this organization with a historical link to this meeting.
- **Output:** Array containing task_id: integer, earliest_task_history_id: integer minimum ID for the task, meeting_task_history_id: integer ID of this meeting's unique snapshot. Order by task_id ascending. The caller filters current task access and compares IDs to count created versus updated tasks.

#### insert_task

Create stable task ownership before its first version.

- **Inputs:** connection: caller-owned async database connection; org_id: integer owning organization.
- **Modifies:** Insert one tasks row. The caller inserts its first snapshot in the same transaction.
- **Output:** Integer generated task_id.

#### insert_snapshot

Persist one already-computed manual task version.

- **Inputs:** connection: caller-owned async database connection; task_id: integer stable identity; editor: integer actor; snapshot: dictionary containing task_name: nonblank string, status: incomplete or complete, task_visibility: all or executives, overview: string, due_date: date or null, to_dos: ordered string array, assignees: deduplicated integer-ID array.
- **Modifies:** Insert exactly those seven changing fields plus task_id, editor, and null meeting_id into tasks_history. Let PostgreSQL allocate task_history_id and task_history_ts. Do not compute changes, copy an earlier source/editor/timestamp, or remove assignees here.
- **Output:** Integer generated task_history_id.

#### delete_task

Remove one task and all its versions.

- **Inputs:** connection: caller-owned async database connection; task_id: integer task to remove.
- **Modifies:** Delete tasks row and native history cascade. Meetings remain.
- **Output:** Integer affected-task-row count, excluding cascaded rows.

SQL filters retrieve requested data; they do not replace permission or eligibility checks. The latest-snapshot query uses fixed parameterized SQL without dynamically concatenated fields or predicates.

### core/utils/db/meetings.py

#### load_organization_meetings

Fetch meeting metadata, visibility, artifact statuses, and registrant identity.

- **Inputs:** connection: caller-owned async database connection; org_id: integer organization; meeting_id: integer occurrence or null, default null to select all meetings in the organization.
- **Modifies:** Read-only; left join users on the historical registrant ID. Compute effective meeting_time and has_happened in SQL. Build registered_by as a JSONB object with user_id from meetings and user_name, first_name, last_name from users, preserving null names after deletion. Do not read summary files or decide access.
- **Output:** Array of Raw meeting records defined above, including all Meeting list item fields, nested registered_by, and the extra metadata/Zoom fields listed in that record. No flat registrant fields or additional formatting helper are required. Order by meeting_time descending, then meeting_id descending. A missing meeting yields an empty array even when meeting_id is supplied.

#### set_meeting_visibility

Store an already-approved meeting audience.

- **Inputs:** connection: caller-owned async database connection; meeting_id: integer occurrence; meeting_visibility: all or executives.
- **Modifies:** Update only meetings.meeting_visibility. No linked-task writes, unchanged comparison, or artifact-status changes.
- **Output:** Integer affected-row count; zero if absent.

#### delete_meeting

Remove a meeting without deleting linked task history.

- **Inputs:** connection: caller-owned async database connection; meeting_id: integer occurrence.
- **Modifies:** Delete meetings row only. Historical source IDs and all tasks/snapshots remain; file cleanup is outside this plan.
- **Output:** Integer affected-row count; zero if absent.

### core/utils/db/users.py

#### check_user

Check whether the caller exists before recording a request.

- **Inputs:** connection: caller-owned async database connection; user_id: integer proposed caller.
- **Modifies:** Read-only; move the existing query from common.py without changing behavior.
- **Output:** Boolean SELECT EXISTS result. No HTTP error.

#### load_people

Fetch an ordered Person array while preserving historical IDs whose users no longer exist.

- **Inputs:** connection: caller-owned async database connection; user_ids: integer-ID array of requested people. An empty array returns an empty array; repeated IDs produce only one result per ID.
- **Modifies:** Read-only. Use the distinct requested IDs as the query's source and left join users, retaining the requested ID even when no user matches. Apply ordering in SQL. Do not infer membership eligibility or raise business errors.
- **Output:** Person array containing user_id: integer, user_name: string or null, first_name: string or null, last_name: string or null. Existing people sort by first_name, last_name, then user_name ascending. Missing users follow all existing users, ordered by user_id ascending, with all three name fields null. Return these rows directly; no separate person-formatting helper is needed. This function supplies displayed identities only. Assignment eligibility uses list_member_positions, not these name rows or additional user-existence queries.

#### delete_user

Delete an account after the caller completes all departures.

- **Inputs:** connection: caller-owned async database connection; user_id: integer account to remove.
- **Modifies:** Delete users row; native cascades remove its Requests, Messages, and remaining memberships. No leadership validation or task cleanup. Historical registrant/editor/assignee IDs remain.
- **Output:** Integer affected-user-row count, excluding cascaded rows.

These database modules are independent leaves. Native constraints enforce the remaining schema rules; API code enforces the Executive leader rule and other business prerequisites.

## Reusable information helper catalog

No helper below contains SQL, creates connections, commits, or adds an error formatter. Async helpers call the SQL catalog using the caller's connection. Their Modifies entries describe effects within that transaction; the caller still owns rollback/commit. Pure helpers leave their input records unchanged and return new values. Element require helpers are async existence/organization reads. The meeting reader removes diagnostic ID filtering. Neither acquires explicit row locks. All actor membership, role, and visibility decisions belong in handlers. Helpers may check record existence, compute changes, and validate assignee eligibility, but do not check whether the actor is allowed to perform an operation. Helpers that prepare manual task changes return them; handlers insert snapshots with the actor as editor. No endpoint-specific wrapper is added when inline handler logic is sufficient.

### core/utils/information/access.py

#### require_task

Load an existing current task in the selected organization without checking actor permissions.

- **Inputs:** connection: caller-owned connection; org_id: integer selected organization; task_id: integer task. No actor ID or position.
- **Modifies:** Read-only. Call load_organization_tasks for the one ID in org_id. Do not fetch membership or check visibility/authority; handlers own these checks.
- **Output:** Async Internal complete task snapshot. Missing, wrong-organization, or snapshot-less task raises generic controlled 422: Requested item is unavailable. A handler must check the returned task's visibility before returning its data to a reader.

#### require_meeting

Load an existing meeting in the selected organization without checking actor permissions.

- **Inputs:** connection: caller-owned connection; org_id: integer selected organization; meeting_id: integer occurrence. No actor ID or position.
- **Modifies:** Read-only. Call load_organization_meetings for one ID in org_id. Do not fetch membership or check visibility/authority; handlers own these checks.
- **Output:** Async Raw meeting record. Missing or wrong-organization meeting raises generic controlled 422: Requested item is unavailable. A handler must check the returned meeting's visibility before returning its data to a reader.

There is no general permission helper or access dictionary. Callers compare fetched positions directly: any non-null position proves membership, Executive or Leader permits Executive operations/restricted visibility, and Leader permits Leader operations. Use list_member_positions for both one-ID and multi-ID lookups and build the user_id-to-position lookup inline; do not add a wrapper for scalar extraction. Fetch actor and target IDs together when both are needed in the same organization, retaining actor_position and target_position separately. Missing IDs map to None. Reuse the acting user's position locally for detail/collection/source filtering; never accept it from request args or cache across requests. list_user_memberships still returns stored Member/Executive rows for account departure. Mutation handlers lock the organization before fetching positions; read-only helpers never acquire that lock.

### core/utils/information/tasks.py

#### validate_assignees

Check proposed assignments using current organization membership without fetching display people.

- **Inputs:** connection: caller-owned connection; org_id: integer organization; assignee_ids: proposed integer-ID array; task_visibility: all or executives.
- **Modifies:** Read-only through SQL helpers. Deduplicate IDs while preserving submitted order, then call list_member_positions once on the same connection, passing only those IDs. Build a user_id-to-position lookup and validate candidates in submitted order, not database result order. Do not call check_user or load_people or fetch unrelated roster members. No explicit row lock, writes, or transaction ownership; mutation handlers already hold the organization lock.
- **Output:** Async deduplicated integer-ID array in submitted order. On the first candidate ID absent from the lookup, raise controlled 422 with “Assignee is not a member of this organization.” This deliberately combines nonexistent users and existing nonmembers. all accepts Member, Executive, or Leader; executives accepts Executive or Leader and raises controlled 422 for an ineligible Member. Do not distinguish nonexistent accounts with an additional user-existence check.

#### visibility_effects

Find assignees removed by one transition from all visibility to executives visibility.

- **Inputs:** connection: caller-owned connection; org_id: integer organization; current_assignee_ids: integer-ID array currently assigned to the task; current_visibility: current all or executives; intended_visibility: proposed all or executives. No snapshot or task ID is passed.
- **Modifies:** No writes, explicit row locks, input mutation, or transaction ownership. First compare visibility values; when equal, raise controlled 409 with “Task visibility is unchanged.” before any membership queries. Only all to executives reads membership: call list_member_positions once on the same connection with org_id and the unique current_assignee_ids. Build a user_id-to-position lookup; Member or an absent ID means removal, while Executive and Leader remain. No per-assignee database calls or separate user-existence checks. For executives to all, return an empty array without membership queries and restore nobody. Mutation handlers already hold the organization lock; previews do not lock.
- **Output:** Async deduplicated integer-ID array of removed assignees, ordered by user_id ascending. Return an empty array when nobody must be removed, including every executives-to-all transition. Return no task ID, snapshot, visibility, or task collection. The caller retains the current task data and builds preview records or replacement snapshots itself. load_people supplies Person rows only when a preview needs names. An empty result does not mean the visibility is unchanged; equal input visibilities raise 409 instead.

#### change_task_field

Prepare a complete task snapshot with one of the four separately exposed fields changed.

- **Inputs:** connection: caller-owned connection; org_id: integer organization already locked by handler; task_id: integer task; field: internal overview, to_dos, due_date, or status selected by the handler; value: corresponding handler-validated string, ordered string array, native date or null, or status enum. No actor ID, actor position, or editor argument.
- **Modifies:** Read-only through require_task. The handler has already checked that the actor is Executive or Leader. Load the current task, compare field with value, and copy the seven changing fields with only field replaced. Trust handler field/value validation; do not repeat field-name, value-type, enum, or date checks. Do not check actor authority, acquire a lock, or insert history. No universal update endpoint.
- **Output:** Async dictionary containing task_name: string, status: incomplete or complete, task_visibility: all or executives, overview: string, due_date: date or null, to_dos: ordered string array, assignees: integer-ID array. Unchanged value raises controlled 409; require_task propagates 422 for unavailable task data. Completed tasks remain editable. The handler calls insert_snapshot with the known task_id and acting user_id as editor.

#### remove_user_assignments

Prepare assignment cleanup for tasks affected by demotion or departure.

- **Inputs:** connection: caller-owned connection; org_id: integer organization already locked by handler; member_user_id: integer person to unassign; visibility: all or executives, required. Here all means both task visibility groups; executives means executives-only tasks. No editor or Boolean filter argument.
- **Modifies:** Read-only through load_organization_tasks, filtering current assignee by member_user_id. Pass task_visibility=null when visibility is all so both groups are selected; pass executives when visibility is executives. Include completed tasks. For each current task copy the seven changing fields and remove the target ID, preserving all other values. Do not delete tasks, modify membership, check actor authority, acquire a lock, or insert snapshots.
- **Output:** Async array ordered by task_id ascending, each item containing task_id: integer and snapshot: dictionary of the seven resulting changing fields defined above. Return an empty array when there are no assignments to remove. The handler loops over these changes and calls insert_snapshot with its actor ID as editor in the same transaction.

Keep per-task copying/removal inline in remove_user_assignments; do not add a helper for that one-use expression. Permission checks and history authorship are handler responsibilities; SQL insert_snapshot retains its required editor argument.

### core/utils/information/members.py

#### remove_membership

Prepare assignment cleanup and delete one already-approved membership.

- **Inputs:** connection: caller-owned connection; org_id: integer organization already locked; member_user_id: integer departing member. The handler has already checked authority, target membership, and leadership restrictions.
- **Modifies:** Call remove_user_assignments with visibility all to prepare changes across both visibility groups, then db.members.delete_membership. Do not check actor permissions, delete the account, insert history, or own a transaction.
- **Output:** Async task-change array from remove_user_assignments, containing task_id and snapshot per affected task. The handler inserts those snapshots with its actor ID as editor before committing. Any failure rolls back membership deletion and history inserts together. Reused by removal, leaving, and account deletion.

### core/utils/information/meetings.py

#### filter_not_applied — retired

The old existing-task diagnostic filter is no longer part of the target summary contract. Remove its call and diagnostic-task queries from handle_read_meeting when implementing extraction. New not_applied entries have null task/history IDs, are already visibility-skipped tasks, and need only meeting-level access. Retain existing source comments marked DEPRECATED if matching runtime code is removed; do not add a replacement filtering wrapper.

#### load_meeting_summary

Read the final four-field summary artifact without making file failures fail the API. These changes are implemented alongside manual extraction.

- **Inputs:** meeting_id: internal integer ID identifying the file.
- **Modifies:** No writes, SQL, membership checks, name lookups, or status changes. Read SUMMARY_DIRECTORY from the environment, resolve relative configuration under core/, and read {meeting_id}.json with pathlib/json and asyncio.to_thread.
- **Output:** Dictionary containing topics and decisions as string lists or null; people_mentioned as stored Person objects or null; not_applied as skipped-task entries or null. Remove error_reason. Missing/unreadable/invalid-root files return four null fields; malformed individual fields are null while valid siblings survive. Empty lists stay empty. Invalid person/skipped-task entries make their field unavailable rather than converting old diagnostic formats.

Topics, decisions, and people_mentioned retain generated order. Sort not_applied by task_name ascending with stable submission-order ties. Its person arrays use the shared person order saved at generation. Do not look up current people or diagnostic-task access from these entries. Created tasks are absent from this file and remain database-owned.

Resolve configured relative paths under core/, not utils/ or the working directory. Unset/empty SUMMARY_DIRECTORY returns unavailable fields, not a server-root fallback. Runtime does not read .env. Meeting reads never change statuses on file errors; POST /meetings/summary separately marks an unavailable ready transcript as transcript error and handles generation failures as summary error. The writer and storage sequence are specified in zoom.md.

## Inline handler rules for complete implementation

The Executive leader rule is enforced by API workflows, not database triggers. Registration creates an Executive membership; member-role changes reject the current Leader as a target; transfer promotes the recipient before changing leader_id; removal, departure, and account deletion reject a current Leader. Retain organizations_leader_membership to enforce membership existence. Existing Information mutation handlers explicitly call lock_organization before final current-state validation and hold it through commit. The new manual summary writer follows its separately approved transaction in zoom.md; additional extraction concurrency and shared transcript/extraction guarding are deferred, so do not infer a new long-lived organization lock for model execution. Account deletion may discover memberships and reject existing leadership first without writing, but must recheck after locking all affected organizations. Direct SQL and other writers must preserve the Executive position themselves.

Each handler performs its own type/enum/default validation after shared verification. The catalog below gives each handler's composition. Reused SQL/helper names refer only to the catalogs above.

- Current task data is selected by highest history ID; latest visibility controls access to the entire history. Old visibility values never grant fallback access. History entries are projected inline from complete rows, and source identities are included only for an existing source in the task organization whose visibility permits the current position: all for any member, executives only for Executive or Leader. Otherwise omit source ID/title. Editor names are resolved through load_people; select the editor's Person row by ID, retaining null names after deletion.
- Task creation supplies incomplete state, validated assignees, all changing fields, and editor=caller; it inserts ownership and its first snapshot together. Task field changes, visibility changes, and assignment changes append complete manual snapshots, with no meeting_id. All edits allow completed tasks.
- Task assignee handler deduplicates both add and remove arrays while preserving their submitted order, then checks overlap and two empty arrays before its action transaction. Inside, compare the sets with the latest stored set: already-present additions and absent removals are 409. Validate additions with validate_assignees, then construct one resulting snapshot inline. No full-set replacement API or partial application.
- visibility_effects receives only connection, org_id, current_assignee_ids, current_visibility, and intended_visibility. It raises 409 for equal visibility and queries membership only for all-to-executives transitions. For a direct task visibility change, call it once and let its unchanged error propagate. Meeting preview/application still loads every historically linked task, including completed tasks, but skips tasks whose latest visibility already equals the intended value before calling this helper. This prevents an already-correct linked task from aborting a batch. Loop sequentially over the remaining tasks using the same connection. Callers construct preview entries or copy the seven changing fields, set intended visibility, and remove returned IDs themselves. Each differing task gets one complete snapshot when applying, even if the removed-ID array is empty; preserve other fields and never restore assignments when reopening. Preview returns an empty modified_tasks array if all linked tasks already match. Application raises 409 only if neither the meeting nor any requested linked task changes. The meeting's own unchanged visibility does not block changes to linked tasks. Preview performs no writes; apply recomputes effects rather than comparing preview output. If apply_to_linked_tasks is false, meeting application neither calls visibility_effects nor changes linked tasks.
- Member-role handler checks target existence, that it is another member rather than Leader, and role difference inline. On demotion only, call remove_user_assignments with visibility executives, insert each returned task snapshot with the actor as editor, then call update_member_role. A promotion restores no assignments. No API formatting or validation is hidden in the database update.
- Role preview uses the same actor/target checks as application, including rejecting an unchanged requested role with 409, and reads latest executives-only assignments only for Executive-to-Member changes. Assemble removed_assignment inline with task_id, task_name, task_status, task_visibility. Promotion/no removal returns an empty array.
- Leadership transfer checks recipient membership/self-transfer inline, promotes a Member recipient first, then updates leader_id. Former Leader remains Executive; no task assignment changes.
- Member removal checks authority and ordinary-Member target inline; Executive removal before demotion is 409, Leader removal is prohibited. Departure rejects a Leader with 409. Both call shared remove_membership, then insert its returned task changes with the actor as editor in the same transaction.
- Account deletion first queries all led organizations and rejects with the exact transfer-first 409 before any change. It then loads memberships, calls lock_organization for all organizations in ascending order, re-reads list_member_positions for the actor ID in each organization and rejects a Leader position, calls remove_membership per membership and inserts its returned task changes with the departing caller as editor, then deletes the user last. All in one transaction. No separate account-deletion helper.
- Organization creation defers only organizations_leader_membership through insert_organization and calls insert_membership as Executive in the same transaction. Join inserts Member only and reports duplicate count as 409. Name normalization and unique-conflict explanations are handler-owned. Search does exact normalized lookup; no match falls back to listing all organizations.
- Deletion handlers call lock_organization, then list_member_positions for the actor ID and compare its position: meeting/task permit Executive or Leader, organization permits only Leader. Organization/task native cascades remove their children. Meeting deletion preserves tasks/history. Organization deletion preserves user accounts and their Requests/Messages. User deletion removes their Requests/Messages and retains historical editor/assignee/registrant IDs with nullable displayed names.
- Meeting detail first authorizes the meeting, then queries latest linked tasks and filters visibility by the caller's already-fetched position without additional membership queries. Retrieve outcome rows; earliest history ID equal to meeting history ID means created, otherwise updated. Count only currently permitted task IDs, including zero counts. Latest task display values are independent of those historic outcomes. A deleted task counts nowhere.
- not_applied contains only visibility-skipped task entries with null task/history IDs. Do not query diagnostic-task rows or call filter_not_applied. Anyone with current meeting access can read these entries and their stored names.

## Handler catalog and exact API contracts

Every handler below is async and accepts only Request as its Python parameter. It first calls parse_api_input from utils.verify.verify and then validates the args in its Inputs description. The common top-level integer user_id is always the actor; args fields are expanded below. Every call first commits a Request through parse_api_input, including read-only and preview APIs. Modifies below describes additional domain changes. Every mutation of an existing organization explicitly calls lock_organization before final authority checks and current-snapshot preparation, holding the lock through completion; previews and ordinary reads do not. Account deletion may perform its read-only membership discovery and early leadership rejection first, then locks every affected organization before final checks and changes. Registration creates a new organization rather than locking a nonexistent row. The database calls receive the action connection plus the listed values. Every membership lookup below calls list_member_positions with connection, org_id, and a user_ids array. Build positions_by_user_id inline; missing IDs map to None. Retain actor_position for this action, and target_position separately where needed. Fetch actor and target IDs in one batch when both are needed. member-role args.position is the requested stored role and never the actor's authority. None and insufficient authority are interpreted only by handlers as controlled 422; no database helper raises those errors. Self-join intentionally accepts nonmembers. Calls to require_task and require_meeting pass only connection, org_id, and the element ID; these helpers enforce existence/organization, not actor permission. For task/meeting entry points, both absent caller membership and an inaccessible item use the same generic unavailable 422 as missing data. Read handlers reject executives visibility unless actor_position is Executive or Leader. Role checks remain in handlers; an Executive-authorized mutation already permits both visibility groups. The four field handlers check authority themselves, pass a fixed field name and validated value to change_task_field, then insert its returned snapshot with actor user_id as editor. Cleanup handlers similarly persist snapshots returned by remove_user_assignments or remove_membership. No information helper accepts an editor argument. All normal HTTP errors use a string detail only. The named returned shapes refer to the full field definitions earlier in this document, not unspecified response models.

### core/handlers/organizations.py

#### handle_read_organization — /organizations/read

Read the organization roster and display roles.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer selected organization.
- **Modifies:** No domain writes.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; reject None; get_organization for org_name and leader_id; list_organization_members; derive display positions and sort inline.
- **Output:** HTTP 200 with org_name, people_count, and current people containing user_id, user_name, first_name, last_name, position.

#### handle_list_organizations — /organizations/list

List the caller's current organizations.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: Empty object.
- **Modifies:** No domain writes.
- **Workflow:** list_user_organizations; derive the caller's display position and sort inline.
- **Output:** HTTP 200 with organizations containing org_id, org_name, position.

#### handle_search_organizations — /organizations/search

Find an exact organization name or offer the complete existing list.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: query: string exact-name search, trimmed and lowercased; empty allowed.
- **Modifies:** No domain writes.
- **Workflow:** find_organization; if no exact match call list_all_organizations. Assemble the result inline.
- **Output:** HTTP 200 with found: boolean and organizations: array of org_id and org_name; one exact match or all organizations.

#### handle_register_organization — /organizations/register

Create an organization led by the caller.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_name: string new unique normalized name.
- **Modifies:** Insert the organization and the caller's Executive membership atomically; defer only organizations_leader_membership.
- **Workflow:** trim/lowercase org_name and reject a blank value with 422; insert_organization then insert_membership with Executive in the same transaction; translate the unique-name conflict to 409.
- **Output:** HTTP 201 with org_id and normalized org_name only.

#### handle_delete_organization — /organizations/delete

Delete an organization with Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer organization to permanently remove.
- **Modifies:** Delete the organization and cascade its memberships, meetings, tasks, and history; preserve users and user-owned chat.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Leader; delete_organization.
- **Output:** HTTP 204, no body.


Roster order is Leader, Executive, Member; then first_name, last_name, user_name ascending. Organization-list order is caller Leader, Executive, Member; then org_name ascending. Search/fallback order is org_name ascending. No collection is returned by deletion or creation.

### core/handlers/members.py

#### handle_add_member — /organizations/add-member

Let the caller join an existing organization as Member.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer organization the caller joins. No member_user_id.
- **Modifies:** Insert only the caller's Member membership; never overwrite an existing role.
- **Workflow:** lock_organization; get_organization; reject a missing row inline; insert_membership as Member; interpret duplicate count inline.
- **Output:** HTTP 204, no body.

#### handle_preview_member_role — /organizations/member-role-preview

Preview restricted assignments removed by a proposed demotion.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; member_user_id: integer different target member; position: Member or Executive proposed role.
- **Modifies:** No domain writes or organization lock; the result does not reserve later effects.
- **Workflow:** list_member_positions for actor and target IDs together; build positions_by_user_id and select actor_position and target_position, defaulting missing IDs to None; require actor_position Leader; reject target_position None, self, or Leader; reject an unchanged requested role with 409; load_organization_tasks for target/exec-only when demoting.
- **Output:** HTTP 200 with removed_assignment containing task_id, task_name, task_status, task_visibility.

#### handle_change_member_role — /organizations/member-role

Change another member's stored role with Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; member_user_id: integer target; position: Member or Executive desired role.
- **Modifies:** On demotion, append snapshots removing restricted assignments, including completed tasks; update belongs.position in the same transaction. Promotion restores no assignments.
- **Workflow:** lock_organization; list_member_positions for actor and target IDs together; build positions_by_user_id and select actor_position and target_position, defaulting missing IDs to None; require actor_position Leader; reject target_position None, self, or Leader; compare target_position with args.position and reject an unchanged value with 409; when demoting, remove_user_assignments with visibility executives and insert each returned snapshot with actor user_id as editor; update_member_role.
- **Output:** HTTP 204, no body.

#### handle_transfer_leadership — /organizations/transfer-leadership

Transfer leadership to another current organization member.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; new_leader_user_id: integer recipient who already belongs.
- **Modifies:** Promote the recipient to Executive if needed and update organizations.leader_id atomically. Former Leader remains Executive; task assignments remain.
- **Workflow:** lock_organization; list_member_positions for actor and recipient IDs together; build positions_by_user_id and select actor_position and target_position, defaulting missing IDs to None; require actor_position Leader; reject None or self-transfer and use target_position to determine promotion; update_member_role if promotion is needed; update_organization_leader.
- **Output:** HTTP 204, no body.

#### handle_remove_member — /organizations/remove-member

Remove an ordinary Member with Executive or Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; member_user_id: integer ordinary Member to remove.
- **Modifies:** Remove the target membership and append its assignment-cleanup snapshots atomically. remove_membership deletes membership before returning the prepared changes; the handler inserts those snapshots before committing. Preserve the account.
- **Workflow:** lock_organization; list_member_positions for actor and target IDs together; build positions_by_user_id and select actor_position and target_position, defaulting missing IDs to None; require actor_position Executive or Leader; reject missing target membership with 422 or a Leader target as prohibited; reject an Executive target with 409 explaining that demotion is required; proceed only for Member; remove_membership; insert each returned task snapshot with actor user_id as editor.
- **Output:** HTTP 204, no body.

#### handle_leave_organization — /organizations/leave

Let a non-Leader leave their organization.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer membership the caller leaves. No target user argument.
- **Modifies:** Remove the caller membership and append its assignment-cleanup snapshots atomically. remove_membership deletes membership before returning prepared changes, and the handler inserts them before committing. Preserve the account.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; reject None; reject actor_position Leader with the transfer-first conflict; remove_membership for caller; insert each returned task snapshot with actor user_id as editor.
- **Output:** HTTP 204, no body.


Preview entries are ordered by task_id ascending and report current, not historical, state. Other membership responses contain no collection. Do not return a roster or changed tasks after applying a membership change.

### core/handlers/meetings.py

#### handle_list_meetings — /meetings/list

List meeting metadata currently visible to the caller.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer selected organization.
- **Modifies:** No domain writes.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; reject None; load_organization_meetings; omit executives rows unless actor_position is Executive or Leader; select the documented Meeting list item keys from each remaining row directly, retaining the SQL-built registered_by dictionary.
- **Output:** HTTP 200 with meetings: Meeting list item array.

#### handle_read_meeting — /meetings/read

Read accessible meeting metadata, current linked tasks, and the four final summary fields.

- **Inputs:** request with user_id and args.org_id, args.meeting_id.
- **Modifies:** No domain writes or status changes.
- **Workflow:** list_member_positions for actor ID; reject absent membership; require_meeting and enforce current meeting visibility. Select the documented metadata, query latest linked tasks, and filter current task visibility before projecting/counting. Consume current assignee_people from that query, not per-task load_people calls. Read load_meeting_summary and return its stored people/skipped-task names directly. Remove old diagnostic-ID collection, diagnostic-task queries, and filter_not_applied.
- **Output:** HTTP 200 with flattened Meeting detail; people_mentioned is a stored Person list, not strings; not_applied is visibility-skipped tasks with null IDs; no error_reason.

#### handle_generate_meeting_summary — /meetings/summary

- **Inputs:** user_id and args.meeting_id only; derive organization from the meeting.
- **Authority:** Executive or Leader; summary_status pending/error and transcript_status ready. Reject processed summaries before mutation.
- **Workflow and functions:** Follow the approved ordered call sequence and five new function contracts in [zoom.md](zoom.md#manual-summary-extraction-implementation), including full-source model inputs, summary_submission, current member validation, individual visibility skips, source history insertion, final JSON, transactional ready status, and error/temp cleanup.
- **Output:** Empty HTTP 204 after generation and storage. This route and the reader changes above are implemented.
- **Failure distinction:** An unavailable ready transcript sets transcript_status error and leaves summary_status unchanged. Model/tool/result/application failures roll back created tasks and attempt summary_status error separately.

#### handle_preview_meeting_visibility — /meetings/visibility-preview

Preview task visibility and assignment effects across every linked task.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; meeting_id: integer; meeting_visibility: all or executives proposed audience.
- **Modifies:** No domain writes or organization lock; do not reserve or persist the preview.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_meeting; load_organization_tasks linked to meeting; skip linked tasks already at the intended visibility; for each remaining task await visibility_effects with connection, org_id, current assignee IDs, current visibility, and intended visibility; assemble task_id, task_name, current task_status, proposed task_visibility from known snapshot/input; load_people for removed IDs and attach removed_assignees Person arrays.
- **Output:** HTTP 200 with modified_tasks containing task_id, task_name, current task_status, resulting task_visibility, removed_assignees.

#### handle_change_meeting_visibility — /meetings/visibility

Change meeting visibility and optionally all historically linked tasks.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; meeting_id: integer; meeting_visibility: all or executives desired audience; apply_to_linked_tasks: boolean, default false.
- **Modifies:** Update meeting visibility when changed. If requested, append one snapshot per changed linked task combining visibility and assignment removals; include completed tasks. Apply atomically; reopening restores no assignments.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_meeting; when apply_to_linked_tasks is true, load linked current tasks, skip those already at the intended visibility, and loop over the rest, awaiting visibility_effects with their current assignee IDs and both visibilities; copy and insert one complete snapshot for each differing task, setting the intended visibility and removing returned IDs; set_meeting_visibility if needed. Reject no change across both meeting and tasks inline.
- **Output:** HTTP 204, no body.

#### handle_delete_meeting — /meetings/delete

Delete a meeting with Executive or Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; meeting_id: integer occurrence to remove.
- **Modifies:** Delete only the meeting row; preserve tasks/history and historical source IDs. Artifact cleanup is deferred.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_meeting; delete_meeting.
- **Output:** HTTP 204, no body.


Meeting lists sort by meeting_time descending and meeting_id descending. Detail task entries and preview effects sort by task_id ascending. People use the shared order. Detail summary lists preserve file order. Diagnostics sort by task_name ascending with null names last, then message ascending, then task_id ascending with null IDs last. Mutations return no collection.

### core/handlers/tasks.py

#### handle_list_tasks — /tasks/list

List currently visible tasks, optionally limited to the caller's assignments.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; scope: all or mine.
- **Modifies:** No domain writes.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; reject None; load_organization_tasks, optionally filtering caller assignments; omit executives rows unless actor_position is Executive or Leader, then group/project inline and use load_people.
- **Output:** HTTP 200 with completed_tasks and incompleted_tasks: Task list item arrays.

#### handle_create_task — /tasks/create

Create an incomplete task with Executive or Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_name: nonblank string; task_visibility: all or executives, default all; overview: string, default empty; due_date: date string or null, default null; to_dos: string array, default empty; assignee_ids: integer array, default empty.
- **Modifies:** Insert task ownership and its first complete manual snapshot atomically, with caller as editor and no meeting source.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; await validate_assignees with connection, org_id, assignee_ids, task_visibility; insert_task; insert_snapshot with incomplete state and caller editor.
- **Output:** HTTP 201 with task_id only.

#### handle_read_task — /tasks/read

Read a task's current complete frontend detail.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer current task.
- **Modifies:** No domain writes.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; reject absent membership with the generic unavailable 422; require_task; reject executives visibility with the same explanation unless actor_position is Executive or Leader; count_task_history; load_people. Project inline.
- **Output:** HTTP 200 with Task detail.

#### handle_read_task_history — /tasks/history

Read task versions under the latest task visibility rule.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer task whose history is requested.
- **Modifies:** No domain writes.
- **Workflow:** list_member_positions for actor ID; select actor_position or None; reject absent membership with the generic unavailable 422; require_task; reject latest executives visibility with the same explanation unless actor_position is Executive or Leader; load_task_history; load_people. Project source access/editor/history inline.
- **Output:** HTTP 200 with task_id, current task_name, history: complete History entries.

#### handle_change_task_overview — /tasks/overview

Replace a task's overview, including on a completed task.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; overview: replacement string, empty allowed.
- **Modifies:** Append one complete manual snapshot changing overview only; empty string clears it.
- **Workflow:** validate overview using this endpoint's declared type and allowed values; lock_organization; list_member_positions for actor ID; select actor_position and require Executive or Leader; change_task_field with connection, org_id, task_id, internal field overview, and its validated value; insert_snapshot with the returned snapshot and actor user_id as editor.
- **Output:** HTTP 204, no body.

#### handle_change_task_to_dos — /tasks/to-dos

Replace the ordered to-do descriptions.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; to_dos: replacement ordered string array, empty allowed.
- **Modifies:** Append one complete manual snapshot changing to_dos only; an empty array clears it.
- **Workflow:** validate to_dos using this endpoint's declared type and allowed values; lock_organization; list_member_positions for actor ID; select actor_position and require Executive or Leader; change_task_field with connection, org_id, task_id, internal field to_dos, and its validated value; insert_snapshot with the returned snapshot and actor user_id as editor.
- **Output:** HTTP 204, no body.

#### handle_change_task_due_date — /tasks/due-date

Replace or clear a task due date.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; due_date: date string or null to clear.
- **Modifies:** Append one complete manual snapshot changing due_date only; null clears it.
- **Workflow:** validate the YYYY-MM-DD date or null, then parse it to a native date or null; lock_organization; list_member_positions for actor ID; select actor_position and require Executive or Leader; change_task_field with connection, org_id, task_id, internal field due_date, and its validated value; insert_snapshot with the returned snapshot and actor user_id as editor.
- **Output:** HTTP 204, no body.

#### handle_change_task_status — /tasks/status

Mark a task complete or incomplete.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; status: incomplete or complete.
- **Modifies:** Append one complete manual snapshot changing status only.
- **Workflow:** validate status using this endpoint's declared type and allowed values; lock_organization; list_member_positions for actor ID; select actor_position and require Executive or Leader; change_task_field with connection, org_id, task_id, internal field status, and its validated value; insert_snapshot with the returned snapshot and actor user_id as editor.
- **Output:** HTTP 204, no body.

#### handle_change_task_visibility — /tasks/visibility

Change task visibility and remove assignments made ineligible by that change.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; task_visibility: all or executives.
- **Modifies:** Append one complete manual snapshot containing both the new visibility and resulting assignee set. Latest visibility governs the entire history; reopening restores no assignments.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_task; await visibility_effects with connection, org_id, current assignee IDs, current visibility, and intended visibility, letting its 409 propagate for an unchanged value; copy its seven changing fields, set proposed visibility, remove returned IDs, and call insert_snapshot with the caller as editor.
- **Output:** HTTP 204, no body.

#### handle_change_task_assignees — /tasks/assignees

Add and remove task assignees in one atomic action.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer; add: integer array of IDs to assign; remove: integer array of IDs to unassign.
- **Modifies:** Append one complete manual snapshot with the resulting assignee set, leaving other fields unchanged. Any invalid addition/removal prevents all changes.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_task; using the arrays already deduplicated during argument validation, check current already-assigned additions and absent removals inline in submitted order, raising 409 on the first conflict; await validate_assignees for add IDs using the current task visibility and same connection; form resulting snapshot inline; insert_snapshot.
- **Output:** HTTP 204, no body.

#### handle_delete_task — /tasks/delete

Delete a task with Executive or Leader authority.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: org_id: integer; task_id: integer task to delete with its history.
- **Modifies:** Delete the task and cascade its full history; preserve meetings.
- **Workflow:** lock_organization; list_member_positions for actor ID; select actor_position or None; require actor_position Executive or Leader; require_task; delete_task.
- **Output:** HTTP 204, no body.


incompleted_tasks sorts by due_date ascending, nulls last, then task_id ascending. completed_tasks sorts by due_date descending, nulls last, then task_id ascending. History sorts by task_history_id descending, not recorded_ts. to_dos preserve order. Assignee arrays use the shared person order. Other responses contain no collection.

### core/handlers/users.py

#### handle_delete_user — /users/delete

Delete the caller's account after departing every organization.

- **Inputs:** request: FastAPI Request with the shared actor user_id and args envelope. args: Empty object. Top-level user_id identifies the account to remove.
- **Modifies:** Reject any leadership before changes, lock organizations by ID, recheck leadership, remove all assignments and memberships, then delete user last. Native cascades delete the caller's Requests/Messages; preserve historical user IDs. One transaction for all domain changes.
- **Workflow:** after request recording, reject an occupied per-user guard with 409; reserve that same guard with this request_id throughout deletion; list_user_led_organizations and reject leadership; list_user_memberships; lock_organization for each organization in ascending ID order; list_member_positions for actor ID in each and reject Leader; remove_membership per organization and insert each returned snapshot with the departing actor user_id as editor; delete_user last. Release only this request's guard ownership in finally, including on cancellation or failure. Chat preparation must recheck caller existence after acquiring its guard, before saving messages, so preparation admitted before successful account deletion fails with controlled 422 instead of starting generation. Preserve Request-before-guard ordering. The information account endpoint and this admission recheck remain future implementation work.
- **Output:** HTTP 204, no body.


No collection is returned. Failure to satisfy the leadership prerequisite changes nothing anywhere.


## Implementation order

| Step | Files/functions in dependency order | Result |
| --- | --- | --- |
| 1 | utils/db/common.py save_request; utils/db/users.py check_user/load_people/delete_user; existing utils/verify/verify.py import adjustment. | Every SQL function uses connection; shared verification commits its earlier Request transaction outside those functions. |
| 2 | utils/db/organizations.py: all nine SQL functions; utils/db/members.py: all six SQL functions. | Organization/member queries and writes exist as independent leaf modules, without HTTP validation. |
| 3 | utils/db/tasks.py: load_organization_tasks, load_task_history, count_task_history, load_meeting_outcomes, insert_task, insert_snapshot, delete_task; utils/db/meetings.py all three SQL functions. | All remaining SQL operations exist without policy or response shaping. |
| 4 | utils/information/access.py: require_task, require_meeting. | Task/meeting existence and organization checks only; handlers own membership, role, and visibility checks and explicitly call lock_organization. |
| 5 | utils/information/tasks.py validate_assignees, visibility_effects, change_task_field, remove_user_assignments. | Async batched assignment validation and per-task visibility-transition effects using list_member_positions, plus snapshot preparation for field edits and assignment cleanup; handlers perform authority checks and history inserts; ordered display people come from load_people. |
| 6 | utils/information/members.py remove_membership. | Shared cleanup preparation and membership deletion use the caller connection; handlers insert returned changes with actor attribution. |
| 7 | Summary reader implements the extraction/read contract in zoom.md. | Target reader has four fields, stored Person/skipped-task shapes, no error_reason, and no filter_not_applied diagnostic lookup; paths remain core-relative. |
| 8 | handlers/organizations.py five handlers. | Inline argument checks and exact organization response contracts. |
| 9 | handlers/members.py six handlers; handlers/users.py one handler. | Role, transfer, removal, departure, and account workflows use SQL-only db functions and shared reasoning helpers. |
| 10 | handlers/tasks.py eleven handlers. | Four field edits reuse change_task_field; other one-off endpoint decisions remain inline. |
| 11 | Six meeting handlers, including manual summary extraction in zoom.md. | Preserve visibility/deletion behavior; implement revised read fields alongside manual extraction. |
| 12 | main.py imports for the 28 information handlers and 28 explicit add_api_route calls with POST and success status. | Existing middleware/formatter and application lifetime are reused; frontend error details remain controlled. |

## Scope boundaries

Do not implement runtime code while editing this plan. Keep existing Information behavior except the extraction/read changes. Reuse chat model construction only as described in zoom.md; do not refactor chat execution or persistence. Shared check_user/save_request already take connection in the current code; preserve that ownership pattern. The action connection is opened by the handler and passed into all SQL functions and asynchronous reasoning helpers.

Zoom account connection, registration, and manual transcript retrieval are implemented under zoom.md. The manual summary writer/retry is implemented. Evidence storage, embeddings, RAG, task matching, and automatic processing remain outside this extension. No assignment acknowledgement storage or server badges. No universal task/profile/name editor. No soft deletion, preview tokens, optimistic revision checks, write retries, or new error-handling functions. Future file-artifact cleanup remains separately designed. Native database constraints and the single action transaction remain required.

## Excluded extraction/read choices

- Decided to not keep error_reason, string-only people_mentioned, generic diagnostic messages, or old diagnostic-task filtering in the target meeting read.
- Decided to not store created tasks or their assignees in the summary file; return their latest database state and include current names in the task query.
- Decided to not refresh stored people_mentioned or skipped-task names from current users.
- Decided to not reuse manual insert_snapshot for meeting-sourced task histories.
- Decided to not add task matching, automatic processing, or summary concurrency guards in this extension.
- Decided to not treat an unavailable ready transcript as a summary-generation error.
- Decided to not execute runtime code or tests while reconciling these documents. The complete extraction exclusions remain at the end of zoom_description.md.
