# Information API implementation

> Use the [custom-role change plan](custom_roles.md) for the planned route and helper catalogs. This document records the fixed-role implementation until the cutover.

## Scope and module ownership

The 29 Information POST routes implement organization membership, meetings, tasks, histories, account deletion, and manual summary generation. [information_description.md](information_description.md) defines response fields, ordering, and endpoint decisions. [session.md](session.md) covers account creation/login/logout; [zoom.md](zoom.md) covers Zoom registration, source retrieval, and summary extraction.

Paths are relative to the repository root. Runtime uses namespace packages with direct function imports, ordinary dictionaries, async psycopg connections, and parameterized SQL. No ORM, DTO, service layer, or additional dependency is involved.

| File | Responsibility |
| --- | --- |
| core/main.py | Lifespan resources, explicit route registration, middleware, and shared HTTP error formatting |
| core/handlers/organizations.py | Organization discovery, registration, roster reads, and deletion |
| core/handlers/members.py | Joining, role preview/change, leadership transfer, removal, and departure |
| core/handlers/tasks.py | Task lists/details/history and manual task mutations |
| core/handlers/meetings.py | Meeting lists/details, visibility preview/change, deletion, and summary generation |
| core/handlers/users.py | Public creation/login, logout, and protected account deletion |
| core/utils/common/credential.py | validate_api_request, validate_session, password hashing/verification |
| core/utils/common/verify.py | ID/login validation and session-independent JSON parsing |
| core/utils/common/guards.py | shield_operation for blocking filesystem mutations |
| core/utils/information/members.py | Role comparisons, current-member/Executive/Leader checks, visibility, membership cleanup |
| core/utils/information/tasks.py | Task access checks, input/assignee validation, visibility effects, snapshot preparation |
| core/utils/information/meetings.py | Meeting access checks, stored-summary reading, submission validation and preparation |
| core/utils/db/ | SQL functions cataloged below; caller-owned connections and no HTTP policy |
| core/utils/harness/summary.py | Fixed summary prompt, summary_submission, and model invocation |
| core/db/create.sql and delete.sql | Explicit fresh schema setup and removal; no runtime schema updates |

## Request, access, and transaction rules

1. All Information handlers call validate_api_request(request). It generates a correlation ID/time, calls parse_request_envelope, validates the Bearer session, commits refresh or expired-session deletion, then logs accepted metadata. No Request table or stored arguments remain.
2. Handlers validate endpoint arguments before opening their action transaction. The top-level user_id is the actor. Local IDs use validate_id: actual integers in PostgreSQL signed 32-bit range, excluding bool. Dates use exact YYYY-MM-DD or null; titles retain capitalization.
3. The action connection is shared by SQL and information helpers. Connection exit commits success or rolls back failed action writes. Authentication's earlier commit is independent.
4. Reads and previews use current database membership/visibility without organization locks or Repeatable Read. Mutation handlers lock the selected organization before checks and writes. Account deletion locks all discovered organizations by ascending org_id. Registration creates its own row instead.
5. Read helpers derive ownership from the task/meeting. /tasks/read, /tasks/history, /meetings/read, and /meetings/visibility-preview do not require frontend org_id; an extra org_id is ignored. List/create and ordinary task/meeting mutations still require it. Change helpers lock the supplied org_id, match the stored item's org_id, check Executive authority, then return the authorized row/snapshot.
6. Missing/inaccessible task or meeting returns 422 with Requested item is unavailable. Deliberate validation errors are 422, duplicates/unchanged values/prerequisite conflicts 409, reads/previews 200, creation 201, and successful mutations empty 204.
7. main.process_api_http_error maps recognized pool/connection unavailability to 503 and unexpected errors to generic 500. Handlers do not duplicate this classification or log primary failures again. Cancellation propagates.

Roles are Role.Member = 1, Role.Executive = 2, Role.Leader = 3, using IntEnum for minimum-role comparisons. belongs stores Member/Executive only; organizations.leader_id derives effective Leader. Membership and user-organization lists return only that effective position plus their identity fields. SQL orders these results by Leader, Executive, Member, then names. No separate membership-role SQL query is needed.

