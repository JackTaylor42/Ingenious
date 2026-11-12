# API usage


POST /meetings/summary and its meeting-read baseline are implemented, including the required timezone argument, local-date model input, and broader grouped-task prompt below. The six Zoom routes remain implemented. See implementation/zoom.md for the exact extraction workflow and implementation status.

### Common request format

Send `Content-Type: application/json`. The following structures describe fields and types, not sample values. Quoted type labels stand for values of that type. `string: a | b` lists permitted string values; `T | null` allows JSON null. An array containing one type/object template describes every element and may be empty. `T[]` is shorthand for an array of `T`. Fields are required unless marked optional or conditionally present. Optional fields may be omitted; this does not make them nullable.

Every protected frontend POST endpoint uses this envelope and an `Authorization: Bearer <ticket>` header. The placeholder denotes the login ticket; never put it in the body or URL:

```json
{
  "user_id": "integer",
  "args": "object (endpoint-specific fields)"
}
```

`user_id` identifies the account owning the bearer ticket. It is separate from target member or assignee IDs inside `args`. `args` must be an object, including `{}` for APIs with no endpoint arguments. Only `/users/create` and `/users/login` use an args-only public body. The Zoom browser callback retains its query format without an application ticket.

Authentication locks the matching session before checking expiration against current UTC time. A valid protected call extends expiration to at least one hour after that check, without rotating the ticket or changing login time. The refresh commits before endpoint validation or domain work and survives a later endpoint error. An expired matching row is deleted and committed before HTTP 401. Missing, incorrect, and replaced tickets return 401 without changing another session. An admitted request, including a chat stream or summary operation, may finish after logout or replacement login.

Account, organization, meeting, and task IDs are JSON integers in the range −2147483648 through 2147483647; booleans and numeric strings are rejected. Zoom meeting numbers are returned as 64-bit integers. Dates use the exact string format `YYYY-MM-DD`. Timestamps include timezone information. An empty array means a collection is available but empty; `null` means unavailable or absent where specified.

Accepted requests log only a generated correlation ID, fixed operation name, verified user ID, and arrival timestamp. Public account requests omit verified user ID. Arguments, passwords, and tickets are never logged or stored as API request history. Only chat creates Messages, which belong directly to the user. Successful account deletion cascades that user's Messages, Credentials, and Session.

### Access, changes, and errors

Organization-owned endpoints use the caller's current database membership and role. `Member` and `Executive` are membership roles; `Leader` identifies the organization's current leader, whose stored membership is Executive. Executive authority below includes both Executives and the Leader. A task or meeting must belong to the supplied `org_id`. Visibility `all` permits organization members; `executives` permits only Executives and the Leader. Task visibility is independent of meeting visibility.

Task reads use the snapshot with the highest `task_history_id`. Its visibility controls access to the entire history, including older snapshots. Changes append complete snapshots, and manual changes identify the acting account as editor. Completed tasks remain editable. Multi-record mutations are atomic: all their domain changes commit together or none do. Previews write no domain changes and do not reserve a later outcome; application recomputes effects from current state.

Successful Information reads and previews return HTTP 200. Organization and task creation return HTTP 201. Other Information mutations return HTTP 204 with no response body. Errors return this JSON structure:

```json
{
  "detail": "string"
}
```

| Status | Meaning |
| --- | --- |
| 400 | Malformed JSON. |
| 401 | Invalid login credentials, missing/malformed bearer header, or missing/incorrect/replaced/expired session. |
| 422 | Missing or invalid inputs, unavailable resources, insufficient authority, or ineligible assignees. |
| 409 | Duplicate membership/name, unchanged value, assignment conflict, unmet leadership/demotion prerequisite, or an occupied user guard. |
| 500 | Unexpected failure; the response detail is `Internal server error.` |
| 503 | Database connection unavailability for Information endpoints; the detail is `Database is unavailable.` |

Missing and inaccessible meetings/tasks share HTTP 422 with `Requested item is unavailable.`. Invalid assignment changes such as overlapping add/remove arrays or two empty arrays also return 422. Unknown URL routes retain the framework's routing behavior. Chat's errors after streaming starts use the SSE events described below.

### Shared response objects

**Person**

```json
{
  "user_id": "integer",
  "user_name": "string | null",
  "first_name": "string | null",
  "last_name": "string | null"
}
```

Historical users retain their IDs after account deletion; unavailable names are `null`. Person arrays sort by first name, last name, then username ascending. Missing users follow existing users, sorted by ID. Organization roster entries have non-null names, add `position`, and use their endpoint's roster order.

**Visibility-skipped task**

not_applied uses the same task-entry fields as /meetings/read tasks, with task_id and task_history_id null, a nonblank task_name, status incomplete, nullable due_date, and assignees as Person objects. It means only a task skipped because of executives-only visibility, not a general error or omitted-material diagnostic. Stored person names come from the validated roster at extraction time.

Person | null and Person[] | null below refer to the shared person structure. A visibility-skipped task list may be empty or null when unavailable. No diagnostic message or error_reason is returned.

### Account APIs

#### POST /users/create

No ticket or user_id is required. Input (type labels, not sample credentials):

```json
{
  "args": {
    "user_name": "string",
    "first_name": "string",
    "last_name": "string",
    "password": "string (8–20 characters, no whitespace)"
  }
}
```

