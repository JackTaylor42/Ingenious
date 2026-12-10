"""Read authorized task history for chat."""

from typing import Annotated

from pydantic import Strict
from starlette.exceptions import HTTPException
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from utils.common.verify import validate_id
from utils.information.tasks import read_task_history


@tool
async def get_task_history(task_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
    """Inspect a task's complete history."""
    context = runtime.context
    try:
        validate_id(task_id, 'task_id')
        async with context['pool'].connection() as connection:
            result = await read_task_history(connection, context['user_id'], task_id)
    except HTTPException:
        return ToolMessage(content='Task history is unavailable.', status='error',
                           name='get_task_history', tool_call_id=runtime.tool_call_id)
    person_labels = (('user_id', 'User ID'), ('user_name', 'Username'),
                     ('first_name', 'First name'), ('last_name', 'Last name'))
    history = []
    for row in result['history']:
        editor = row['editor']
        snapshot = {
            'Task history/snapshot ID': row['task_history_id'],
            'Snapshot recorded at': row['task_history_ts'].astimezone(context['timezone']).isoformat(),
            'Task name': row['task_name'],
            'Task visibility': row['task_visibility'],
            'Task completion status': row['status'],
            'Overview': row['overview'],
            'Task due date': row['due_date'].isoformat() if row['due_date'] is not None else None,
            'To-dos': row['to_dos'],
            'Snapshot status': row['snapshot_status'],
            'Produced by': 'meeting' if editor is None else 'manual edition',
            'Editor user ID': editor['user_id'] if editor is not None else None,
            'Editor': {label: editor[field] for field, label in person_labels} if editor is not None else None,
            'Assignee user IDs': [person['user_id'] for person in row['assignees']],
            'Assignees': [{label: person[field] for field, label in person_labels} for person in row['assignees']],
        }
        if 'meeting_id' in row:
            snapshot['Source meeting ID'] = row['meeting_id']
            snapshot['Source meeting title'] = row['meeting_title']
        elif editor is not None:
            snapshot['Source meeting ID'] = None
        history.append(snapshot)
    return {'Task ID': result['task_id'], 'Task name': result['task_name'],
            'Organization ID': result['org_id'], 'Organization name': result['org_name'], 'Task history': history}
