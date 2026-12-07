"""Validate task access and assignments, then prepare snapshots for authorized changes."""

from datetime import date
from fastapi import HTTPException
from utils.db.members import list_organization_members
from utils.db.tasks import load_organization_tasks, load_task_detail, load_task_row, load_one_task_full_history
from utils.db.users import load_users
from utils.db.organizations import get_organization, lock_organization
from utils.common.verify import validate_id
from utils.information.members import Role, require_member_roles, validate_member, validate_executive, can_view


async def validate_read_task(connection, user_id, task_id):
    """Return task details and the caller's role."""
    task = await load_task_detail(connection, task_id)
    if task is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    role = await validate_member(connection, task['org_id'], user_id)
    if not can_view(role, task['task_visibility']):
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

    history = []
    task_keys = ('task_name', 'task_visibility', 'status', 'overview',
                 'due_date', 'to_dos', 'task_history_id', 'task_history_ts')
    for snapshot in snapshots:
        # Extract fields from history.
        entry = {key: snapshot[key] for key in task_keys}
        entry['snapshot_status'] = 'current' if snapshot['task_history_id'] == snapshots[0]['task_history_id'] else 'historical'
        # Optional source meeting and editor.
        if snapshot['meeting_visibility'] is not None and (
            can_view(role, snapshot['meeting_visibility'])
        ):
            entry['meeting_id'] = snapshot['meeting_id']
            entry['meeting_title'] = snapshot['meeting_title']
        editor = snapshot['editor']
        entry['editor'] = people_by_id[editor] if editor is not None else None
        # Get assignee info.
        assignee_ids = set(snapshot['assignees'])
        entry['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
        history.append(entry)
    org_id = current['org_id']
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
    await validate_executive(connection, org_id, user_id)
    task = await load_task_detail(connection, task_id)
    if task is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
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
    task_visibility = args.get('task_visibility', 'all')
    if task_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='task_visibility must be all or executives.')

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


async def validate_assignees(connection, org_id, assignee_ids, task_visibility):
    """Return deduplicated eligible member IDs in submitted order or reject the first invalid ID."""
    # Deduplication and preserves order by dict keys.
    assignee_ids = list(dict.fromkeys(assignee_ids))
    # Get all positions and validity in the organization.
    required_role = Role.Executive if task_visibility == 'executives' else Role.Member
    roles = await require_member_roles(connection, org_id, assignee_ids, [required_role] * len(assignee_ids))
    for user_id in assignee_ids:
        position, valid = roles[user_id]
        # Check for assignees who doesn't exist in the return (not a member).
        if position is None:
            raise HTTPException(422, detail='Assignee is not a member of this organization.')
        # Check for invalid access.
        if not valid:
            raise HTTPException(422, detail='Assignee must be an Executive or Leader for this task.')
    return assignee_ids


async def visibility_effects(connection, org_id, current_assignee_ids, current_visibility, intended_visibility):
    """Return sorted assignee IDs removed by restricting visibility; reject unchanged visibility."""
    if current_visibility == intended_visibility:
        raise HTTPException(409, detail='Task visibility is unchanged.')
    # No assignee removed if changing from 'Executives' to 'All'.
    if intended_visibility == 'all':
        return []
    # Deduplicate current_assignee_ids and preverses original order using dict key conversion.
    assignee_ids = list(dict.fromkeys(current_assignee_ids))
    positions_by_user_id = {row['user_id']: row['position'] for row in
                            await list_organization_members(connection, org_id, assignee_ids)}
    # 'All' to 'Executives' visibility change.
    return sorted(user_id for user_id in assignee_ids
                  if positions_by_user_id.get(user_id) == 'Member')


async def change_task_field(snapshot, field, value):
    """Change one field in an already authorized snapshot, rejecting an unchanged value."""
    # Reuse the handler's locked snapshot instead of loading the same task again.
    if snapshot[field] == value:
        raise HTTPException(409, detail='Task field is unchanged.')
    snapshot[field] = value
    return snapshot


async def remove_user_assignments(connection, org_id, member_user_id, visibility):
    """
    Return full snapshots removing a user from matching current task assignments.
    visibility = "all" includes both visibility groups; "executives" only process executive tasks.
    """
    tasks = await load_organization_tasks(
        connection, org_id, assignee_id=member_user_id,
        task_visibility='executives' if visibility == 'executives' else None,
    )
    changes = []
    for task in tasks:
        # Directly modify the snapshot assignees.
        snapshot = await load_task_detail(connection, task['task_id'])
        if snapshot is None or snapshot['org_id'] != org_id:
            raise HTTPException(422, detail='Requested item is unavailable.')
        snapshot['assignees'] = [
            user_id for user_id in snapshot['assignees'] if user_id != member_user_id
        ]
        changes.append(snapshot)
    return changes
