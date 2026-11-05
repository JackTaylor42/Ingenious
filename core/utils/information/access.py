from fastapi import HTTPException
from utils.db.tasks import load_organization_tasks
from utils.db.meetings import load_organization_meetings


async def require_task(connection, org_id, task_id):
    tasks = await load_organization_tasks(connection, org_id, task_ids=[task_id])
    if not tasks:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return tasks[0]


async def require_meeting(connection, org_id, meeting_id):
    meetings = await load_organization_meetings(connection, org_id, meeting_id=meeting_id)
    if not meetings:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return meetings[0]
