"""Expose accessible meeting metadata, summaries, and linked-task visibility changes."""

from fastapi import HTTPException, Request
import asyncio
import json
import logging
import os
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from starlette.responses import Response
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from utils.verify.verify import parse_api_request
from utils.db.organizations import lock_organization
from utils.db.members import list_organization_members
from utils.db.users import load_people
from utils.db.tasks import (load_organization_tasks, load_meeting_related_tasks, insert_manual_snapshot,
                            insert_task, insert_meeting_snapshot)
from utils.db.meetings import (load_organization_meetings, set_meeting_visibility, delete_meeting,
                               load_zoom_meeting, set_zoom_transcript_status, set_meeting_summary_status)
from utils.information.access import require_meeting, require_task
from utils.information.tasks import visibility_effects
from utils.information.meetings import load_meeting_summary
from utils.harness.summary import run_summary_agent


logger = logging.getLogger(__name__)


async def handle_list_meetings(request: Request):
    """Return currently accessible meeting metadata in descending meeting-time order."""
    try:
        parsed = await parse_api_request(request)
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_organization_members(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            meetings = await load_organization_meetings(connection, org_id)
            meetings = [{key: meeting[key] for key in
                         ('meeting_id', 'meeting_title', 'meeting_time', 'meeting_visibility', 'has_happened',
                          'transcript_status', 'summary_status', 'registered_by')}
                        for meeting in meetings if meeting['meeting_visibility'] == 'all'
                        or actor_position in ('Executive', 'Leader')]
        return dict(meetings=meetings)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_read_meeting(request: Request):
    """Combine accessible meeting metadata, current task outcomes, and optional summary fields."""
    try:
        parsed = await parse_api_request(request)
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        meeting_id = args.get('meeting_id')
        if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
            raise HTTPException(422, detail='meeting_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_organization_members(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            meeting = await require_meeting(connection, org_id, meeting_id)
            if meeting['meeting_visibility'] == 'executives' and actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Requested item is unavailable.')
            detail = {key: meeting[key] for key in
                      ('meeting_id', 'meeting_title', 'meeting_time', 'meeting_visibility', 'has_happened',
                       'transcript_status', 'summary_status', 'registered_by', 'meeting_zoom_number', 'meeting_zoom_link')}
            linked_tasks = await load_meeting_related_tasks(connection, meeting_id)
            tasks = []
            created_count = 0
            for task in linked_tasks:
                if task['task_visibility'] == 'executives' and actor_position not in ('Executive', 'Leader'):
                    continue
                item = {key: task[key] for key in ('task_id', 'task_history_id', 'task_name', 'status', 'due_date')}
                item['assignees'] = task['assignees']
                tasks.append(item)
                created_count += task['created_by_meeting']
            detail['tasks'] = tasks
            # A meeting created a task only when its source snapshot is that task's earliest history row.
            detail['tasks_created_count'] = created_count
            detail['tasks_updated_count'] = len(tasks) - created_count
            summary = await load_meeting_summary(meeting_id)
            # DEPRECATED: Failed updates can identify tasks that never received a successful meeting-history link.
            detail |= summary
        return detail
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_preview_meeting_visibility(request: Request):
    """Preview changed linked-task visibility and removed assignees without reserving changes."""
    try:
        parsed = await parse_api_request(request)
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        meeting_id = args.get('meeting_id')
        if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
            raise HTTPException(422, detail='meeting_id must be a supported integer.')
        meeting_visibility = args.get('meeting_visibility')
        if meeting_visibility not in ('all', 'executives'):
            raise HTTPException(422, detail='meeting_visibility must be all or executives.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_organization_members(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            if actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Executive or Leader authority is required.')
            await require_meeting(connection, org_id, meeting_id)
            tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id)
            modified_tasks = []
            for task in tasks:
                if task['task_visibility'] == meeting_visibility:
                    continue
                removed = await visibility_effects(connection, org_id, task['assignees'], task['task_visibility'], meeting_visibility)
                modified_tasks.append(dict(task_id=task['task_id'], task_name=task['task_name'], task_status=task['status'],
                                           task_visibility=meeting_visibility, removed_assignees=await load_people(connection, removed)))
        return dict(modified_tasks=modified_tasks)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_change_meeting_visibility(request: Request):
    """Apply meeting and optional linked-task visibility changes in one transaction."""
    try:
        parsed = await parse_api_request(request)
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        meeting_id = args.get('meeting_id')
        if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
            raise HTTPException(422, detail='meeting_id must be a supported integer.')
        meeting_visibility = args.get('meeting_visibility')
        if meeting_visibility not in ('all', 'executives'):
            raise HTTPException(422, detail='meeting_visibility must be all or executives.')
        apply_to_linked_tasks = args.get('apply_to_linked_tasks', False)
        if type(apply_to_linked_tasks) is not bool:
            raise HTTPException(422, detail='apply_to_linked_tasks must be a boolean.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_organization_members(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            if actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Executive or Leader authority is required.')
            meeting = await require_meeting(connection, org_id, meeting_id)
            changed = meeting['meeting_visibility'] != meeting_visibility
            if apply_to_linked_tasks:
                tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id)
                for task in tasks:
                    task = await require_task(connection, org_id, task['task_id'])
                    if task['task_visibility'] == meeting_visibility:
                        continue
                    removed = await visibility_effects(
                        connection, org_id, task['assignees'],
                        task['task_visibility'], meeting_visibility,
                    )
                    snapshot = {
                        key: task[key]
                        for key in (
                            'task_name', 'status', 'task_visibility',
                            'overview', 'due_date', 'to_dos', 'assignees',
                        )
                    }
                    snapshot['task_visibility'] = meeting_visibility
                    snapshot['assignees'] = [user_id for user_id in task['assignees'] if user_id not in removed]
                    await insert_manual_snapshot(connection, task['task_id'], user_id, snapshot)
                    changed = True
            if meeting['meeting_visibility'] != meeting_visibility:
                await set_meeting_visibility(connection, meeting_id, meeting_visibility)
            if not changed:
                raise HTTPException(409, detail='Meeting and linked task visibility are unchanged.')
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_delete_meeting(request: Request):
    """Delete an authorized meeting while preserving historical task provenance."""
    try:
        parsed = await parse_api_request(request)
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        meeting_id = args.get('meeting_id')
        if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
            raise HTTPException(422, detail='meeting_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_organization_members(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            if actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Executive or Leader authority is required.')
            await require_meeting(connection, org_id, meeting_id)
            await delete_meeting(connection, meeting_id)
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_generate_meeting_summary(request: Request):
    parsed = await parse_api_request(request)
    user_id, meeting_id = parsed['user_id'], parsed['args'].get('meeting_id')
    if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
        raise HTTPException(422, detail='meeting_id must be a supported integer.')
    timezone = parsed['args'].get('timezone')
    if not isinstance(timezone, str) or not timezone.strip():
        raise HTTPException(422, detail='timezone must be a valid IANA timezone name.')
    try:
        timezone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, detail='timezone must be a valid IANA timezone name.') from None
    guards = request.app.state.meeting_guards
    if meeting_id in guards:
        raise HTTPException(409, detail='Meeting processing is already in progress.')
    owner = request.state.request_id
    guards[meeting_id] = owner
    try:
        pool = request.app.state.pool
        core = Path(__file__).resolve().parents[1]
        async with pool.connection() as connection:
            meeting = await load_zoom_meeting(connection, meeting_id)
            if meeting is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            positions = await list_organization_members(connection, meeting['org_id'], [user_id])
            position = next((row['position'] for row in positions if row['user_id'] == user_id), None)
            if position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            if position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Executive or Leader authority is required.')
            if meeting['summary_status'] == 'ready':
                raise HTTPException(409, detail='Meeting has already been processed.')
            if meeting['transcript_status'] != 'ready':
                raise HTTPException(422, detail='Meeting transcript is not ready.')
        directory = os.environ.get('TRANSCRIPT_DIRECTORY')
        if not directory or not directory.strip():
            raise HTTPException(500, detail='Internal server error.')
        try:
            transcript = await asyncio.to_thread((core / directory / f'{meeting_id}.md').read_text, encoding='utf-8')
        except (OSError, UnicodeError):
            async with pool.connection() as connection:
                if await set_zoom_transcript_status(connection, [meeting_id], 'error') != 1:
                    raise HTTPException(500, detail='Internal server error.') from None
            raise HTTPException(500, detail='Meeting transcript is unavailable.') from None
        temporary = core / 'data/tmp/summary' / f'{meeting_id}.json'
        try:
            meeting_date = meeting['actual_time'].astimezone(timezone).date()
            async with pool.connection() as connection:
                members = await list_organization_members(connection, meeting['org_id'])
            roster = [{key: member[key] for key in ('user_id', 'user_name', 'first_name', 'last_name')} for member in members]
            await run_summary_agent(request.app.state.runners, transcript, meeting_id, meeting_date, roster)
            result = json.loads(await asyncio.to_thread(temporary.read_text, encoding='utf-8'))
            if (not isinstance(result, dict) or type(result.get('meeting_id')) is not int
                    or any(not isinstance(result.get(field), list) or not all(isinstance(item, str) for item in result[field])
                           for field in ('topics', 'decisions'))
                    or not isinstance(result.get('people_mentioned'), list)
                    or not all(type(user_id) is int for user_id in result['people_mentioned'])
                    or not isinstance(result.get('tasks'), list)):
                raise ValueError('Invalid summary submission.')
            proposals = []
            for task in result['tasks']:
                if (not isinstance(task, dict) or not {'task_name', 'overview', 'to_dos', 'assignees', 'due_date'} <= task.keys()
                        or not isinstance(task['task_name'], str) or not task['task_name'].strip()
                        or not isinstance(task['overview'], str)
                        or not isinstance(task['to_dos'], list) or not all(isinstance(step, str) for step in task['to_dos'])
                        or not isinstance(task['assignees'], list) or not all(type(assignee) is int for assignee in task['assignees'])):
                    raise ValueError('Invalid summary task.')
                due_date = task['due_date']
                if due_date is not None:
                    if not isinstance(due_date, str) or len(due_date) != 10 or date.fromisoformat(due_date).isoformat() != due_date:
                        raise ValueError('Invalid summary task date.')
                    due_date = date.fromisoformat(due_date)
                proposals.append(dict(task_name=task['task_name'], overview=task['overview'], to_dos=task['to_dos'],
                                      assignees=list(dict.fromkeys(task['assignees'])), due_date=due_date,
                                      status='incomplete', task_visibility=meeting['meeting_visibility']))
            async with pool.connection() as connection:
                members = await list_organization_members(connection, meeting['org_id'])
                people = {member['user_id']: {key: member[key] for key in ('user_id', 'user_name', 'first_name', 'last_name')}
                          for member in members}
                mentioned = result['people_mentioned']
                if any(member not in people for member in mentioned) or any(
                        assignee not in people for task in proposals for assignee in task['assignees']):
                    raise ValueError('Summary references an unavailable organization member.')
                ordinary = {member['user_id'] for member in members if member['position'] == 'Member'}
                applicable, skipped = [], []
                for task in proposals:
                    if meeting['meeting_visibility'] == 'executives' and ordinary.intersection(task['assignees']):
                        assignees = sorted((people[assignee] for assignee in task['assignees']),
                                           key=lambda person: (person['first_name'], person['last_name'], person['user_name'], person['user_id']))
                        skipped.append(dict(task_id=None, task_history_id=None, task_name=task['task_name'], status='incomplete',
                                            due_date=task['due_date'].isoformat() if task['due_date'] is not None else None,
                                            assignees=assignees))
                    else:
                        applicable.append(task)
                summary = dict(topics=result['topics'], decisions=result['decisions'],
                               people_mentioned=[people[member] for member in mentioned],
                               not_applied=sorted(skipped, key=lambda task: task['task_name']))
                directory = os.environ.get('SUMMARY_DIRECTORY')
                if not directory or not directory.strip():
                    raise HTTPException(500, detail='Internal server error.')
                directory = core / directory
                for task in applicable:
                    task_id = await insert_task(connection, meeting['org_id'])
                    await insert_meeting_snapshot(connection, task_id, meeting_id, task)
                await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)
                await asyncio.to_thread((directory / f'{meeting_id}.json').write_text,
                                        json.dumps(summary, ensure_ascii=False), encoding='utf-8')
                if await set_meeting_summary_status(connection, meeting_id, 'ready') != 1:
                    raise HTTPException(500, detail='Internal server error.')
            return Response(status_code=204)
        except BaseException as error:
            try:
                async with pool.connection() as connection:
                    if await set_meeting_summary_status(connection, meeting_id, 'error') != 1:
                        raise RuntimeError('Meeting summary status was not saved.')
            except Exception as failure:
                logger.error('Meeting summary error status could not be saved.', extra=dict(operation='meetings/summary',
                             request_id=request.state.request_id, error_type=type(failure).__name__))
            if isinstance(error, (asyncio.CancelledError, HTTPException)) or not isinstance(error, Exception):
                raise
            logger.error('Meeting summary extraction failed.', extra=dict(operation='meetings/summary',
                         request_id=request.state.request_id, status_code=500, error_type=type(error).__name__))
            raise HTTPException(500, detail='Internal server error.') from None
        finally:
            try:
                await asyncio.to_thread(temporary.unlink, missing_ok=True)
            except Exception as error:
                logger.error('Meeting submission cleanup failed.', extra=dict(operation='meetings/summary',
                             request_id=request.state.request_id, error_type=type(error).__name__))
    finally:
        if guards.get(meeting_id) == owner:
            del guards[meeting_id]