## Data shapes

- Person: user_id, user_name, first_name, last_name. Missing historical users retain their ID with null names. People sort by first_name, last_name, user_name; missing users last by ID.
- Complete task snapshot: task_id, org_id, task_history_id, task_name, status, task_visibility, overview, due_date, to_dos, assignees, meeting_id, editor, task_history_ts. assignees are IDs internally. Latest means highest task_history_id, selected before filtering visibility/assignment.
- Task preview: task_id, task_name, status, task_visibility, due_date, assignees. No overview/to_dos or history ID. Task detail adds overview, to_dos, history_count and expands assignees to Person objects.
- Task history: full mutable fields plus task_history_id/task_history_ts, historical Person assignees, nullable Person editor, and source meeting_id/title only if that source still exists and is visible. Latest task visibility authorizes the entire history. SQL source aliases are meeting_visibility and meeting_title; no duplicate source organization field.
- Raw meeting: load_meeting_row returns the stored row, including org_id, scheduled_time, actual_time, UUID, and statuses. Display detail: load_meeting_detail returns org_id and the display projection with meeting_time, has_happened, Zoom number/link, visibility/statuses, and nested registered_by. The frontend projection excludes internal org_id and raw timing/UUID/registration-time fields.
- Meeting task item: task_id, task_history_id, task_name, status, due_date, assignees as Person objects. load_meeting_related_tasks also supplies current task_visibility and created_by_meeting for filtering/counting.
- Final summary artifact: topics, decisions, people_mentioned, not_applied. not_applied entries have exactly task_name, overview, to_dos, due_date, assignees. Mentioned/skipped people use generation-time names; applied tasks are read from current database snapshots.

## SQL function catalog

Every function receives connection first. SQL helpers do not borrow/commit/close connections, normalize input, validate authority, or raise business HTTP errors. Functions may call another SQL function in the same module, as insert_task does. They return native rows, IDs, counts, or None. Mutable snapshot fields are task_name, status, task_visibility, overview, due_date, to_dos, assignees; insertion never copies old history metadata.

### core/utils/db/organizations.py

| Function | Inputs after connection | Database work | Output |
| --- | --- | --- | --- |
| get_organization | org_id | Read org_id/name, leader_id, register_ts | Row or None |
| lock_organization | org_id | FOR NO KEY UPDATE on matching organization | None; lock held to transaction end |
| list_user_organizations | user_id | Join membership, derive effective role, order role/name/ID | org_id/org_name/position rows |
| find_organization | Normalized org_name | Exact unique name lookup | org_id/org_name or None |
| list_all_organizations | None | Read organizations ordered by name | ID/name rows |
| list_user_led_organizations | user_id | Read led IDs ordered by org_id | ID rows |
| insert_organization | org_name, leader_id, register_ts | Defer organizations_leader_membership for this transaction; insert organization and leader's Executive membership | New org_id |
| update_organization_leader | org_id, leader_id | Replace leader ID | Affected count |
| delete_organization | org_id | Delete organization and cascading owned rows | Affected count |

insert_organization already creates the initial belongs row; its handler must not insert that membership again. Constraint deferral is local to the transaction, not a global schema change. The database requires leader membership; application code maintains its Executive position.

### core/utils/db/members.py

| Function | Inputs after connection | Database work | Output |
| --- | --- | --- | --- |
| list_organization_members | org_id, user_ids=None | Join identity/effective position; None selects roster, [] nobody; omit absent members; sort role/name/ID | Person rows plus position |
| insert_member | org_id, user_id | Insert Member ON CONFLICT DO NOTHING | Affected count |
| update_member_role | org_id, user_id, position | Replace stored Member/Executive | Affected count |
| delete_member | org_id, user_id | Delete membership | Affected count |

### core/utils/db/tasks.py

