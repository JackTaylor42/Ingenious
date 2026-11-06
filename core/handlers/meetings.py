"""Expose accessible meeting metadata, summaries, and linked-task visibility changes."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from utils.verify.verify import parse_api_request
from utils.db.organizations import lock_organization
from utils.db.members import list_member_positions
from utils.db.users import load_people
from utils.db.tasks import load_organization_tasks, load_meeting_outcomes, insert_snapshot
from utils.db.meetings import load_organization_meetings, set_meeting_visibility, delete_meeting
from utils.information.access import require_meeting
from utils.information.tasks import visibility_effects
from utils.information.meetings import load_meeting_summary, filter_not_applied


async def handle_list_meetings(request: Request):
    """Return currently accessible meeting metadata in descending meeting-time order."""
    try:
        parsed = await parse_api_request(request, 'meetings/list')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id])}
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
        parsed = await parse_api_request(request, 'meetings/read')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        meeting_id = args.get('meeting_id')
        if type(meeting_id) is not int or not -(2 ** 31) <= meeting_id < 2 ** 31:
            raise HTTPException(422, detail='meeting_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            meeting = await require_meeting(connection, org_id, meeting_id)
            if meeting['meeting_visibility'] == 'executives' and actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Requested item is unavailable.')
            detail = {key: meeting[key] for key in
                      ('meeting_id', 'meeting_title', 'meeting_time', 'meeting_visibility', 'has_happened',
                       'transcript_status', 'summary_status', 'registered_by', 'meeting_zoom_number', 'meeting_zoom_link')}
            linked_tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id)
            tasks = []
            for task in linked_tasks:
                if task['task_visibility'] == 'executives' and actor_position not in ('Executive', 'Leader'):
                    continue
                item = {key: task[key] for key in ('task_id', 'task_history_id', 'task_name', 'status', 'due_date')}
                item['assignees'] = await load_people(connection, task['assignees'])
                tasks.append(item)
            accessible_task_ids = {task['task_id'] for task in tasks}
            outcomes = await load_meeting_outcomes(connection, org_id, meeting_id)
            detail['tasks'] = tasks
            # A meeting created a task only when its source snapshot is that task's earliest history row.
            detail['tasks_created_count'] = sum(row['earliest_task_history_id'] == row['meeting_task_history_id']
                                                for row in outcomes if row['task_id'] in accessible_task_ids)
            detail['tasks_updated_count'] = sum(row['earliest_task_history_id'] != row['meeting_task_history_id']
                                                for row in outcomes if row['task_id'] in accessible_task_ids)
            summary = await load_meeting_summary(meeting_id)
            entries = summary['not_applied']
            # Failed updates can identify tasks that never received a successful meeting-history link.
            diagnostic_ids = list(dict.fromkeys(entry['task_id'] for entry in entries
                                               if entry['task_id'] is not None)) if entries is not None else []
            diagnostic_tasks = await load_organization_tasks(connection, org_id, task_ids=diagnostic_ids) if diagnostic_ids else []
            accessible_task_ids = {task['task_id'] for task in diagnostic_tasks
                                   if task['task_visibility'] == 'all' or actor_position in ('Executive', 'Leader')}
            detail |= summary | {'not_applied': filter_not_applied(entries, accessible_task_ids)}
        return detail
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_preview_meeting_visibility(request: Request):
    """Preview changed linked-task visibility and removed assignees without reserving changes."""
    try:
        parsed = await parse_api_request(request, 'meetings/visibility-preview')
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
                                    await list_member_positions(connection, org_id, [user_id])}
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
        parsed = await parse_api_request(request, 'meetings/visibility')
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
                                    await list_member_positions(connection, org_id, [user_id])}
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
                    if task['task_visibility'] == meeting_visibility:
                        continue
                    removed = await visibility_effects(connection, org_id, task['assignees'], task['task_visibility'], meeting_visibility)
                    snapshot = {key: task[key] for key in
                                ('task_name', 'status', 'task_visibility', 'overview', 'due_date', 'to_dos', 'assignees')}
                    snapshot['task_visibility'] = meeting_visibility
                    snapshot['assignees'] = [user_id for user_id in task['assignees'] if user_id not in removed]
                    await insert_snapshot(connection, task['task_id'], user_id, snapshot)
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
        parsed = await parse_api_request(request, 'meetings/delete')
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
                                    await list_member_positions(connection, org_id, [user_id])}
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
