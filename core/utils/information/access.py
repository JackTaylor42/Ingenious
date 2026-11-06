"""Require resource existence and organization ownership; handlers enforce actor access."""

from fastapi import HTTPException
from utils.db.tasks import load_organization_tasks
from utils.db.meetings import load_organization_meetings


async def require_task(connection, org_id, task_id):
    """Return current organization-owned task state or raise the unavailable error."""
    tasks = await load_organization_tasks(connection, org_id, task_ids=[task_id])
    if not tasks:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return tasks[0]


async def require_meeting(connection, org_id, meeting_id):
    """Return the meeting in the requested organization or raise the generic unavailable error."""
    meetings = await load_organization_meetings(connection, org_id, meeting_id=meeting_id)
    if not meetings:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return meetings[0]
