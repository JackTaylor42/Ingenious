"""Validate assignment eligibility and prepare complete task snapshots without writes."""

from fastapi import HTTPException
from utils.db.members import list_organization_members
from utils.db.tasks import load_organization_tasks
from utils.information.access import require_task


async def validate_assignees(connection, org_id, assignee_ids, task_visibility):
    """Return deduplicated eligible member IDs in submitted order or reject the first invalid ID."""
    assignee_ids = list(dict.fromkeys(assignee_ids))
    positions_by_user_id = {row['user_id']: row['position'] for row in
                            await list_organization_members(connection, org_id, assignee_ids)}
    for user_id in assignee_ids:
        position = positions_by_user_id.get(user_id)
        if position is None:
            raise HTTPException(422, detail='Assignee is not a member of this organization.')
        if task_visibility == 'executives' and position == 'Member':
            raise HTTPException(422, detail='Assignee must be an Executive or Leader for this task.')
    return assignee_ids


async def visibility_effects(connection, org_id, current_assignee_ids, current_visibility, intended_visibility):
    """Return sorted assignee IDs removed by restricting visibility; reject unchanged visibility."""
    if current_visibility == intended_visibility:
        raise HTTPException(409, detail='Task visibility is unchanged.')
    if intended_visibility == 'all':
        return []
    assignee_ids = list(dict.fromkeys(current_assignee_ids))
    positions_by_user_id = {row['user_id']: row['position'] for row in
                            await list_organization_members(connection, org_id, assignee_ids)}
    return sorted(user_id for user_id in assignee_ids
                  if positions_by_user_id.get(user_id) not in ('Executive', 'Leader'))


async def change_task_field(connection, org_id, task_id, field, value):
    """Prepare the seven mutable snapshot fields with one change, rejecting an unchanged value."""
    current = await require_task(connection, org_id, task_id)
    if current[field] == value:
        raise HTTPException(409, detail='Task field is unchanged.')
    snapshot = {key: current[key] for key in
                ('task_name', 'status', 'task_visibility', 'overview', 'due_date', 'to_dos', 'assignees')}
    snapshot[field] = value
    return snapshot


async def remove_user_assignments(connection, org_id, member_user_id, visibility):
    """Prepare full snapshots removing a user from matching current task assignments.

    visibility="all" includes both visibility groups; "executives" limits cleanup
    to restricted tasks. The caller supplies history authorship and saves the changes.
    """
    tasks = await load_organization_tasks(
        connection, org_id, assignee_id=member_user_id,
        task_visibility='executives' if visibility == 'executives' else None,
    )
    changes = []
    for task in tasks:
        current = await require_task(connection, org_id, task['task_id'])
        snapshot = {
            key: current[key]
            for key in (
                'task_name', 'status', 'task_visibility',
                'overview', 'due_date', 'to_dos', 'assignees',
            )
        }
        snapshot['assignees'] = [
            user_id for user_id in current['assignees'] if user_id != member_user_id
        ]
        changes.append(dict(task_id=task['task_id'], snapshot=snapshot))
    return changes
