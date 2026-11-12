"""Validate assignment eligibility and prepare complete task snapshots without writes."""

from datetime import date
from fastapi import HTTPException
from utils.db.members import list_organization_members
from utils.db.tasks import load_organization_tasks, load_task
from utils.verify.verify import validate_id
from utils.information.members import Role, require_member_roles


async def require_task(connection, org_id, task_id):
    """Return current task full snapshot or raise the unavailable error."""
    task = await load_task(connection, org_id, task_id)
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


async def change_task_field(connection, org_id, task_id, field, value):
    """Prepare snapshot with only one field changed from the current latest version, rejecting an unchanged value."""
    snapshot = await require_task(connection, org_id, task_id)
    # Directly modify the snapshot. Timestamp, editor, row ID will not be selected in the db function.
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
        snapshot = await require_task(connection, org_id, task['task_id'])
        snapshot['assignees'] = [
            user_id for user_id in snapshot['assignees'] if user_id != member_user_id
        ]
        changes.append(snapshot)
    return changes