| Function | Inputs after connection | Database work | Output |
| --- | --- | --- | --- |
| load_organization_tasks | org_id, meeting_id=None, assignee_id=None, task_visibility=None | Select latest snapshot then optional historical meeting link, current assignment and visibility filters; order task_id | Preview rows with assignee IDs |
| load_task_row | task_id | Read stable identity and org_id | Row or None |
| load_task_detail | task_id | Join stable task with latest complete snapshot | Snapshot including org_id or None |
| load_task_history | task_id | Read all snapshots descending; left join source meeting title/visibility | History rows |
| count_task_history | task_id | Count snapshots | Integer |
| load_meeting_related_tasks | meeting_id | Group historical links; join latest snapshot; compare earliest task snapshot with earliest snapshot linked to this meeting; expand current assignees in SQL | Current meeting task previews plus visibility and created_by_meeting |
| insert_task | org_id, by_meeting, source_id, snapshot | Insert stable task; await initial meeting/manual snapshot according to by_meeting | New task_id |
| insert_manual_snapshot | task_id, editor, snapshot | Insert seven mutable fields with editor and null meeting_id | New task_history_id |
| insert_meeting_snapshot | task_id, meeting_id, snapshot | Insert seven mutable fields with meeting source and null editor | New task_history_id |
| delete_task | task_id | Delete stable task and cascading history | Affected count |

For insert_task, source_id means meeting_id when by_meeting is true, otherwise actor user_id. Both inserts share the caller's transaction. Snapshot insertions still receive task_id explicitly; cleanup returns plain snapshots already containing task_id, and callers extract that value. Task-specific history/count/detail SQL does not need an org_id parameter after the access helper checks ownership. The optional meeting_id filter remains used by visibility preview/application; load_meeting_related_tasks is used for meeting detail and its counts.

### core/utils/db/meetings.py

| Function | Inputs after connection | Database work | Output |
| --- | --- | --- | --- |
| load_organization_meetings | org_id | Display projection, effective time, nested registrant; order time/ID descending | Display rows |
| load_meeting_detail | meeting_id | Same display fields with stored org_id, by one ID | Row or None |
| load_meeting_row | meeting_id | SELECT stored meeting row | Row or None |
| set_meeting_visibility | meeting_id, meeting_visibility | Replace visibility | Affected count |
| delete_meeting | meeting_id | Delete meeting only; historical sources survive | Affected count |
| insert_zoom_meeting | org_id, user_id, title, meeting_visibility, zoom_number, occurrence_id, scheduled_time, join_url | Insert pending registration | New meeting_id |
| associate_zoom_meeting_session | org_id, meeting_id, uuid, start_time | Reject UUID already used by another meeting in this org; otherwise set UUID/actual_time/transcript pending | None for duplicate, otherwise affected count |
| set_zoom_transcript_status | meeting_id, status | Update transcript_status for exactly one ID with equality | Affected count |
| set_meeting_summary_status | meeting_id, status | Update summary_status for exactly one ID | Affected count |

The transcript status helper takes one integer, not an array. Both ready and error paths use the same contract. Meeting list/detail SQL does not return raw UUID, scheduled_time, actual_time, or meeting_registered_time; internal code uses load_meeting_row when those are needed.

### core/utils/db/users.py

| Function | Inputs after connection | Database work | Output |
| --- | --- | --- | --- |
| insert_user | Normalized names, password_hash, sign_up_ts | Insert ON CONFLICT (user_name) DO NOTHING | New user_id or None |
| load_user_password | Normalized user_name | Read user_id/password_hash | Internal row or None |
| check_user | user_id | Read existence | Boolean |
| load_users | user_ids | Distinct requested IDs left-joined to users, with missing names null; person ordering | Person rows |
| delete_user | user_id | Delete account and cascading session/messages/credentials/memberships | Affected count |

## Information helper catalog

These functions receive a caller-owned connection where listed. They perform policy/preparation without SQL text, connection acquisition, commit, or persistence of task snapshots. Removed require_task/require_meeting wrappers are replaced by the access helpers below.

