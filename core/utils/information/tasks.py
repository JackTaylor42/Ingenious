"""Validate task access and assignments, then prepare snapshots for authorized changes."""

from datetime import date
from fastapi import HTTPException
from utils.db.members import list_organization_members, list_organization_roles
from utils.db.tasks import load_organization_tasks, load_task_detail, load_task_row, load_one_task_full_history
from utils.db.users import load_users
from utils.db.organizations import get_organization, lock_organization
from utils.common.verify import validate_id
from utils.information.members import can_view, parse_visibility, require_edit, validate_member


async def validate_read_task(connection, user_id, task_id):
    """Return task details and the caller's role."""
    task = await load_task_detail(connection, task_id)
    if task is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    role = await validate_member(connection, task['org_id'], user_id)
    if not can_view(role['role_id'], task['task_visibility']):
        raise HTTPException(422, detail='Requested item is unavailable.')
    return task, role


async def read_task_history(connection, user_id, task_id):
    """Assemble a task’s authorized complete history for HTTP responses and agent tools."""
    # Check user's membership to match task visibility
    current, role = await validate_read_task(connection, user_id, task_id)

    # Load all snapshots.
    snapshots = await load_one_task_full_history(connection, task_id)
    # Get all user IDs in all past assignees and editor of each history and their info.
    user_ids = {user_id for snapshot in snapshots for user_id in snapshot['assignees']}
    user_ids.update(snapshot['editor'] for snapshot in snapshots if snapshot['editor'] is not None)
    people = await load_users(connection, sorted(user_ids))
    people_by_id = {person['user_id']: person for person in people}

    org_id = current['org_id']
    active_roles = {row['role_id'] for row in await list_organization_roles(connection, org_id)}
    history = []
    task_keys = ('task_name', 'task_visibility', 'status', 'overview',
                 'due_date', 'to_dos', 'task_history_id', 'task_history_ts')
    for snapshot in snapshots:
        # Extract fields from history.
        entry = {key: snapshot[key] for key in task_keys}
        if entry['task_visibility'] is not None:
            entry['task_visibility'] = [role_id for role_id in entry['task_visibility'] if role_id in active_roles]
        entry['snapshot_status'] = 'current' if snapshot['task_history_id'] == snapshots[0]['task_history_id'] else 'historical'
        # Optional source meeting and editor.
        if snapshot['source_meeting_id'] is not None and can_view(role['role_id'], snapshot['meeting_visibility']):
            entry['meeting_id'] = snapshot['meeting_id']
            entry['meeting_title'] = snapshot['meeting_title']
        editor = snapshot['editor']
        entry['editor'] = people_by_id[editor] if editor is not None else None
        # Get assignee info.
        assignee_ids = set(snapshot['assignees'])
        entry['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
        history.append(entry)
    organization = await get_organization(connection, org_id)
    if organization is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return dict(task_id=task_id, task_name=current['task_name'], org_id=org_id,
                org_name=organization['org_name'], history=history)


async def validate_change_task(connection, user_id, org_id, task_id):
    """Lock the supplied organization, verify ownership and authority, and return the latest snapshot."""
    # The caller owns the transaction, so this lock also covers its subsequent writes.
    await lock_organization(connection, org_id)
    task = await load_task_row(connection, task_id)
    if task is None or task['org_id'] != org_id:
        raise HTTPException(422, detail='Requested item is unavailable.')
    task, member = await validate_read_task(connection, user_id, task_id)
    require_edit(member, 'can_edit_task')
    return task


async def validate_task_fields(args):
    """Validate and return all fields in manual task creation."""
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')

    # Check task name.
    task_name = args.get('task_name')
    if not isinstance(task_name, str) or not task_name.strip():
        raise HTTPException(422, detail='task_name must be a nonblank string.')
    task_name = task_name.strip()

    # Check task visibility
    task_visibility = parse_visibility(args, 'task_visibility')

    # Check task overview.
    overview = args.get('overview', '')
    if not isinstance(overview, str):
        raise HTTPException(422, detail='overview must be a string.')

    # Check task due date in YYYY-MM-DD can be none.
    due_date = args.get('due_date')
    if due_date is not None:
        if not isinstance(due_date, str):
            raise HTTPException(422, detail='due_date must be YYYY-MM-DD or null.')
        try:
            due_date = date.fromisoformat(due_date)
        except ValueError:
            raise HTTPException(422, detail='due_date must be YYYY-MM-DD or null.') from None
        if due_date.isoformat() != args['due_date']:
            raise HTTPException(422, detail='due_date must be YYYY-MM-DD or null.')

    # Check to dos to be a list of string.
    to_dos = args.get('to_dos', [])
    if not isinstance(to_dos, list) or any(not isinstance(item, str) for item in to_dos):
        raise HTTPException(422, detail='to_dos must be a string array.')

    # Check assignees.
    assignee_ids = args.get('assignee_ids', [])
    if not isinstance(assignee_ids, list):
        raise HTTPException(422, detail='assignee_ids must be a supported integer array.')
    for assignee_id in assignee_ids:
        validate_id(assignee_id, 'assignee_ids entry')
    return org_id, task_name, task_visibility, overview, due_date, to_dos, assignee_ids


async def load_assignee_roles(connection, org_id, assignee_ids):
    if not assignee_ids:
        return {}
    members = await list_organization_members(connection, org_id, sorted(set(assignee_ids)))
    return {member['user_id']: member['role_id'] for member in members}


def eligible_assignees(assignee_ids, roles, visibility):
    return [user_id for user_id in dict.fromkeys(assignee_ids) if can_view(roles.get(user_id), visibility)]


async def validate_assignees(connection, org_id, assignee_ids, task_visibility):
    """Reject a manual assignment if any requested member cannot view the task."""
    roles = await load_assignee_roles(connection, org_id, assignee_ids)
    assignees = eligible_assignees(assignee_ids, roles, task_visibility)
    if len(assignees) != len(set(assignee_ids)):
        raise HTTPException(422, detail='Assignees must be organization members who can view this task.')
    return assignees


async def prepare_task_visibility(connection, org_id, task, visibility):
    """Compute the complete snapshot and the assignments removed by an access change."""
    roles = await load_assignee_roles(connection, org_id, task['assignees'])
    assignees = eligible_assignees(task['assignees'], roles, visibility)
    removed = sorted(set(task['assignees']).difference(assignees))
    return task | dict(task_visibility=visibility, assignees=assignees), removed


async def change_task_field(snapshot, field, value):
    """Change one field in an already authorized snapshot, rejecting an unchanged value."""
    # Reuse the handler's locked snapshot instead of loading the same task again.
    if snapshot[field] == value:
        raise HTTPException(409, detail='Task field is unchanged.')
    snapshot[field] = value
    return snapshot


async def remove_user_assignments(connection, org_id, member_user_id, next_role_id=None):
    """Return snapshots removing assignments the member will no longer be able to read."""
    tasks = await load_organization_tasks(connection, org_id, assignee_id=member_user_id)
    changes = []
    for task in tasks:
        if can_view(next_role_id, task['task_visibility']):
            continue
        snapshot = await load_task_detail(connection, task['task_id'])
        changes.append(snapshot | dict(assignees=[user_id for user_id in snapshot['assignees']
                                                  if user_id != member_user_id]))
    return changes