Names are stored lowercase; username length is at most 30 after lowercasing. Empty names remain permitted. Passwords retain exact case and characters and must encode as UTF-8. HTTP 201 returns `{"user_id": "integer"}`. Duplicate usernames return 409, invalid fields 422. Creation grants no session or membership; log in separately.

#### POST /users/login

No ticket or user_id is required. Input:

```json
{
  "args": {
    "user_name": "string",
    "password": "string (8–20 characters, no whitespace)"
  }
}
```

Username and password validation follows creation. Unknown username and wrong password both return 401 with `Invalid login credentials.`. HTTP 200 returns:

```json
{
  "user_id": "integer",
  "ticket": "string",
  "end_time": "string (timestamp with timezone)"
}
```

Expiration is one hour after login. Every successful login replaces only that account's previous ticket, preserving session_id. Other accounts' sessions remain valid. Use the returned ticket in the bearer header. The database stores only its SHA-256 hash; passwords use salted scrypt.

#### POST /users/logout

Requires the bearer header and `{"user_id": "integer", "args": {}}`. Nonempty args return 422 before any session change. A valid ticket is deleted and committed before empty HTTP 204. Missing or expired sessions return 401 with `User is already logged out.`; matching expired rows are deleted before that error. An incorrect or replaced ticket returns a distinct 401 and preserves the current session.

### POST /chat

**Successful status:** HTTP 200, `text/event-stream`.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "prompt": "string (nonblank)"
  }
}
```

**Output — SSE event structures**

The response is an SSE stream. This object catalogs event names and their typed `data` payloads; it is not a JSON response envelope. Ordinary text events have no explicit event name (the SSE default is `message`). `done.data` is JSON; text and error data are strings.

```json
{
  "message": {
    "data": "string (assistant text)"
  },
  "error": {
    "data": "string (controlled explanation)"
  },
  "done": {
    "data": {
      "error": "boolean"
    }
  }
}
```

`done.data.error` is false after the final response is saved, or true after a stream error. An error event is followed by a done event. Leading/trailing prompt whitespace is retained. Later calls with the same user reuse saved conversation history across organization memberships; provider/model selection comes from backend configuration.

Before streaming, malformed JSON returns 400, invalid input returns 422, session rejection returns 401, and a busy per-user guard returns 409. Prompt validation follows committed authentication and precedes guard acquisition; a rejected prompt or busy call adds no Message. Chat and account deletion share that guard. Chat rechecks account existence after admission so a request prepared before account deletion cannot start generation afterward.

### Organization APIs

#### POST /organizations/read

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer"
  }
}
```

**Output**

```json
{
  "org_name": "string",
  "people_count": "integer",
  "people": [
    {
      "user_id": "integer",
      "user_name": "string",
      "first_name": "string",
      "last_name": "string",
      "position": "string: Member | Executive | Leader"
    }
  ]
}
```

Require current membership. Return the complete current roster so Organization, People, and assignment selection can share this read. The frontend can search the loaded roster and derive which management controls to display.

**Order:** Leader first, then Executive, then Member. Within each group, first_name ascending, last_name ascending, then user_name ascending. The final tie-breaker is username, not user ID.

#### POST /organizations/list

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {}
}
```

**Output**

```json
{
  "organizations": [
    {
      "org_id": "integer",
      "org_name": "string",
      "position": "string: Member | Executive | Leader"
    }
  ]
}
```

Return only organizations with a current membership for the caller. No memberships is a successful empty array. The frontend is assumed to know the selected org_id when calling other APIs; it may obtain IDs through this list or organization search.

**Order:** organizations where the caller is Leader first, then Executive, then Member. Within each group, org_name ascending. Unique organization names resolve name ties.

#### POST /organizations/search

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "query": "string"
  }
}
```

**Output**

```json
{
  "found": "boolean",
  "organizations": [
    {
      "org_id": "integer",
      "org_name": "string"
    }
  ]
}
```

Normalize the query by stripping surrounding whitespace and converting it to lowercase. Search all existing organizations, not only the caller's memberships. An exact match returns found true and exactly one organization. No exact match returns found false and every existing organization, ordered as below. If none exist, that array is empty. No match is a successful read, not an error. An empty normalized query follows the same exact-match rule and otherwise returns all organizations.

**Order:** org_name ascending.

#### POST /organizations/register

**Successful status:** HTTP 201.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_name": "string (nonblank)"
  }
}
```

**Output**

```json
{
  "org_id": "integer",
  "org_name": "string"
}
```

Any existing caller may create an organization. Strip surrounding whitespace, lowercase the name, reject a blank name, and enforce uniqueness. Create the organization with the caller as its required Leader and create that caller's Executive membership in the same transaction. Do not use a placeholder or absent Leader.

**Order:** no collection.

#### POST /organizations/add-member

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

For this MVP, any existing caller may join any existing organization as a Member. The caller can add only themselves; there is no member_user_id argument, invitation, approval, or executive-authority requirement. Never overwrite an existing membership or change its position.

An existing membership is HTTP 409 with detail reading “Already a member of this organization”. A missing organization is HTTP 422 with detail reading “Organization does not exist”.

**Order:** no collection.

#### POST /organizations/member-role-preview

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "member_user_id": "integer",
    "position": "string: Member | Executive"
  }
}
```