### core/utils/information/members.py

| Function | Input | Modify/work | Output |
| --- | --- | --- | --- |
| load_organization_member_roles | connection, org_id, user_ids | Call list_organization_members; project effective positions | user_id → position string; absent IDs omitted |
| require_member_roles | connection, org_id, user_ids, required_roles | Keep strictest threshold per repeated ID; load roles once; compare IntEnum levels | user_id → (Role or None, valid bool) |
| validate_member | connection, org_id, user_id, detail='Requested item is unavailable.' | Require current membership | Role or 422 with supplied detail |
| validate_executive | connection, org_id, user_id | Require Executive/Leader | Role or 422 |
| validate_leader | connection, org_id, user_id | Require Leader | Role or 422 |
| can_view | Role or None, visibility | Test membership and minimum level | Boolean |
| remove_membership | connection, org_id, member_user_id | Prepare all assignment removals; call delete_member | Plain complete snapshots containing task_id |

Single-user checks use validate_member/executive/leader. Separate actor/target calls are accepted; do not add a batching wrapper solely to save one lookup. A repeated ID in require_member_roles must meet the strictest requested threshold.

### core/utils/information/tasks.py

| Function | Input | Modify/work | Output |
| --- | --- | --- | --- |
| validate_read_task | connection, user_id, task_id | Load latest detail; derive org_id; check current membership/visibility | (snapshot, Role) or generic unavailable 422 |
| validate_change_task | connection, user_id, org_id, task_id | Lock supplied org; load raw task; reject missing/mismatched ownership; validate Executive; load latest detail | Authorized snapshot or 422 |
| validate_task_fields | args | Validate creation IDs/types/defaults, trim nonblank task_name, parse exact nullable date | org_id, task_name, task_visibility, overview, due_date, to_dos, assignee_ids |
| validate_assignees | connection, org_id, assignee_ids, task_visibility | Deduplicate in submitted order; require Member or Executive threshold through require_member_roles | Eligible ID list; first missing/ineligible ID gives 422 |
| visibility_effects | connection, org_id, current_assignee_ids, current_visibility, intended_visibility | Reject unchanged 409; on restriction find current Member assignees; reopening removes nobody | Sorted removed IDs |
| change_task_field | Authorized snapshot, fixed field, validated value | Reject unchanged 409; replace field in memory; no lookup | Modified snapshot |
| remove_user_assignments | connection, org_id, member_user_id, visibility | Find current assigned previews; load full details and check org; remove user in memory; executives limits cleanup to restricted tasks | Plain complete snapshots containing task_id |

Cleanup functions do not reauthorize each task as a new user action: their handler has already authorized and locked the organization. They never return task_id/snapshot wrapper pairs.

### core/utils/information/meetings.py

| Function | Input | Modify/work | Output |
| --- | --- | --- | --- |
| validate_read_meeting | connection, user_id, meeting_id | Load display detail; derive org; check membership/visibility | (meeting, Role) or generic unavailable 422 |
| validate_change_meeting | connection, user_id, org_id, meeting_id | Lock supplied org; load raw row; match ownership; validate Executive | Authorized raw meeting or 422 |
| check_summary_people_format | people | Check list entries have exactly Person keys, integer ID, nullable string names | Boolean |
| load_meeting_summary | meeting_id | Read core-relative configured SUMMARY_DIRECTORY file in a thread; validate each field separately | Four summary fields; unavailable/malformed fields null |
| validate_summary_submission | Model result dictionary | Validate task schema/date/IDs; deduplicate assignees; create native dates and incomplete state | Result with prepared tasks, or ValueError |
| prepare_summary_result | Validated submission, current roster, visibility | Reject IDs outside roster; add visibility; skip restricted tasks with Member assignees; fill stored Person names | (applicable tasks, final four-field summary) |

Summary reading preserves valid siblings when another field is invalid. not_applied must have exactly task_name, overview, to_dos, due_date, assignees; malformed entries invalidate that collection. No diagnostic-task queries or name refresh occurs for stored summary people.

