# Information API design decisions

> Use the [custom-role API contracts](custom_roles.md#route-audit-and-target-contracts) for the planned organization roles, visibility, and two-step task application changes. This document records the existing API behavior.


## API overview

This document records the agreed organization, meeting, task, history, and account-management API design. It describes behavior and returned information, not implementation code. The decisions come from the API review following docs/EGMUIUX.md and the database descriptions. Explicit decisions made during that review replace conflicting frontend-document assumptions for this MVP.

There are 29 implemented Information APIs, including manual summary extraction. Account creation, login, and logout are implemented separately under session.md. The 29 Information APIs use POST and accept the acting user's integer user_id plus an args object and bearer ticket. The fields listed under each API are the contents of args. List/create and ordinary item mutations use frontend org_id. /tasks/read, /tasks/history, /meetings/read, /meetings/visibility-preview, and /meetings/summary derive it from the stored item. Reads ignore an extra frontend org_id; mutations lock the supplied organization and reject mismatched stored ownership.

| API | Purpose | Successful HTTP status |
| --- | --- | --- |
| /organizations/read | Read organization details and its people | 200 |
| /organizations/list | List organizations the caller belongs to | 200 |
| /organizations/search | Find an exact organization name, or list all organizations | 200 |
| /organizations/register | Create an organization with the caller as Leader | 201 |
| /organizations/add-member | Join an organization as a Member | 204 |
| /organizations/member-role-preview | Preview assignments removed by a role change | 200 |
| /organizations/member-role | Change another member's role | 204 |
| /organizations/transfer-leadership | Transfer leadership to another member | 204 |
| /organizations/remove-member | Remove an ordinary Member | 204 |
| /organizations/leave | Leave the caller's organization membership | 204 |
| /organizations/delete | Permanently delete an organization | 204 |
| /meetings/list | List accessible meeting occurrences | 200 |
| /meetings/read | Read meeting information, current linked tasks, and stored summary fields | 200 |
| /meetings/summary | Manual extraction of topics, decisions, people, and new tasks | 204 |
| /meetings/visibility-preview | Preview the effect of applying meeting visibility to linked tasks | 200 |
| /meetings/visibility | Change meeting visibility and optionally linked task visibility | 204 |
| /meetings/delete | Permanently delete a meeting record | 204 |
| /tasks/list | List current accessible tasks in incomplete and complete groups | 200 |
| /tasks/create | Create an incomplete task manually | 201 |
| /tasks/read | Read a task's current information | 200 |
| /tasks/history | Read complete task snapshots and their sources or editors | 200 |
| /tasks/overview | Replace a task's overview | 204 |
| /tasks/to-dos | Replace a task's to-do list | 204 |
| /tasks/due-date | Set or clear a task's due date | 204 |
| /tasks/status | Complete or reopen a task | 204 |
| /tasks/visibility | Change task visibility and record resulting assignment changes | 204 |
| /tasks/assignees | Add and remove assignees | 204 |
| /tasks/delete | Permanently delete a task and its history | 204 |
| /users/delete | Delete the caller's account after leaving every organization | 204 |

Zoom meeting registration is implemented separately under zoom.md. Manual transcript retrieval and POST /meetings/summary provide the agreed retry paths; cited-source reads and automatic processing remain excluded. The existing /chat API retains controlled HTTP/SSE responses. Shared parsing returns 400 for malformed JSON or non-object bodies, 422 for invalid envelope fields, and 401 for rejected sessions. It stores no Requests. Unexpected HTTP failures retain the approved single exception/traceback log while frontend 500 responses remain generic. Account deletion does not acquire a chat guard; an active chat may fail after account deletion. Earlier suggestions to separately change chat malformed-JSON handling were withdrawn; reuse the current shared verifier.

## Shared request, access, and response choices

The top-level user_id identifies the acting user. It is not a person being edited or assigned. Other user IDs have explicit argument names. The caller supplies an Authorization Bearer ticket belonging to that user_id. The shared parser authenticates the session; current membership, role, and visibility still determine domain access.

For organization-owned data, check the caller's current database membership, role, and leadership on every operation. Do not trust a role supplied by the frontend or a cached role. For ordinary mutations, the stored item must match the supplied, locked org_id. Read helpers derive org_id from the item before checking current membership and visibility. The frontend chooses which controls to show; backend operations still enforce authority.

Leader is an API display role. The database continues to store only Member or Executive in belongs.position, and organizations.leader_id identifies the Leader. Return Leader when that ID matches the person; their stored membership remains Executive. Enforce this Executive position in API code rather than database triggers: organization creation assigns Executive, role changes cannot target the current Leader, and leadership transfer promotes the recipient before changing the leader. Removal, leaving, and account deletion reject a current Leader. Keep the database foreign key requiring the leader to belong to the organization. All organization-owned mutations lock that organization row before validating current state and hold the lock until the transaction ends. This coordinates participating writers within one organization; ordinary reads and previews do not lock it. Direct SQL and future writers must follow the same leadership rules; the database does not independently enforce the Executive position.

Protected calls other than logout use core/utils/common/credential.py validate_api_request: parse JSON and the user_id/args envelope, validate the bearer session, and commit its sliding one-hour refresh before handler-specific argument checks or action transactions. An expired matching session is deleted and committed before 401. Later argument, permission, or action errors cannot undo the authentication commit. Request metadata is logged without args, passwords, tickets, or a Requests row. Creation/login use parse_account_args without authentication. Logout uses parse_request_envelope, then checks and deletes the ticket in its handler without refreshing it. Account deletion cascades the session, Messages, and Credentials. Authentication is checked once; admitted operations may finish after logout or replacement login.

Database functions take a connection opened by their caller and perform database operations only. They return rows, IDs, counts, or existence results and do not decide permissions, validate proposed changes, assemble complete API responses, or raise business HTTP errors. SQL may derive Leader from membership plus leader_id, return ordered person rows with missing-user names set to null, and group meeting registered_by fields. These data projections do not perform permission checks. Reusable reasoning belongs in core/utils/information. Reusable validate_member, validate_executive, validate_leader, and task/meeting read/change helpers own shared actor checks. Handlers call these helpers and keep endpoint-specific rules inline. Role is an IntEnum with Member=1, Executive=2, Leader=3; require_member_roles returns each actual Role and whether it meets the requested minimum. Duplicate user IDs retain their strictest requirement. Handlers own manual history insertion and supply the actor ID as editor; cleanup and field-change helpers return prepared task changes without editor arguments. The handler owns the action transaction and passes the same connection to every database call and asynchronous reasoning helper. This replaces the earlier database-operation functions that also performed access checks and assignment decisions.

Successful reads and previews return their agreed data with HTTP 200. Organization and task creation return their agreed identifying data with HTTP 201. Operations modifying existing records, including membership changes and deletions, return HTTP 204 with no body.

No new API returns success, err_msg, or an empty error-message field. Error responses contain only a string field named detail, alongside the appropriate HTTP status. FastAPI's standard HTTP error explanation is used rather than a separate application error code or custom err_msg wrapper. Framework and unexpected error paths must also respect this controlled-message contract for these APIs.

Names user_name, first_name, last_name, and org_name are normalized to lowercase for storage and comparison. user_name and org_name are unique. Organization creation and search additionally strip leading and trailing whitespace. Task and meeting titles are not subject to the lowercase-name decision. Task names have surrounding whitespace removed and must remain nonblank. Meeting titles use text rather than the rejected 30-character limit.

Local IDs are integers. The Zoom number is stored as bigint but frontend input must be a positive integer below 10**11, allowing up to 11 digits and excluding Boolean values. The acting user_id and endpoint IDs must fit PostgreSQL integer bounds, excluding Boolean values. Recorded instants are timestamps including a timezone; due dates contain a date only. Null means unavailable or absent where explicitly permitted. An empty array means a collection is available but contains no entries. Successful read responses keep their documented empty collections.

### Shared person information and ordering

An assignee or editor person contains user_id, user_name, first_name, and last_name. Historical IDs survive account deletion, so those names can be null when the user row no longer exists. An editor is returned as a person object, although the stored editor column is an integer ID.

Unless an API specifies another order, assignees and removed assignees are sorted by first_name ascending, last_name ascending, and user_name ascending. Unresolved or deleted users come last, ordered by user_id. To-do lists retain their stored or submitted order. APIs returning no collections have no return-order requirement.

### Shared task snapshot choices

Tasks hold stable identity and organization ownership. Every history row holds a complete task snapshot, including its visibility, name, state, overview, due date, to-dos, and full assignee set.

The highest task_history_id determines the current snapshot. Do not choose current state by timestamp, meeting date, or request order. Select that snapshot before testing current assignments, filtering My tasks, or enforcing task visibility.

The latest snapshot's visibility governs the entire task and all its history. Earlier visibility values are historical information, not separate access rules for individual snapshots. Task visibility remains independent of meeting visibility. A meeting update preserves an existing task's current visibility; a new task produced from a meeting inherits that meeting's visibility.

Snapshot insertion time comes from clock_timestamp(), not transaction start, while highest task_history_id still determines current state. Every snapshot identifies exactly one source: either a historical meeting_id or an editor. Manual creation, edits, and automatic assignment cleanup caused by a user's action use that acting user's editor ID and no meeting_id. Meeting-generated snapshots use meeting_id and no editor. Both historical IDs survive deletion of their source record.

Task changes append snapshots rather than overwrite previous snapshots. A single action's visibility and resulting assignment changes belong in one new history row per affected task. Do not write one row for visibility and another for its assignment cleanup. A visibility-only change also creates a snapshot.

Check and save changes to the same task as one indivisible operation so simultaneous identical edits cannot both create the same change. A submitted value that already matches the latest value is a conflict, not success, and creates no snapshot. Different edits may be accepted sequentially; the last accepted edit to a field becomes current. No client revision or stale-edit rejection scheme was added.

Ordinary reads and previews keep the original Read Committed behavior without organization locks; concurrent-read consistency enhancements are excluded for this MVP. Every multi-record mutation is one transaction: either all its changes are saved or none are. Normal membership and eligibility checks still happen when applying a change. Previews do not reserve data, and the apply call does not compare its effects with an earlier preview.

Reserved for future matching/update work, not executed by the current new-task-only summary writer: compare the meeting's actual_time with the current snapshot's creation timestamp, skip an older incoming update, and allow at most one snapshot per task and meeting. The accepted delayed-processing limitation remains; this API design adds no evidence-time ordering system.

### Shared task detail response

/tasks/read returns the following fields. Earlier proposals also returned them after edits, but that edit-response behavior was later removed.

| Field | Returned information |
| --- | --- |
| task_id | Integer task identity |
| task_name | Current task name |
| task_visibility | all or executives from the latest snapshot |
| status | incomplete or complete |
| overview | Current overview text |
| due_date | Date, or null |
| to_dos | Ordered array of strings |
| assignees | Ordered array of assignee people |
| history_count | Number of snapshots belonging to the task |

No origins, editor, permission flags, or task_history_id are added to this detail response. Origins and editors are displayed through history instead.

## Organization APIs

### POST /organizations/read

**Input:** org_id, an integer.

**Return:** org_name, a string; people_count, an integer; and people, an array. Each person contains integer user_id, string user_name, string first_name, string last_name, and position, which is Member, Executive, or derived Leader.

Require current membership. Return the complete current roster so Organization, People, and assignment selection can share this read. The frontend can search the loaded roster and derive which management controls to display.

**Order:** Leader first, then Executive, then Member. Within each group, first_name ascending, last_name ascending, then user_name ascending. The final tie-breaker is username, not user ID.

**Choices removed:** no viewer object; no returned org_id or leader_id; no is_leader, permission flags, blocking-reason fields, meeting-problem count, deletion flag, or Leave flag. The roster is not split into a separate People API.

### POST /organizations/list

**Input:** no fields in args.

**Return:** organizations, an array. Each entry contains integer org_id, string org_name, and the caller's position in that organization: Member, Executive, or derived Leader.

Return only organizations with a current membership for the caller. No memberships is a successful empty array. The frontend is assumed to know the selected org_id when calling other APIs; it may obtain IDs through this list or organization search.

**Order:** organizations where the caller is Leader first, then Executive, then Member. Within each group, org_name ascending. Unique organization names resolve name ties.

### POST /organizations/search

**Input:** query, a string.

**Return:** found, a boolean, and organizations, an array of integer org_id and string org_name.

Normalize the query by stripping surrounding whitespace and converting it to lowercase. Search all existing organizations, not only the caller's memberships. An exact match returns found true and exactly one organization. No exact match returns found false and every existing organization, ordered as below. If none exist, that array is empty. No match is a successful read, not an error. An empty normalized query follows the same exact-match rule and otherwise returns all organizations.

**Order:** org_name ascending.

**Choices removed:** substring searching, case-sensitive matching, duplicate organization names, and returning an empty result merely because no exact match exists.

### POST /organizations/register

**Input:** org_name, a string.

**Return with HTTP 201:** integer org_id and normalized string org_name. Do not return position.

Any existing caller may create an organization. Strip surrounding whitespace, lowercase the name, reject a blank name, and enforce uniqueness. Create the organization with the caller as its required Leader and create that caller's Executive membership in the same transaction. Do not use a placeholder or absent Leader.

**Order:** no collection.

**Choices removed:** returning Leader in the creation response, organization-name duplicates, and treating organization creation as excluded merely because the original frontend document omitted it.

### POST /organizations/add-member

**Input:** org_id, an integer.

**Return:** HTTP 204 with no body.

For this MVP, any existing caller may join any existing organization as a Member. The caller can add only themselves; there is no member_user_id argument, invitation, approval, or executive-authority requirement. Never overwrite an existing membership or change its position.

An existing membership is HTTP 409 with detail reading “Already a member of this organization”. A missing organization is HTTP 422 with detail reading “Organization does not exist”.

**Order:** no collection.

### POST /organizations/member-role-preview

**Input:** integer org_id, integer member_user_id, and position, either Member or Executive.

**Return:** removed_assignment, an array. Each entry contains integer task_id, string task_name, task_status as incomplete or complete, and task_visibility as all or executives. Keep the agreed singular field name removed_assignment.

Only the current Leader may preview another member's role change. Apply the same target and role rules as the modifying API. Demotion lists current executives-only task assignments that would be removed, including completed tasks. Use each task's latest snapshot. Promotion or a change with no assignment removals returns an empty array. No memberships or snapshots are changed.

**Order:** task_id ascending.

### POST /organizations/member-role

**Input:** integer org_id, integer member_user_id, and position, either Member or Executive.

**Return:** HTTP 204 with no body.

Only the current Leader may change another current member's role. This API cannot assign the derived Leader role or demote the current Leader. An unchanged role is a conflict, with an explanation that the member already has the submitted role.

On demotion, remove that person from current executives-only task assignments, including completed tasks. Append one complete snapshot for each affected task, with the caller as editor. Preserve Everyone-visible assignments. Promotion restores no previously removed assignments. Save the membership change and all task changes together.

**Order:** no collection.

**Choice removed:** returning a refreshed organization or roster after modification. The frontend may read it again.

### POST /organizations/transfer-leadership

**Input:** integer org_id and integer new_leader_user_id.

**Return:** HTTP 204 with no body.

Only the current Leader may transfer leadership. The recipient must be another current member. Promote a Member recipient to Executive when necessary, change the organization's leader, and retain the former Leader as an Executive. Save these changes together. Task assignments are preserved. Transferring leadership to oneself is a conflict.

**Order:** no collection.

### POST /organizations/remove-member

**Input:** integer org_id and integer member_user_id.

**Return:** HTTP 204 with no body.

The current Leader or Executives may remove another ordinary Member. Self-removal returns 422 and directs the caller to /organizations/leave. An Executive must first be demoted; the Leader cannot be removed. A nonexistent membership is an error, not successful removal.

Remove the target from all current task assignments in this organization, including completed tasks and both visibility levels. Append one complete snapshot per affected task, with the caller as editor, preserving visibility and other task fields. Remove the membership in the same transaction.

Preserve the user account, chat history, old snapshots, registered meetings, and memberships in other organizations.

**Order:** no collection.

### POST /organizations/leave

**Input:** org_id, an integer.

**Return:** HTTP 204 with no body.

The caller leaves their own membership; no target user ID is accepted. Members and Executives may leave. A Leader must first transfer leadership. A caller who is not a member receives an error.

Remove the caller from all current task assignments in this organization, including completed tasks. Append one complete snapshot per affected task, with the caller as editor. Preserve visibility and other task fields. Remove the membership in that same transaction.

Preserve the account, chat history, historical snapshots, registered meetings, and memberships elsewhere. This defines backend departure behavior beyond the frontend document's previously unspecified completion flow.

**Order:** no collection.

### POST /organizations/delete

**Input:** org_id, an integer.

**Return:** HTTP 204 with no body.

Only the current Leader may permanently delete the organization. Delete its memberships, meetings, tasks, and task histories together. Preserve user accounts, their user-owned Messages, Sessions, and Credentials, other organization memberships, and other organizations' data. A missing organization is an error. There is no soft deletion or restoration API.

**Order:** no collection.

## Meeting APIs

### POST /meetings/list

**Input:** org_id, an integer.

**Return:** meetings, an array. Each entry contains integer meeting_id, string meeting_title, timestamp meeting_time, meeting_visibility as all or executives, boolean has_happened, transcript_status as pending, ready, or error, summary_status as pending, ready, or error, and registered_by.

registered_by contains integer user_id and nullable strings user_name, first_name, and last_name, matching /meetings/read. Preserve the registrant ID after account deletion and return null for unavailable names. The frontend can calculate its registrant-specific meeting badge from these fields without a backend count.

Return only meetings the caller can currently access. Leaders and Executives see all organization meetings; Members see only all-visible meetings. Each recurring occurrence is a separate row even if titles and Zoom numbers match. An empty accessible list is a successful empty array.

meeting_time uses actual_time when present and otherwise scheduled_time. has_happened is true exactly when actual_time exists; do not infer it from the clock or the scheduled date.

Return the stored transcript and summary statuses directly, just as /meetings/read does. The frontend determines display states from those fields and has_happened. A ready summary_status means both summary and task processing are complete. The implemented summary handler sets summary_status ready only after the final file and all applicable task histories are saved.

**Order:** meeting_time descending, then meeting_id descending.

**Choices removed:** no problem_meeting_count or backend Problem badge count; no derived processing_status, including the previously proposed five-value status and its backend precedence rules; no old waiting/processing/ready/problem response vocabulary; no 30-character title limit.

### POST /meetings/read

**Input:** integer meeting_id; no org_id is required.

**Return:** the following fields directly, without summary or processing_report wrappers.

| Field | Returned information |
| --- | --- |
| meeting_id | Integer identity |
| meeting_title | Full title string |
| meeting_time | Actual time, falling back to scheduled time |
| meeting_zoom_number | 64-bit integer Zoom meeting number |
| meeting_zoom_link | Zoom link string |
| meeting_visibility | all or executives |
| has_happened | Whether actual_time exists |
| registered_by | Person object with integer user_id and nullable user_name, first_name, and last_name |
| topics | Array of strings, or null when unavailable |
| decisions | Array of strings, or null when unavailable |
| people_mentioned | Stored person objects, or null when unavailable |
| tasks | Array of currently accessible linked task entries, described below |
| transcript_status | pending, ready, or error |
| summary_status | pending, ready, or error |
| tasks_created_count | Integer count of accessible task creations from this meeting |
| tasks_updated_count | Integer count of accessible task updates from this meeting |
| not_applied | Visibility-skipped entries containing task_name, overview, to_dos, due_date, and assignees, or null when unavailable |

Each tasks entry contains integer task_id, integer task_history_id, string task_name, status as incomplete or complete, due_date as a date or null, and an ordered assignees array of person objects. These values come from each linked task's latest snapshot, not the snapshot recorded by this meeting. task_history_id was retained in this response even though it was removed from /tasks/list and /tasks/read.

The created and updated counts describe this meeting's processing outcomes, filtered to accessible tasks. They do not claim that the displayed latest task values were all produced by this meeting. Creation/update classification remains relevant to these counts but is not returned as an outcome tag on each task.

Each not_applied entry contains exactly nonblank task_name, string overview, ordered string-array to_dos, nullable due_date, and assignees as stored person objects. It has no task ID, history ID, or status. It records only tasks skipped because an executives-only meeting has an ordinary Member assignee. Do not use it for generic errors, omitted material, or task-matching diagnostics. Remove error_reason entirely.

Store user_id, user_name, first_name, and last_name for people_mentioned and for not_applied assignees, populated from the validated roster by the backend. Return those generation-time names without additional person queries. Created tasks remain in the database, not the summary file; their latest assignments and names come from the existing task query, without a separate name query per task. Current meeting and task access rules remain in force.

The final artifact is {meeting_id}.json under environment-configured SUMMARY_DIRECTORY and contains only topics, decisions, people_mentioned, and not_applied. Resolve relative settings under core/, independent of the launch directory. TRANSCRIPT_DIRECTORY uses the same core-relative convention. Unset/empty summary configuration returns unavailable fields rather than selecting a fallback directory. The launcher supplies the environment; application code does not read .env.

Meeting reads tolerate missing/unreadable/invalid-root artifacts by returning four null summary fields, without changing stored statuses. An invalid individual field is null while valid siblings survive; malformed person or skipped-task entries invalidate their collection. Available empty lists stay empty. This reader behavior is distinct from extraction: an unavailable ready transcript marks transcript_status error, while later extraction failures attempt summary_status error.

**Order:** tasks by task_id ascending; current assignees use shared person order. Topics, decisions, and people_mentioned retain generated order. Sort not_applied by task_name ascending, retaining submission order for ties; stored assignees use shared person order.

**Choices removed:** no error_reason, diagnostic messages, old string-only people_mentioned, diagnostic-task lookups, per-task name reads in meeting detail, or stored created-task copies. No processing_status, nested summary/report, per-task outcome, items_left_out_count, permission flags, or registrant-only diagnostic rule.

### POST /meetings/summary

The API, required timezone, local-date model context, and revised grouping prompt are implemented. Execution and deployment evidence is recorded in core/test/validation.md.

**Input, revised contract:** user_id, integer args.meeting_id, and required string args.timezone with a valid IANA name such as America/Detroit. Derive the organization from the registration. Missing, blank, non-string, unknown, or invalid timezone names return controlled 422 without changing either status or starting the model. No frontend date or UTC offset replaces this named timezone.

**Return:** empty HTTP 204 after successful extraction, final-file storage, and one database commit for all applicable new tasks, source histories, and summary_status ready. The frontend then reads /meetings/read.

Only Executives and the Leader may call this API, and only with summary_status pending/error and transcript_status ready. An unavailable ready transcript changes transcript_status to error and leaves summary_status unchanged. Other input/authority/source-status precondition rejections also leave summary_status unchanged.

Before model execution, convert stored actual_time to the supplied timezone using zoneinfo.ZoneInfo and extract its calendar date. Supply the full stored Zoom summary, backend-derived local meeting_date as YYYY-MM-DD, internal meeting ID, and organization IDs/names with the fixed prompt and summary_submission tool. The model resolves relative deadlines from that supplied date without doing timezone conversion itself. Topics are broad short labels; related committed actions are grouped by broader project outcome, including across owners or action deadlines. Incidental chat is excluded. An overall group deadline is a date or null; differing action deadlines remain in to_dos text. Validate the submitted file and all referenced user IDs against the current organization roster. Invalid IDs or any model/tool/result error fail extraction; visibility-ineligible tasks alone enter not_applied while other tasks are created. The existing PostgreSQL date and text[] task columns already support due_date and to_dos.

The full prompt, task-versus-to-do boundary, helper functions, write order, rollback/status handling, temporary cleanup, and accepted concurrency limitations are specified in zoom.md and zoom_description.md. These documents approve manual extraction rather than the old excluded /meetings/reprocess proposal; no automatic worker or task matching is added.

### POST /meetings/visibility-preview

**Input:** integer meeting_id and meeting_visibility as all or executives; derive org_id from the meeting.

**Return:** modified_tasks, an array. Each entry contains integer task_id, string task_name, current task_status as incomplete or complete, resulting task_visibility as all or executives, and removed_assignees, an array of person objects.

Only the current Leader or Executives may preview the change. Consider every distinct task linked through any history row's meeting_id, not only tasks originally created by the meeting. Include completed tasks. Use current snapshots and current membership roles to calculate effects. Return only tasks that would actually change. Changing to all restores no assignments and produces empty removed_assignees arrays. No affected tasks is a successful empty modified_tasks array.

The preview changes no meeting records or task snapshots. Applying later uses current state without comparing it with this preview. The frontend does not need creation-versus-update information to use this API.

**Order:** task_id ascending; removed_assignees use the shared person order.

### POST /meetings/visibility

**Input:** integer org_id, integer meeting_id, meeting_visibility as all or executives, and boolean apply_to_linked_tasks, default false.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may apply the change. With the option off, change only the meeting. With it on, apply the requested visibility to every distinct task linked through any historical meeting association, including completed tasks and older tasks the meeting merely updated.

For each changed task, append one complete snapshot containing its new visibility and any resulting removal of ordinary-member assignees. Use the caller as editor, no meeting_id, and preserve its other current fields. Reopening visibility restores no assignments. Tasks that already match and need no change receive no snapshot. Save the meeting change and all task changes together.

An unchanged meeting visibility can still be a successful operation if linked tasks change. If neither the meeting nor selected linked tasks would change, return a conflict with a controlled explanation. No preview-versus-apply check or preview reservation is required.

**Order:** no collection.

**Choices removed:** apply_to_created_tasks and the created-only rule; returning modified task records; returning a refreshed /meetings/read response. The frontend switch should describe applying to tasks linked to this meeting.

### POST /meetings/delete

**Input:** integer org_id and integer meeting_id.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may permanently delete a meeting. Delete the meeting record and preserve its tasks and all task history. Historical meeting_id values are retained. Later history reads omit meeting identity and title once that meeting no longer exists. A missing or inaccessible meeting is an error. No deleted ID or record is returned.

**Order:** no collection.

## Task APIs

### POST /tasks/list

**Input:** integer org_id and scope, either all or mine.

**Return:** completed_tasks and incompleted_tasks, both arrays. Keep the agreed name incompleted_tasks. Each task entry contains integer task_id, string task_name, task_visibility as all or executives, status as incomplete or complete, due_date as a date or null, and an assignees array of person objects.

Use the latest snapshot before filtering. Leaders and Executives see all organization tasks; Members see only all-visible tasks. For mine, the caller must be in the latest assignee set. Both arrays are always present, including when empty. The frontend derives group counts, display labels, overdue styling, and shortened assignee names.

**Order:** incompleted_tasks by due_date ascending with null dates last, then task_id ascending. completed_tasks by due_date descending with null dates last, then task_id ascending. Assignees use the shared person order.

**Choices removed:** no task_history_id, single combined tasks array, separate returned group counts, or backend For you fields. Only incomplete and complete are returned; no backend In progress state is added.

### POST /tasks/create

**Input:** integer org_id and string task_name. Optional fields are task_visibility, default all; overview, default empty text; due_date, default null; to_dos, default an empty array of strings; and assignee_ids, default an empty array of integers.

**Return with HTTP 201:** task_id, an integer. No complete task record or task_history_id is returned.

Only the current Leader or Executives may create a task. Always create it as incomplete; status is not an input. Strip surrounding whitespace from task_name, reject blank names, and preserve its capitalization. Duplicate task names are allowed.

Deduplicate assignee IDs and require current eligible organization members. all-visible tasks allow any current member; executives-only tasks allow only Executives and the Leader. Invalid assignees reject the entire creation. Create the stable task and its first complete snapshot together, with the caller as editor and no meeting_id.

**Order:** no returned collection. Preserve submitted to-do order.

**Choices removed:** completed tasks at creation, Member task creation, and assuming tasks can only originate from meetings.

### POST /tasks/read

**Input:** integer task_id; no org_id is required.

**Return:** exactly the shared task detail response: task_id, task_name, task_visibility, status, overview, due_date, to_dos, assignees, and history_count.

Require current task access and use the highest task_history_id snapshot. Count all snapshots belonging to the task. Empty collections remain arrays. Assignee names may be null for deleted accounts.

**Order:** stored to-do order and the shared assignee order.

**Choices removed:** origins, task_history_id, returned permission flags, and a separate origin read from task detail. Sources are exposed through the history page instead.

### POST /tasks/history

**Input:** integer task_id; no org_id is required.

**Return:** integer task_id, current string task_name, and history, an array of complete snapshot entries.

| History-entry field | Returned information |
| --- | --- |
| task_history_id | Integer snapshot identity |
| task_history_ts | Full timestamp of the snapshot, taken directly from the history row |
| task_name | Name in that snapshot |
| task_visibility | all or executives in that snapshot |
| status | incomplete or complete |
| overview | Snapshot overview text |
| due_date | Snapshot due date or null |
| to_dos | Ordered array of strings |
| meeting_id | Included only when the source meeting exists and is currently accessible |
| meeting_title | Included only with an accessible source meeting |
| editor | Person object for a manual entry, or null for a meeting-generated entry |
| assignees | Ordered array of historical assignee people |

Place editor information immediately after meeting_title in the documented entry structure. Its names may be null after account deletion while its user_id remains. For an inaccessible or deleted source meeting, omit both meeting fields. Do not supply a hidden meeting title or link. Manual entries have editor information and no meeting fields.

Recheck access using the latest task visibility before returning any entries. Once permitted, return all snapshots, including those with older, different visibility values. The frontend compares adjacent complete snapshots to describe changes and expands entries without another fetch.

**Order:** task_history_id descending. The first entry is current; timestamps are not the ordering key. Preserve to-do order and use the shared assignee order.

**Choices removed:** recorded_date, deriving the history date from meeting time, a nested origin object, server-generated change descriptions, and omitting editor information. task_history_ts retains its full precision; the frontend chooses display granularity.

### POST /tasks/overview

**Input:** integer org_id, integer task_id, and string overview.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may edit, including completed tasks. Replace the complete overview. Empty text clears it. Append one complete manual snapshot preserving every other latest field, including visibility. An identical overview is HTTP 409 and adds no snapshot.

**Order:** no collection.

### POST /tasks/to-dos

**Input:** integer org_id, integer task_id, and to_dos, an array of strings.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may edit, including completed tasks. Replace the complete ordered list. An empty array clears it. Append one complete manual snapshot preserving all other current fields. An identical list, including order, is HTTP 409 and adds no snapshot.

**Order:** no returned collection; preserve submitted to-do order.

### POST /tasks/due-date

**Input:** integer org_id, integer task_id, and due_date, a date or null.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may edit, including completed tasks. Replace the due date; null clears it. Append one complete manual snapshot preserving every other current field. An unchanged date is HTTP 409 and adds no snapshot. Invalid date input is HTTP 422.

**Order:** no collection.

### POST /tasks/status

**Input:** integer org_id, integer task_id, and status, either incomplete or complete.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may change status. Both completing a task and reopening it are allowed. Append one complete manual snapshot changing only status. Preserve assignments, visibility, overview, due date, name, and to-dos. An unchanged status is HTTP 409 and adds no snapshot.

**Order:** no collection.

**Choice replaced:** completion state is no longer exclusively meeting-driven; manual completion changes are explicitly in scope.

### POST /tasks/visibility

**Input:** integer org_id, integer task_id, and task_visibility, either all or executives.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may change visibility, including on completed tasks. Restricting a task removes ordinary-member assignees. Append one complete snapshot combining visibility and assignment effects, even when visibility is the only changed field. Use the caller as editor and no meeting_id. Save the change together and preserve all other latest fields.

Reopening to all restores no assignments. Source-meeting visibility is unchanged. An identical requested visibility is HTTP 409 and adds no snapshot.

**Order:** no collection.

**Choices replaced:** visibility on the stable tasks row, visibility changes without history, and separate history rows for visibility and its assignment consequences.

### POST /tasks/assignees

**Input:** integer org_id, integer task_id, add as an array of user IDs, and remove as an array of user IDs.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may edit assignments, including on completed tasks. Deduplicate IDs within each array. Reject an ID appearing in both arrays and reject two empty arrays. Every addition must identify a current eligible member. Executives-only tasks allow only current Executives and the Leader.

Every ID in add must not already be assigned. Every ID in remove must currently be assigned. If any condition fails, reject the entire operation without partial changes. Append one complete manual snapshot containing both additions and removals, preserving latest visibility and other task fields. Compare and save against current state as one indivisible operation.

Already-assigned additions and absent-assignee removals are HTTP 409. Overlapping arrays, two empty arrays, missing memberships, and ineligible additions are HTTP 422. A nonexistent proposed user and an existing user outside the organization both produce the same missing-membership explanation, “Assignee is not a member of this organization.” No separate assignee account-existence check is performed.

**Order:** no collection returned. Input ID order does not affect assignment-set comparison.

**Choices removed:** replacing the complete assignee set with assignee_ids, silent acceptance of already-applied changes, partial updates, and returning the current task on an assignment conflict.

### POST /tasks/delete

**Input:** integer org_id and integer task_id.

**Return:** HTTP 204 with no body.

Only the current Leader or Executives may permanently delete a task. Delete its stable row and every history snapshot together. Preserve source meetings. The task disappears from accessible lists and later task/history reads fail. Missing and inaccessible tasks use the same controlled HTTP 422 response. No soft deletion, restoration, or deleted-ID response is included.

**Order:** no collection.

## Account API

### POST /users/delete

**Input:** no fields in args. The top-level user_id is the account to delete; another account cannot be named.

**Return:** HTTP 204 with no body.

Before changing anything, check whether the caller leads any organization. If so, reject with HTTP 409 and detail reading “Transfer leadership of every organization you lead before deleting your account.” Do not first leave some organizations and then discover the leadership restriction.

Account deletion does not acquire chat_guards or reject active chat. Chat rechecks caller existence after acquiring its own guard and before its initial message write; a later account deletion can make final chat persistence fail. Foreign keys prevent orphan messages. Account deletion discovers memberships, locks the organizations by ascending ID, and rechecks leadership before cleanup. Then leave every organization: remove current task assignments, including completed-task assignments; append one complete snapshot per affected task with the departing user as editor; preserve visibility and other fields; and remove memberships. Then delete the user row. Save all account-deletion effects in one transaction.

User deletion cascades their session, Messages, and Credentials. Preserve organizations, registered meetings, historical snapshots, and other users' data. Historical registrant, editor, and assignee IDs remain, with unavailable person names returned as null.

**Order:** no collection.

**Choices removed:** allowing Leaders to delete their account, deleting only the user row without current-assignment cleanup, and treating account deletion as merely leaving one organization.

## Error behavior and checks

All statuses below apply to these new APIs. /chat remains unchanged. Return the first error encountered during sequential validation; do not collect an array of errors. Use the existing shared verifier for JSON/envelope parsing, session authentication and its committed refresh first; no Request record is stored. Then validate endpoint args, check current access and authority, and validate the requested change before saving it. Errors contain only detail as a controlled explanatory string, with no success flag, error identifier, returned task, or matching record data.

| HTTP status | Agreed use |
| --- | --- |
| 400 | Malformed JSON |
| 401 | Missing, incorrect, replaced, or expired session ticket |
| 422 | Wrong or missing input, invalid dates or enum values, nonexistent database references, missing required memberships, forbidden resources, insufficient authority, ineligible assignees, overlapping add/remove arrays, or two empty assignment arrays |
| 409 | Duplicate organization names or memberships, unchanged submitted values or roles, already-assigned additions, absent-assignee removals, a Leader attempting to leave or delete their account, removing an Executive before demotion, or transferring leadership to oneself |
| 500 | Unexpected backend failure, with a fixed controlled explanation |
| 503 | Temporary database unavailability, with a fixed controlled explanation |

A missing, incorrect, replaced, or expired bearer session returns HTTP 401 in shared verification. Assignee validation still checks current organization membership only; nonexistent assignees and existing nonmembers share the same HTTP 422 explanation. Later endpoint-specific nonexistent-data checks remain 422. There is no separate missing-database-row status. Nonexistent and forbidden meetings/tasks use the same HTTP 422 status and the same detail, “Requested item is unavailable.” This preserves the frontend's requirement not to disclose whether a restricted item exists. HTTP 403 for forbidden data and HTTP 404 for missing or forbidden database records were considered and replaced. Unknown API routes are outside this database-reference convention.

Different failure conditions may have different controlled explanations, except where missing and forbidden records intentionally share one. Database errors, raw exceptions, provider responses, secrets, and file contents must not become frontend explanation text. Unexpected HTTP errors may log the original exception message and traceback once through the application logger; middleware returns the formatted 500 response before server rethrow. Expected HTTPException and SSE logs retain their controlled explanations. No request bodies, headers, or credentials are separately added to logs.

Connection failures from the device to the backend belong to the frontend. This does not remove the backend's responsibility to handle a database failure after receiving a request. Frontend retry behavior was deliberately left outside this backend contract; no automatic write retries, preview tokens, or new retry-deduplication scheme were added.

### Superseded response choices

- Replaced success true/false with HTTP status codes.
- Replaced err_msg with FastAPI's standard detail field.
- Removed null error fields from successful data responses.
- Removed returned current or modified task records from all modification responses.
- Removed current-task records from unchanged-value and assignment-conflict errors, even though they were briefly approved earlier.
- Replaced unchanged-value success, including the proposed success-only response, with an HTTP 409 conflict and no new snapshot.
- Removed refreshed meeting details and refreshed organization rosters from modification responses.
- Removed deleted record IDs from deletion responses. Creation responses still identify the new record.

## Frontend responsibilities, deferred work, and boundaries

The frontend owns display wording and time granularity. It receives only incomplete or complete task states; whether it displays those as Open, Done, or another label is its concern. No third In progress database state is added. It also derives counts from task-list groups, overdue display, person-name shortening, and management controls from the returned information. Backend permission checks remain mandatory.

Assignment badges and For you tags are frontend-owned. No backend assignment-seen table, acknowledgement API, badge count, or extra task flag is included. The frontend may keep state in memory or device-local storage. Survival across devices is not required. The discussed persistent-indicator backend table and acknowledgement endpoints were explicitly rejected.

The frontend confirms destructive actions and shows visibility or role consequences. Preview APIs report effects without saving them. There is no backend confirmation endpoint and no guarantee that a later apply operation has the same effects as its earlier preview.

The following remain outside this implementation design:

- Additional meeting-registration behavior beyond the implemented Zoom contracts; the implemented check/add and manual retrieval designs are in zoom.md.
- New connection-status or disconnect APIs beyond the implemented Zoom OAuth connection/reconnection behavior.
- The previously proposed /meetings/reprocess route and automatic processing workers; manual POST /meetings/summary is implemented separately.
- The previously proposed /sources/read API, evidence passages, embeddings, search, and grounded-answer implementation.
- Task matching, evidence processing, and generic diagnostic storage. The approved four-field summary writer and read changes are now specified; error_reason and general diagnostics are excluded.
- Cleanup or retention of future transcript, summary, evidence, and processing-work artifacts when meetings, tasks, organizations, or accounts are deleted. The deletion contracts here define database-row effects and later access, without inventing those storage relationships.
- A universal task-editing API, task-name editing, user-profile editing, organization-name editing, and other unrelated chat changes. Account creation/login/logout are implemented under session.md; the shared verifier now authenticates bearer sessions. Only the specific manually editable task fields reviewed above are included.

The original frontend exclusions of organization discovery/creation, self-joining, manual task creation, manual task edits, and completed departure were intentionally expanded. Its created-only meeting visibility option, registrant-only processing diagnostics, meeting-dated history, and omission count were also intentionally replaced. Other meeting/task ownership and current-access rules continue to apply.

The Information APIs, summary artifact reader, and manual summary/task writer described here are implemented. Frontend behavior is outside this backend document; execution evidence remains separate from the design.

## Excluded manual extraction choices

- Decided to not retain error_reason, generic not_applied diagnostics, or string-only people_mentioned.
- Decided to not store created tasks in the final summary JSON or replace latest task state with extraction-time copies.
- Decided to not refresh stored mentioned/skipped-task names on each meeting read.
- Decided to not add task matching, automatic extraction, new temporary-file/concurrency coordination, a timezone column, or per-viewer conversion of date-only deadlines. Named-timezone conversion in the extraction handler is now approved.
- Decided to not use a UTC/server/request date as the model reference, default missing/invalid timezone input, or ask the model to convert the timestamp.
- Decided to not keep exhaustive topics, separate every responsibility/deadline into its own task, or treat incidental next-step suggestions as committed project work.
- Decided to not mark summary_status error when a ready transcript file is unavailable; mark transcript_status error instead.
- Decided to not change runtime code or run tests in this documentation revision. The complete exclusions remain at the end of zoom_description.md.