**Output**

```json
{
  "removed_assignment": [
    {
      "task_id": "integer",
      "task_name": "string",
      "task_status": "string: incomplete | complete",
      "task_visibility": "string: all | executives"
    }
  ]
}
```

Only the current Leader may preview another member's role change. Apply the same target and role rules as the modifying API. Demotion lists current executives-only task assignments that would be removed, including completed tasks. Use each task's latest snapshot. Promotion or a change with no assignment removals returns an empty array. No memberships or snapshots are changed.

**Order:** task_id ascending.

#### POST /organizations/member-role

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "member_user_id": "integer",
    "position": "string: Member | Executive"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader may change another current member's role. This API cannot assign the derived Leader role or demote the current Leader. An unchanged role is a conflict, with an explanation that the member already has the submitted role.

On demotion, remove that person from current executives-only task assignments, including completed tasks. Append one complete snapshot for each affected task, with the caller as editor. Preserve Everyone-visible assignments. Promotion restores no previously removed assignments. Save the membership change and all task changes together.

**Order:** no collection.

#### POST /organizations/transfer-leadership

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "new_leader_user_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader may transfer leadership. The recipient must be another current member. Promote a Member recipient to Executive when necessary, change the organization's leader, and retain the former Leader as an Executive. Save these changes together. Task assignments are preserved. Transferring leadership to oneself is a conflict.

**Order:** no collection.

#### POST /organizations/remove-member

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "member_user_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

The current Leader or Executives may remove an ordinary Member. An Executive must first be demoted; the Leader cannot be removed. A nonexistent membership is an error, not successful removal.

Remove the target from all current task assignments in this organization, including completed tasks and both visibility levels. Append one complete snapshot per affected task, with the caller as editor, preserving visibility and other task fields. Remove the membership in the same transaction.

Preserve the user account, chat history, old snapshots, registered meetings, and memberships in other organizations.

**Order:** no collection.

#### POST /organizations/leave

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

The caller leaves their own membership; no target user ID is accepted. Members and Executives may leave. A Leader must first transfer leadership. A caller who is not a member receives an error.

Remove the caller from all current task assignments in this organization, including completed tasks. Append one complete snapshot per affected task, with the caller as editor. Preserve visibility and other task fields. Remove the membership in that same transaction.

Preserve the account, chat history, historical snapshots, registered meetings, and memberships elsewhere. This defines backend departure behavior beyond the frontend document's previously unspecified completion flow.

**Order:** no collection.

#### POST /organizations/delete

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader may permanently delete the organization. Delete its memberships, meetings, tasks, and task histories together. Preserve user accounts, their user-owned Messages, Sessions, and Credentials, other organization memberships, and other organizations' data. A missing organization is an error. There is no soft deletion or restoration API.

**Order:** no collection.

### Meeting APIs

#### POST /meetings/list

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer"
  }
}
```

**Output**

```json
{
  "meetings": [
    {
      "meeting_id": "integer",
      "meeting_title": "string",
      "meeting_time": "string (timestamp with timezone)",
      "meeting_visibility": "string: all | executives",
      "has_happened": "boolean",
      "transcript_status": "string: pending | ready | error",
      "summary_status": "string: pending | ready | error",
      "registered_by": {
        "user_id": "integer",
        "user_name": "string | null",
        "first_name": "string | null",
        "last_name": "string | null"
      }
    }
  ]
}
```

registered_by contains integer user_id and nullable strings user_name, first_name, and last_name, matching /meetings/read. Preserve the registrant ID after account deletion and return null for unavailable names. The frontend can calculate its registrant-specific meeting badge from these fields without a backend count.

Return only meetings the caller can currently access. Leaders and Executives see all organization meetings; Members see only all-visible meetings. Each recurring occurrence is a separate row even if titles and Zoom numbers match. An empty accessible list is a successful empty array.

meeting_time uses actual_time when present and otherwise scheduled_time. has_happened is true exactly when actual_time exists; do not infer it from the clock or the scheduled date.

Return the stored transcript and summary statuses directly, just as /meetings/read does. The frontend determines display states from those fields and has_happened. A ready summary_status means both summary and task processing are complete. The processing writer is outside these read APIs.

**Order:** meeting_time descending, then meeting_id descending.

#### POST /meetings/read

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "meeting_id": "integer"
  }
}
```

**Output**

```json
{
  "meeting_id": "integer",
  "meeting_title": "string",
  "meeting_time": "string (timestamp with timezone)",
  "meeting_visibility": "string: all | executives",
  "has_happened": "boolean",
  "transcript_status": "string: pending | ready | error",
  "summary_status": "string: pending | ready | error",
  "registered_by": {
    "user_id": "integer",
    "user_name": "string | null",
    "first_name": "string | null",
    "last_name": "string | null"
  },
  "meeting_zoom_number": "integer (64-bit)",
  "meeting_zoom_link": "string",
  "topics": "string[] | null",
  "decisions": "string[] | null",
  "people_mentioned": "Person[] | null",
  "tasks": [
    {
      "task_id": "integer",
      "task_history_id": "integer",
      "task_name": "string",
      "status": "string: incomplete | complete",
      "due_date": "string (YYYY-MM-DD) | null",
      "assignees": [
        {
          "user_id": "integer",
          "user_name": "string | null",
          "first_name": "string | null",
          "last_name": "string | null"
        }
      ]
    }
  ],
  "tasks_created_count": "integer",
  "tasks_updated_count": "integer",
  "not_applied": "Visibility-skipped task[] | null"
}
```