## Handler catalog

All functions below accept Request. Their input column lists args, not top-level user_id or Bearer header. Every read/create/mutation follows the common authentication rule above. Full output fields and ordering are specified in information_description.md.

### Organizations and members

| Function / POST route | Input | Action | Output |
| --- | --- | --- | --- |
| handle_read_organization /organizations/read | org_id | validate_member; get organization name and ordered roster | 200 org_name, people_count, people |
| handle_list_organizations /organizations/list | No required fields | List actor's memberships with effective roles | 200 organizations |
| handle_search_organizations /organizations/search | query string | Trim/lowercase; exact match or all organizations fallback | 200 found, organizations |
| handle_register_organization /organizations/register | Nonblank org_name | Normalize; insert_organization creates organization and Executive leader membership together | 201 org_id, org_name; duplicate name 409 |
| handle_delete_organization /organizations/delete | org_id | Lock; validate_leader; delete with owned-row cascades | Empty 204 |
| handle_add_member /organizations/add-member | org_id | Lock; require organization exists; insert actor as Member without overwriting conflict | Empty 204; duplicate 409 |
| handle_preview_member_role /organizations/member-role-preview | org_id, member_user_id, position Member/Executive | validate_leader and target member; forbid self; reject unchanged; list restricted assignments on demotion | 200 removed_assignment |
| handle_change_member_role /organizations/member-role | Same as preview | Lock and validate; on demotion append snapshots removing restricted assignments, then change role | Empty 204 |
| handle_transfer_leadership /organizations/transfer-leadership | org_id, new_leader_user_id | Lock; require actor Leader and target member; promote target if necessary; replace leader; self transfer 409 | Empty 204 |
| handle_remove_member /organizations/remove-member | org_id, member_user_id | Reject self 422; lock; validate Executive actor; reject Leader or undemoted Executive target; remove membership/assignments and save snapshots | Empty 204 |
| handle_leave_organization /organizations/leave | org_id | Lock; validate membership; Leader must transfer first; remove actor membership/assignments and save snapshots | Empty 204 |

Demotion removes only restricted assignments; removal/departure removes both visibility groups, including completed tasks. Promotion/reopening visibility restores no assignments. The former Leader remains Executive after transfer. All membership and cleanup changes are atomic.

### Tasks

| Function / POST route | Input | Action | Output |
| --- | --- | --- | --- |
| handle_list_tasks /tasks/list | org_id, scope all/mine | validate_member; pass task_visibility='all' for Member or None for Executive/Leader; optional caller assignment filter; expand people; group/sort | 200 completed_tasks, incompleted_tasks |
| handle_create_task /tasks/create | org_id, task_name; optional visibility/overview/date/to_dos/assignee_ids | Validate defaults; lock; validate_executive; validate assignees; insert_task(connection, org_id, False, user_id, snapshot) | 201 task_id |
| handle_read_task /tasks/read | task_id | validate_read_task; expand assignees and count history | 200 task detail |
| handle_read_task_history /tasks/history | task_id | validate_read_task; read descending history, batch people, project visible source metadata | 200 task_id, task_name, history |
| handle_change_task_overview /tasks/overview | org_id, task_id, overview string | validate_change_task; change_task_field; insert_manual_snapshot | Empty 204 |
| handle_change_task_to_dos /tasks/to-dos | org_id, task_id, string-array to_dos | Same path, replacing full ordered list | Empty 204 |
| handle_change_task_due_date /tasks/due-date | org_id, task_id, required exact date/null | Same path, replacing/clearing date | Empty 204 |
| handle_change_task_status /tasks/status | org_id, task_id, incomplete/complete | Same path, completing or reopening | Empty 204 |
| handle_change_task_visibility /tasks/visibility | org_id, task_id, all/executives | validate_change_task; visibility_effects; save one snapshot with visibility and removals | Empty 204 |
| handle_change_task_assignees /tasks/assignees | org_id, task_id, add/remove ID arrays | Validate/deduplicate; reject overlap/empty; validate_change_task; reject existing additions/missing removals; validate new assignees; save one snapshot | Empty 204 |
| handle_delete_task /tasks/delete | org_id, task_id | validate_change_task; delete stable task and history | Empty 204 |

