"""Require resource existence and organization ownership; handlers enforce actor access."""

from fastapi import HTTPException
from utils.db.tasks import load_task
from utils.db.meetings import load_meeting


async def require_task(connection, org_id, task_id):
    """Return current organization-owned task state or raise the unavailable error."""
    task = await load_task(connection, org_id, task_id)
    if task is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return task


async def require_meeting(connection, org_id, meeting_id):
    """Return the meeting in the requested organization or raise the generic unavailable error."""
    meeting = await load_meeting(connection, org_id, meeting_id)
    if meeting is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return meeting