The linked task values come from each task's latest snapshot, independently of the snapshot recorded by this meeting.

The created and updated counts describe this meeting's processing outcomes, filtered to accessible tasks. They do not claim that the displayed latest task values were all produced by this meeting. Creation/update classification remains relevant to these counts but is not returned as an outcome tag on each task.

not_applied contains only visibility-skipped tasks. Each entry has task_id null, task_history_id null, task_name string, status incomplete, due_date as YYYY-MM-DD or null, and assignees as Person objects. No existing task was inserted for these entries, and there is no diagnostic message or error_reason.

people_mentioned and skipped-task assignees return the stored user_id, user_name, first_name, and last_name from the validated extraction-time roster. Do not query current names again. Created tasks are not copied into the JSON; their displayed latest assignments and names come from the existing task query without separate per-task name queries. Current meeting/task authorization and existing created/updated counts are retained.

The final summary artifact under core-relative SUMMARY_DIRECTORY/{meeting_id}.json contains only topics, decisions, people_mentioned, and not_applied. Missing/unreadable/invalid-root files return four null summary fields without changing statuses; malformed individual fields become null while valid siblings survive. Available empty lists stay empty. Unset/empty SUMMARY_DIRECTORY returns unavailable fields, not a fallback path. Application code uses the launcher environment rather than reading .env.

**Order:** tasks by task_id ascending; current assignees use shared person order. Topics, decisions, and people_mentioned retain generated order. Sort not_applied by task_name ascending, retaining submission order for ties; its stored assignees use shared person order.

#### POST /meetings/summary

**Successful status:** HTTP 204, empty body after extraction and storage complete.

**Input, revised contract:** the common user_id envelope with args.meeting_id, the internal registration ID, and required args.timezone, a nonblank valid IANA name such as America/Detroit or UTC. Missing, blank, non-string, unknown, or invalid names return controlled 422 before model execution, file writes, or status changes. There is no UTC/server-timezone fallback. No org_id, UUID, precomputed meeting date, transcript, prompt, roster, or model override is consumed.

Only Executives and the Leader of the meeting's organization may call it. summary_status must be pending or error; ready returns 409 with Meeting has already been processed. transcript_status must be ready. Pending/error source statuses reject without changes. If the ready source file is unavailable, record transcript_status error and leave summary_status unchanged; do not call the model.

Read the full stored Zoom summary from TRANSCRIPT_DIRECTORY/{meeting_id}.md. Convert the stored actual_time instant to args.timezone using zoneinfo.ZoneInfo, including the zone's rules at the meeting instant, and extract its calendar date. Provide the full source, this local meeting_date as YYYY-MM-DD, internal meeting ID, and roster IDs/names to the standalone model. The backend performs the conversion; the model receives a date instead of the UTC timestamp. No Zoom API/token check or chat history is involved. The summary_submission tool writes a temporary proposed result under core/data/tmp/summary/{submitted_meeting_id}.json. After successful model completion, validate the requested meeting-ID file and every referenced user ID against current membership. Any invalid ID, malformed result, tool error, or model failure fails extraction.

For an executives-only meeting, skip only each task having an ordinary Member assignee and include it in not_applied. Insert the other tasks as new tasks with inherited visibility, incomplete status, and source-meeting histories. Empty tasks/all tasks skipped are valid successful results. Tasks group relevant committed actions toward broader project outcomes, even across owners or action deadlines; to_dos retains the concrete actions, owners, and action-specific deadlines as strings. Use short broad topic labels and exclude incidental future-interest chat, even when listed under Next steps. Group assignees are combined matched responsible user IDs; a Member assignee skips the entire executives-only group. Use an explicit overall group deadline or null, resolving clear relative dates against the supplied local meeting_date. Dates remain PostgreSQL date/JSON YYYY-MM-DD values, shared across the organization without per-viewer conversion. Do not persist the request timezone or alter the stored start instant.

In one transaction insert all applicable tasks/histories, write the final four-field summary JSON, set summary_status ready, and commit. Roll back task/history inserts on failure and attempt summary_status error separately. A final file may remain after a database failure. Clean the requested temporary file at the end; wrong-ID files may remain. Repeated successful submissions simply overwrite their file. No new extraction guard, stale-file cleanup before invocation, request-specific folder, or concurrency guarantee is added.

The frontend waits for this request to finish and then calls /meetings/read. The five new functions, full prompt, error/status boundaries, and exclusions are specified in implementation/zoom.md and implementation/zoom_description.md. This route and the revised read shapes are implemented; verification results are recorded in core/test/validation.md.

