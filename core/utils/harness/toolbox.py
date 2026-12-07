"""Assemble native chat tools and bind authenticated search context."""

import logging
import math
from typing import Annotated
import httpx
from pydantic import Strict
from starlette.exceptions import HTTPException
from langchain.tools import ToolRuntime
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from utils.common.verify import validate_id
from utils.db.members import list_organization_members
from utils.db.organizations import list_user_organizations
from utils.information.meetings import load_meeting_markdown, validate_read_meeting
from utils.information.members import validate_member
from utils.information.tasks import read_task_history
from utils.search.retrieval import search_chunks

logger = logging.getLogger(__name__)


@tool('getWeather')
async def get_weather(lat: float, lon: float) -> float:
    """Return the current temperature in Celsius at latitude lat and longitude lon."""
    try:
        if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError('Coordinates must be finite and within geographic bounds.')
        async with httpx.AsyncClient(timeout=None) as client:
            # The agent's total budget governs this single, unretried HTTP attempt.
            response = await client.get('https://api.open-meteo.com/v1/forecast', params={
                'latitude': lat, 'longitude': lon,
                'current': 'temperature_2m', 'temperature_unit': 'celsius',
            })

            response.raise_for_status()
            temperature = response.json()['current']['temperature_2m']
            if temperature is None:
                raise ValueError('Current temperature is unavailable.')
            return temperature
    except Exception as error:
        status = getattr(getattr(error, 'response', None), 'status_code', None)

        metadata = dict(operation='weather_request', error_type=type(error).__name__)
        if type(status) is int:
            metadata['status_code'] = status
        logger.error('Weather request failed', extra=metadata)
        raise


def build_tools(state):
    """Assemble request-bound tools using the authenticated caller’s context."""
    user_id, pool, search, timezone = (state[key] for key in ('user_id', 'pool', 'search', 'timezone'))

    @tool
    async def search_information(query: str, org_id: int | None = None,
                                 creation_start_date: str | None = None, creation_end_date: str | None = None,
                                 due_start_date: str | None = None, due_end_date: str | None = None,
                                 assignee_ids: list[int] | None = None) -> list | str:
        """Let the agent search accessible passages with optional organization, date, and assignment filters."""
        passages = await search_chunks(
            pool, search, user_id, query, caller_timezone=timezone, org_id=org_id,
            creation_start_date=creation_start_date, creation_end_date=creation_end_date,
            due_start_date=due_start_date, due_end_date=due_end_date, assignee_ids=assignee_ids,
        )
        # LangChain treats an empty list as content blocks, which some providers reject in tool messages.
        return passages or '[]'

    @tool
    async def get_task_history(task_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
        """Let the agent inspect a task’s complete history without terminating chat on an expected lookup failure."""
        try:
            validate_id(task_id, 'task_id')
            async with pool.connection() as connection:
                result = await read_task_history(connection, user_id, task_id)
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
                'Snapshot recorded at': row['task_history_ts'].astimezone(timezone).isoformat(),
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

    @tool
    async def get_meeting_summary(meeting_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
        """Let the agent read identifiers and complete Markdown for an accessible meeting."""
        try:
            validate_id(meeting_id, 'meeting_id')
            async with pool.connection() as connection:
                meeting, _ = await validate_read_meeting(connection, user_id, meeting_id)
            if meeting['transcript_status'] != 'ready':
                raise HTTPException(422, detail='Meeting transcript is not ready.')
            try:
                markdown = await load_meeting_markdown(meeting_id, search.get('transcript_directory'))
            except (OSError, ValueError):
                raise HTTPException(422, detail='Meeting summary could not be read.') from None
        except HTTPException:
            return ToolMessage(content='Meeting summary is unavailable.', status='error',
                               name='get_meeting_summary', tool_call_id=runtime.tool_call_id)
        return {'Meeting ID': meeting_id, 'Organization ID': meeting['org_id'], 'Zoom summary Markdown': markdown}

    @tool
    async def get_my_organizations(runtime: ToolRuntime) -> list | ToolMessage:
        """Let the agent discover the caller’s organization IDs and names."""
        try:
            async with pool.connection() as connection:
                rows = await list_user_organizations(connection, user_id)
        except HTTPException:
            return ToolMessage(content='Organizations are unavailable.', status='error',
                               name='get_my_organizations', tool_call_id=runtime.tool_call_id)
        return [{'Organization ID': row['org_id'], 'Organization name': row['org_name']} for row in rows]

    @tool
    async def get_organization_roster(org_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
        """Let the agent resolve people in an organization the caller belongs to."""
        try:
            validate_id(org_id, 'org_id')
            async with pool.connection() as connection:
                await validate_member(connection, org_id, user_id)
                members = await list_organization_members(connection, org_id)
        except HTTPException:
            return ToolMessage(content='Organization roster is unavailable.', status='error',
                               name='get_organization_roster', tool_call_id=runtime.tool_call_id)
        return {'Organization ID': org_id, 'Members': [
            {'User ID': member['user_id'], 'Username': member['user_name'],
             'First name': member['first_name'], 'Last name': member['last_name'],
             'Position': 'Leader/Executive' if member['position'] == 'Leader' else member['position']}
            for member in members
        ]}

    return [get_weather, search_information, get_task_history, get_meeting_summary,
            get_my_organizations, get_organization_roster]