Creation defaults: task_visibility all, overview empty string, due_date null, to_dos [], assignee_ids []; initial status always incomplete. Incomplete tasks sort due date ascending, completed tasks descending; null dates last, then task_id ascending. Sorting remains in the handler. Identical field/visibility changes and assignment conflicts return 409 without new snapshots.

### Meetings and account deletion

| Function / POST route | Input | Action | Output |
| --- | --- | --- | --- |
| handle_list_meetings /meetings/list | org_id | validate_member; load display rows; filter current meeting visibility | 200 meetings |
| handle_read_meeting /meetings/read | meeting_id | validate_read_meeting; load_meeting_related_tasks; filter current task visibility and classify counts; merge optional stored summary | 200 meeting detail |
| handle_preview_meeting_visibility /meetings/visibility-preview | meeting_id, meeting_visibility | validate_read_meeting; require Executive role; derive org; query linked current previews and compute differing task/removal effects | 200 modified_tasks |
| handle_change_meeting_visibility /meetings/visibility | org_id, meeting_id, meeting_visibility, apply_to_linked_tasks=false | validate_change_meeting; optionally prepare differing linked full snapshots; change meeting if needed; reject if no effect anywhere | Empty 204 |
| handle_delete_meeting /meetings/delete | org_id, meeting_id | validate_change_meeting; delete meeting only | Empty 204 |
| handle_generate_meeting_summary /meetings/summary | meeting_id, required IANA timezone | Derive org, check Executive/status/source; shared meeting guard; model call outside connection; lock org and save prepared new tasks, artifact, ready status | Empty 204; complete sequence in zoom.md |
| handle_delete_user /users/delete | No required fields | Reject existing leadership; discover memberships and lock orgs by ID; recheck leadership; remove memberships/assignments with actor-authored snapshots; delete user | Empty 204 |

An unchanged meeting visibility can succeed when linked tasks change. Preview does not reserve effects. Tasks already matching the intended visibility do not need full-detail fetches or new snapshots. Account deletion does not acquire chat_guards or reject active chat; a concurrent chat can fail persistence after account deletion. Foreign keys prevent orphan messages.

Summary generation and Zoom source retrieval share meeting_guards by meeting_id. Neither uses chat_guards. Generation checks authority before the model call; its final transaction locks the organization but deliberately does not recheck actor authority. It uses current roster with the admitted meeting visibility. This accepted concurrency limit is documented in zoom_description.md.

## DO NOT

- DO NOT add APIs, dependencies, role types, response fields, or storage beyond these contracts.
- DO NOT restore require_task/require_meeting, duplicate actor checks in each field handler, or put HTTP policy in SQL helpers.
- DO NOT require frontend org_id for item reads or visibility preview; ordinary mutations still match their supplied org_id to the locked item.
- DO NOT insert a second initial snapshot after insert_task or a second leader membership after insert_organization.
- DO NOT pass a list to set_zoom_transcript_status; it updates one meeting.
- DO NOT use snapshotless task records as readable tasks, select current state by timestamp, or expose older visibility as an access fallback.
- DO NOT restore removed assignments on promotion or broader visibility, overwrite historical snapshots, or split visibility and assignment effects into separate snapshots.
- DO NOT return modified records from mutations, add success/error wrappers, or expose restricted/deleted source metadata.
- DO NOT require a chat guard for account deletion or add cross-worker guards, background retries, preview reservations, or read-consistency infrastructure.
- DO NOT restore Requests, log argument bodies/credentials, or repeat primary error logging in handlers.
- DO NOT add task matching, evidence, embeddings, source-reading APIs, automatic processing, or artifact deletion/retention rules.