#### POST /meetings/visibility-preview

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "meeting_id": "integer",
    "meeting_visibility": "string: all | executives"
  }
}
```

**Output**

```json
{
  "modified_tasks": [
    {
      "task_id": "integer",
      "task_name": "string",
      "task_status": "string: incomplete | complete",
      "task_visibility": "string: all | executives",
      "removed_assignees": [
        {
          "user_id": "integer",
          "user_name": "string | null",
          "first_name": "string | null",
          "last_name": "string | null"
        }
      ]
    }
  ]
}
```

Only the current Leader or Executives may preview the change. Consider every distinct task linked through any history row's meeting_id, not only tasks originally created by the meeting. Include completed tasks. Use current snapshots and current membership roles to calculate effects. Return only tasks that would actually change. Changing to all restores no assignments and produces empty removed_assignees arrays. No affected tasks is a successful empty modified_tasks array.

The preview changes no meeting records or task snapshots. Applying later uses current state without comparing it with this preview. The frontend does not need creation-versus-update information to use this API.

**Order:** task_id ascending; removed_assignees use the shared person order.

#### POST /meetings/visibility

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "meeting_id": "integer",
    "meeting_visibility": "string: all | executives",
    "apply_to_linked_tasks": "boolean (optional; default: false)"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may apply the change. With the option off, change only the meeting. With it on, apply the requested visibility to every distinct task linked through any historical meeting association, including completed tasks and older tasks the meeting merely updated.

For each changed task, append one complete snapshot containing its new visibility and any resulting removal of ordinary-member assignees. Use the caller as editor, no meeting_id, and preserve its other current fields. Reopening visibility restores no assignments. Tasks that already match and need no change receive no snapshot. Save the meeting change and all task changes together.

An unchanged meeting visibility can still be a successful operation if linked tasks change. If neither the meeting nor selected linked tasks would change, return a conflict with a controlled explanation. No preview-versus-apply check or preview reservation is required.

**Order:** no collection.

#### POST /meetings/delete

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "meeting_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may permanently delete a meeting. Delete the meeting record and preserve its tasks and all task history. Historical meeting_id values are retained. Later history reads omit meeting identity and title once that meeting no longer exists. A missing or inaccessible meeting is an error. No deleted ID or record is returned.

**Order:** no collection.

### Task APIs

#### POST /tasks/list

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "scope": "string: all | mine"
  }
}
```

**Output**

```json
{
  "completed_tasks": [
    {
      "task_id": "integer",
      "task_name": "string",
      "task_visibility": "string: all | executives",
      "status": "string: incomplete | complete",
      "due_date": "string (YYYY-MM-DD) | null",
      "assignees": [
        {
          "user_id": "integer",
          "user_name": "string | null",
          "first_name": "string | null",
          "last_name": "string | null"
        }
      ]
    }
  ],
  "incompleted_tasks": [
    {
      "task_id": "integer",
      "task_name": "string",
      "task_visibility": "string: all | executives",
      "status": "string: incomplete | complete",
      "due_date": "string (YYYY-MM-DD) | null",
      "assignees": [
        {
          "user_id": "integer",
          "user_name": "string | null",
          "first_name": "string | null",
          "last_name": "string | null"
        }
      ]
    }
  ]
}
```

Use the latest snapshot before filtering. Leaders and Executives see all organization tasks; Members see only all-visible tasks. For mine, the caller must be in the latest assignee set. Both arrays are always present, including when empty. The frontend derives group counts, display labels, overdue styling, and shortened assignee names.

**Order:** incompleted_tasks by due_date ascending with null dates last, then task_id ascending. completed_tasks by due_date descending with null dates last, then task_id ascending. Assignees use the shared person order.

#### POST /tasks/create

**Successful status:** HTTP 201.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_name": "string (nonblank)",
    "task_visibility": "string: all | executives (optional; default: all)",
    "overview": "string (optional; default: empty string)",
    "due_date": "string (YYYY-MM-DD) | null (optional; default: null)",
    "to_dos": [
      "string"
    ],
    "assignee_ids": [
      "integer"
    ]
  }
}
```

`to_dos` and `assignee_ids` are optional; each defaults to an empty array.

**Output**

```json
{
  "task_id": "integer"
}
```

Only the current Leader or Executives may create a task. Always create it as incomplete; status is not an input. Strip surrounding whitespace from task_name, reject blank names, and preserve its capitalization. Duplicate task names are allowed.

Deduplicate assignee IDs and require current eligible organization members. all-visible tasks allow any current member; executives-only tasks allow only Executives and the Leader. Invalid assignees reject the entire creation. Create the stable task and its first complete snapshot together, with the caller as editor and no meeting_id.

**Order:** no returned collection. Preserve submitted to-do order.

#### POST /tasks/read

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer"
  }
}
```

**Output**

```json
{
  "task_id": "integer",
  "task_name": "string",
  "task_visibility": "string: all | executives",
  "status": "string: incomplete | complete",
  "due_date": "string (YYYY-MM-DD) | null",
  "assignees": [
    {
      "user_id": "integer",
      "user_name": "string | null",
      "first_name": "string | null",
      "last_name": "string | null"
    }
  ],
  "overview": "string",
  "to_dos": [
    "string"
  ],
  "history_count": "integer"
}
```

Require current task access and use the highest task_history_id snapshot. Count all snapshots belonging to the task. Empty collections remain arrays. Assignee names may be null for deleted accounts.

**Order:** stored to-do order and the shared assignee order.

#### POST /tasks/history

