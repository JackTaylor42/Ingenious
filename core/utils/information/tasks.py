"""Validate assignment eligibility and prepare complete task snapshots without writes."""

from fastapi import HTTPException
from utils.db.members import list_organization_members
from utils.db.tasks import load_organization_tasks, load_task


async def require_task(connection, org_id, task_id):
    """Return current task full snapshot or raise the unavailable error."""
    task = await load_task(connection, org_id, task_id)
    if task is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return task


async def validate_assignees(connection, org_id, assignee_ids, task_visibility):
    """Return deduplicated eligible member IDs in submitted order or reject the first invalid ID."""
    # Deduplication and preserves order by dict keys.
    assignee_ids = list(dict.fromkeys(assignee_ids))
    # Get all assignee's ID and positions in the organization.
    positions_by_user_id = {row['user_id']: row['position'] for row in
                            await list_organization_members(connection, org_id, assignee_ids)}
    for user_id in assignee_ids:
        position = positions_by_user_id.get(user_id)
        # Check for assignees who doesn't exist in the return (not a member).
        if position is None:
            raise HTTPException(422, detail='Assignee is not a member of this organization.')
        # Check for invalid access.
        if task_visibility == 'executives' and position == 'Member':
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
        # Directly modify the snapshot. Timestamp, editor, row ID will not be selected in the db function.
        snapshot = await require_task(connection, org_id, task['task_id'])
        snapshot['assignees'] = [
            user_id for user_id in snapshot['assignees'] if user_id != member_user_id
        ]
        changes.append(dict(task_id=task['task_id'], snapshot=snapshot))
    return changes