**Successful status:** HTTP 200.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer"
  }
}
```

**Output**

```json
{
  "task_id": "integer",
  "task_name": "string",
  "history": [
    {
      "task_history_id": "integer",
      "task_history_ts": "string (timestamp with timezone)",
      "task_name": "string",
      "task_visibility": "string: all | executives",
      "status": "string: incomplete | complete",
      "overview": "string",
      "due_date": "string (YYYY-MM-DD) | null",
      "to_dos": [
        "string"
      ],
      "meeting_id": "integer (conditionally present)",
      "meeting_title": "string (conditionally present)",
      "editor": "Person | null",
      "assignees": [
        {
          "user_id": "integer",
          "user_name": "string | null",
          "first_name": "string | null",
          "last_name": "string | null"
        }
      ]
    }
  ]
}
```

The editor's names may be null after account deletion while its user_id remains. For an inaccessible or deleted source meeting, omit both meeting fields. Do not supply a hidden meeting title or link. Manual entries have editor information and no meeting fields.

Recheck access using the latest task visibility before returning any entries. Once permitted, return all snapshots, including those with older, different visibility values. The frontend compares adjacent complete snapshots to describe changes and expands entries without another fetch.

**Order:** task_history_id descending. The first entry is current; timestamps are not the ordering key. Preserve to-do order and use the shared assignee order.

#### POST /tasks/overview

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "overview": "string"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may edit, including completed tasks. Replace the complete overview. Empty text clears it. Append one complete manual snapshot preserving every other latest field, including visibility. An identical overview is HTTP 409 and adds no snapshot.

**Order:** no collection.

#### POST /tasks/to-dos

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "to_dos": [
      "string"
    ]
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may edit, including completed tasks. Replace the complete ordered list. An empty array clears it. Append one complete manual snapshot preserving all other current fields. An identical list, including order, is HTTP 409 and adds no snapshot.

**Order:** no returned collection; preserve submitted to-do order.

#### POST /tasks/due-date

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "due_date": "string (YYYY-MM-DD) | null"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may edit, including completed tasks. Replace the due date; null clears it. Append one complete manual snapshot preserving every other current field. An unchanged date is HTTP 409 and adds no snapshot. Invalid date input is HTTP 422.

**Order:** no collection.

#### POST /tasks/status

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "status": "string: incomplete | complete"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may change status. Both completing a task and reopening it are allowed. Append one complete manual snapshot changing only status. Preserve assignments, visibility, overview, due date, name, and to-dos. An unchanged status is HTTP 409 and adds no snapshot.

**Order:** no collection.

#### POST /tasks/visibility

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "task_visibility": "string: all | executives"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may change visibility, including on completed tasks. Restricting a task removes ordinary-member assignees. Append one complete snapshot combining visibility and assignment effects, even when visibility is the only changed field. Use the caller as editor and no meeting_id. Save the change together and preserve all other latest fields.

Reopening to all restores no assignments. Source-meeting visibility is unchanged. An identical requested visibility is HTTP 409 and adds no snapshot.

**Order:** no collection.

#### POST /tasks/assignees

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer",
    "add": [
      "integer"
    ],
    "remove": [
      "integer"
    ]
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may edit assignments, including on completed tasks. Deduplicate IDs within each array. Reject an ID appearing in both arrays and reject two empty arrays. Every addition must identify a current eligible member. Executives-only tasks allow only current Executives and the Leader.

Every ID in add must not already be assigned. Every ID in remove must currently be assigned. If any condition fails, reject the entire operation without partial changes. Append one complete manual snapshot containing both additions and removals, preserving latest visibility and other task fields. Compare and save against current state as one indivisible operation.

Already-assigned additions and absent-assignee removals are HTTP 409. Overlapping arrays, two empty arrays, missing memberships, and ineligible additions are HTTP 422. A nonexistent proposed user and an existing user outside the organization both produce the same missing-membership explanation, “Assignee is not a member of this organization.” No separate assignee account-existence check is performed.

**Order:** no collection returned. Input ID order does not affect assignment-set comparison.

#### POST /tasks/delete

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {
    "org_id": "integer",
    "task_id": "integer"
  }
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Only the current Leader or Executives may permanently delete a task. Delete its stable row and every history snapshot together. Preserve source meetings. The task disappears from accessible lists and later task/history reads fail. Missing and inaccessible tasks use the same controlled HTTP 422 response. No soft deletion, restoration, or deleted-ID response is included.

**Order:** no collection.

### Account API

#### POST /users/delete

**Successful status:** HTTP 204.

**Input**

```json
{
  "user_id": "integer",
  "args": {}
}
```

**Output**

HTTP 204 with an empty body. There is no JSON output.

Before changing anything, check whether the caller leads any organization. If so, reject with HTTP 409 and detail reading “Transfer leadership of every organization you lead before deleting your account.” Do not first leave some organizations and then discover the leadership restriction.

Reject account deletion with 409 while chat holds the existing per-user guard. Reserve that same guard during deletion and release it in finally. Chat must recheck caller existence after acquiring its guard, before message writes, to cover preparation admitted before deletion; keep envelope verification before guard acquisition. Otherwise, leave every organization: remove current task assignments, including completed-task assignments; append one complete snapshot per affected task with the departing user as editor; preserve visibility and other fields; and remove memberships. Then delete the user row. Save all account-deletion effects in one transaction.

User deletion directly cascades their Messages and Credentials. Preserve organizations, registered meetings, historical snapshots, and other users' data. Historical registrant, editor, and assignee IDs remain, with unavailable person names returned as null.

**Order:** no collection.

FastAPI documentation is also available at `/docs`, `/redoc`, and `/openapi.json`.


### Zoom account connection

#### GET /oauth/zoom/callback

Zoom sends either nonempty `code` and `state`, or `error=access_denied` and nonempty `state`. The backend returns 302 to the fixed `ingenious://oauth/zoom/callback` URI with only those encoded fields, plus `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Repeated protocol fields, mixed success/error, missing fields, and unsupported errors return 422 with `Invalid Zoom authorization callback.` No JSON envelope or user ID is accepted here. The iOS app must compare state before submitting the code.

#### POST /zoom/connect

```json
{
  "user_id": "integer",
  "args": {
    "code": "string (nonempty, non-whitespace content)"
  }
}
```

Returns an empty 204 only after credential persistence commits. The backend exchanges the original code and verifies the stable Zoom identity through `/users/me`; frontend token, issuer, identity, redirect, or client-configuration fields confer no authority. Different Ingenious users can explicitly authorize the same Zoom account. Reconnection preserves first-connection timestamps and updates tokens for every existing association with that Zoom identity. Organization membership is irrelevant.

| Status | Detail |
| --- | --- |
| 403 | `Zoom authorization required.` for missing credentials or definite refresh rejection in a future calling operation |
| 422 | `code must be a nonempty string.`, `Zoom authorization code is invalid or expired.`, or existing envelope/user validation |
| 500 | `Internal server error.` for missing/invalid backend settings, classified OAuth client/request errors, or internal failure |
| 502 | `Unable to communicate with Zoom.` for provider/transport/unusable-response failures |
| 504 | `Zoom request timed out.` |

Errors contain only the string `detail`. Start authorization for the exact authorization-required 403, offer a new attempt after invalid code, and treat 502/504 as operation failures. Callback denial stays in the app flow. Codes, tokens, profiles, and credential rows never appear in API responses. There is no standalone access-check endpoint. Meeting-resource operations return authorization-required 403 for upstream HTTP 401 without forced refresh or retry; only definite refresh rejection deletes the shared credential group.

## Code-only Marketplace testing (user-approved extension)

GET /oauth/zoom/callback with a nonblank code and **no state parameter** now calls the same connect_zoom helper as POST /zoom/connect. It verifies the Zoom identity, commits the actor association and shared token update, and returns empty 204 without an iOS redirect. No frontend is required for this test path. A 204 is the success response; no HTML success page, tokens, or profile is returned.

Set server-only ZOOM_TEST_USER_ID to an existing Ingenious integer user ID. There is no default. This server explicitly uses **1**, configured by /etc/systemd/system/ingenious.service.d/zoom-marketplace-test.conf. This setting is independent of Zoom credentials and does not modify the credential file. Each successful Marketplace authorization replaces that Ingenious test user's Zoom connection; separate testers do not get separate Ingenious ownership through this branch. Missing/malformed/out-of-range configuration returns generic 500; an unknown configured user returns 422 before any Zoom exchange. Remove the setting to disable successful code-only testing.

Callbacks **containing state** keep the original iOS redirect flow. Empty state, repeated protocol fields, code/error mixtures, and denial without state remain 422. Do not add a fabricated state to a Marketplace callback. Start a fresh Marketplace authorization attempt; the new branch exchanges its newly issued code directly. Existing code/refresh OAuth error classification and metadata-only logging remain unchanged.

## Zoom meeting APIs

The six implemented Zoom routes comprise GET /oauth/zoom/callback, POST /zoom/connect, and the four meeting APIs below. [Zoom design decisions](implementation/zoom_description.md) and [implementation plan](implementation/zoom.md) remain the source of truth. Meeting registration requires the current create.sql schema; startup never reconstructs an existing database.

### POST /zoom/meeting/check

Send user_id with args.zoom_number, a positive 64-bit number without display spaces. The backend checks the caller's Zoom access and lists all pages with type=scheduled. Match a listed entry by PMI when present, otherwise API id; keep only concrete future scheduled times and available recurring occurrences. Expand each distinct matching series once and fail the request if required expansion fails rather than returning incomplete success.

Success is 200 with meetings containing title from Zoom, start_time, zoom_number, api_meeting_id, and nullable occurrence_id, ordered by scheduled start time. Several candidates are valid; no candidate is 422. No explicit host comparison is added after the host-specific list.

### POST /zoom/meeting/add

Send user_id with args.org_id, meeting_visibility as all or executives, user-defined title, zoom_number, api_meeting_id, and optional occurrence_id. The caller must currently be Executive or Leader in that organization. Direct Zoom lookup verifies the returned meeting ID, host against the connected issuer_user_id, and invitation number, and supplies fresh time/link information.

For an occurrence-specific lookup, a successful response accepts the selection; it need not echo occurrence_id or occurrences. If occurrence_id was omitted and the response contains occurrences, return 422 even for an empty or single-item array. Trim outer title whitespace and reject blank titles; keep its case and add no new length limit.

Success is 201 with the internal meeting_id. One pending registration per organization and Zoom number is permitted; another is 409. Other organizations may independently register the same number or a different occurrence. The session UUID and actual time start null, with both artifact statuses pending.

### POST /zoom/meeting/sessions

Send user_id and args.meeting_id only; do not send org_id. The backend loads the meeting's organization and checks Executive/Leader authority. With check_zoom_access, list ended sessions for the registered number over the past one month and fetch actual details to verify host/number and obtain start/end times. Exclude out-of-window instances before fetching details.

Success is 200 with sessions containing uuid, start_time, and end_time in actual-start order. Empty sessions is valid. Listing changes no meeting state and does not return the currently selected UUID or a selected flag. The frontend chooses the intended actual session.

### POST /zoom/meeting/transcript

Send user_id with args.meeting_id and args.uuid. Derive the organization from the internal meeting, then check current Executive/Leader authority and summary_status together. Reject summary_status ready with 409 and Meeting has already been processed.; this means Ingenious summary and task generation completed.

Reserve a separate in-memory meeting guard keyed by internal meeting_id before processing. Another retrieval for that meeting returns 409 and Transcript retrieval is already in progress. Different meetings remain independent. The guard is separate from chat/user guards and stays held through all success/error handling and until any started file write finishes.

Use check_zoom_access before past-session verification and before fetching its summary. Verify the actual UUID, Zoom number, and host against the caller's issuer_user_id. After verification, check for another internal meeting in the same organization already using that UUID. Exclude the selected meeting itself and check every transcript/summary status. A conflict returns 409 with Zoom session is already assigned to another meeting in this organization. before any association, status, file change, or summary fetch. The same meeting may retry its UUID; another organization may use it independently. Perform the check and association in one short transaction under the existing organization lock. Then commit the selected UUID, actual start time, and transcript_status pending together for this one meeting. The derived has_happened is now true, even if subsequent retrieval fails.

Fetch the Zoom summary by actual UUID. Save its nonblank summary_content as UTF-8 Markdown in TRANSCRIPT_DIRECTORY/{meeting_id}.md, with core-relative directory resolution, a temporary file, atomic replacement, and blocking I/O offloaded from the event loop. Then commit transcript_status ready and return empty 204. Leave scheduled time, frontend title, other meetings, and summary_status unchanged.

Retry and replacement use this same API regardless of transcript_status while summary_status is not ready. Do not recheck role again at final publication or status/error updates; an admitted request can complete after demotion/removal. Failure after association preserves the selected UUID and actual time and attempts transcript_status error. Missing/blank content is controlled 400; local file/configuration/database failure is 500. If error recording fails, do not hide the original failure. Files can remain after a failed database update. Always release the meeting guard after cleanup and outstanding file work.

### Meeting resource error responses

These provider classifiers inspect HTTP status and the step, not Zoom numeric codes or messages. Token exchange keeps its separately documented status/error-string rules.

| Zoom response and operation | Backend response |
| --- | --- |
| HTTP 401 at any resource step | 403: Zoom authorization required. |
| HTTP 404 at meeting/past-session lookup, or 400/404 at occurrence lookup | 422: Zoom meeting is unavailable. |
| HTTP 404 at summary lookup after verification | 422: Zoom summary is unavailable. |
| Other error or unusable response | 502 with a fixed failed-step explanation |
| Network timeout | 504: Zoom request timed out. |

The fixed 502 details are Unable to retrieve Zoom meeting., Unable to list Zoom sessions., Unable to retrieve Zoom session., and Unable to retrieve Zoom summary. A missing summary is not automatically temporary. The frontend may offer manual retry after 422; no 503 is implied.

### Excluded Zoom choices

- Decided to not implement or configure the deprecated webhook routes or periodic polling for this MVP.
- Decided to not require a purchased domain, tunnel, managed OAuth platform, or webhook secret for manual retrieval.
- Decided to not automatically select the newest/closest session or reconstruct an exact occurrence from a session UUID.
- Decided to not require org_id in manual requests or expose the current selected UUID in normal reads.
- Decided to not assign the same actual UUID to a different internal meeting in the same organization, even after retrieval failed.
- Decided to not fan out manual replacement across rows sharing a Zoom number or UUID.
- Decided to not replace an already processed meeting or add concurrent same-meeting retrieval.
- Decided to not use numeric Zoom resource codes, return provider prose, or refresh/retry a resource after its HTTP 401.
- Decided to not add automatic processing or task matching; manual POST /meetings/summary is implemented. Distributed guards, schema migrations, and legacy backfills remain excluded.
- Deployment and verification results are recorded in test/validation.md. The complete decision/exclusion list is at the end of implementation/zoom_description.md.

### Excluded manual extraction choices

- Decided to not return error_reason or general diagnostic messages, keep mentioned people as strings, or store created tasks in the final JSON.
- Decided to not match existing tasks, infer hypothetical work, or invent people, overview details, steps, or deadlines.
- Decided to not mark summary_status error for an unavailable ready transcript; record transcript_status error instead.
- Decided to not add new extraction guards, initial stale-file cleanup, or request-specific temporary folders now; named-timezone conversion in the handler is approved.
- Decided to not default a missing/invalid timezone, use a fixed UTC offset or UTC/server/request date for interpretation, ask the model to convert timestamps, or store timezone-bearing due dates.
- Decided to not keep exhaustive topics, split groups solely by individual owners/deadlines, or promote incidental conversation to project tasks merely from a Next steps label.
- Decided to not accept a file after model/tool failure, commit tasks individually, or roll back final-file replacement after a database failure.
