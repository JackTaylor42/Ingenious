"""Expose task reads and atomic edits under current organization permissions."""

from datetime import date
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, Response
from utils.verify.verify import parse_api_request, validate_id
from utils.information import members as member_access
from utils.db.organizations import lock_organization
from utils.db.users import load_people
from utils.db.tasks import (load_organization_tasks, load_task_history, count_task_history,
                            insert_task, insert_manual_snapshot, delete_task)
from utils.information.tasks import require_task, validate_assignees, visibility_effects, change_task_field


async def handle_list_tasks(request: Request):
    """Return accessible current tasks grouped by completion and ordered by due date."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    scope = args.get('scope')
    if scope not in ('all', 'mine'):
        raise HTTPException(422, detail='scope must be all or mine.')
    async with request.app.state.pool.connection() as connection:
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.')
        tasks = await load_organization_tasks(connection, org_id, assignee_id=user_id if scope == 'mine' else None)
        tasks = [task for task in tasks if member_access.can_view(actor_position, task['task_visibility'])]
        user_ids = {user_id for task in tasks for user_id in task['assignees']}
        people = await load_people(connection, sorted(user_ids)) if user_ids else []
        completed_tasks, incompleted_tasks = [], []
        for task in tasks:
            item = {key: task[key] for key in ('task_id', 'task_name', 'task_visibility', 'status', 'due_date')}
            assignee_ids = set(task['assignees'])
            item['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
            (completed_tasks if task['status'] == 'complete' else incompleted_tasks).append(item)
        incompleted_tasks.sort(key=lambda task: (task['due_date'] is None, task['due_date'] or date.max, task['task_id']))
        completed_tasks.sort(key=lambda task: (task['due_date'] is None,
                                              -task['due_date'].toordinal() if task['due_date'] else 0, task['task_id']))
    return dict(completed_tasks=completed_tasks, incompleted_tasks=incompleted_tasks)


async def handle_create_task(request: Request):
    """Create task ownership and its initial manual snapshot in one authorized transaction."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_name = args.get('task_name')
    if not isinstance(task_name, str) or not task_name.strip():
        raise HTTPException(422, detail='task_name must be a nonblank string.')
    task_name = task_name.strip()
    task_visibility = args.get('task_visibility', 'all')
    if task_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='task_visibility must be all or executives.')
    overview = args.get('overview', '')
    if not isinstance(overview, str):
        raise HTTPException(422, detail='overview must be a string.')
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
    to_dos = args.get('to_dos', [])
    if not isinstance(to_dos, list) or any(not isinstance(item, str) for item in to_dos):
        raise HTTPException(422, detail='to_dos must be a string array.')
    assignee_ids = args.get('assignee_ids', [])
    if not isinstance(assignee_ids, list) or any(type(user_id) is not int or not -(2 ** 31) <= user_id < 2 ** 31 for user_id in assignee_ids):
        raise HTTPException(422, detail='assignee_ids must be a supported integer array.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        assignees = await validate_assignees(connection, org_id, assignee_ids, task_visibility)
        task_id = await insert_task(connection, org_id)
        snapshot = dict(task_name=task_name, status='incomplete', task_visibility=task_visibility,
                        overview=overview, due_date=due_date, to_dos=to_dos, assignees=assignees)
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return JSONResponse(dict(task_id=task_id), status_code=201)


async def handle_read_task(request: Request):
    """Return current task details and history count under the latest visibility rule."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    async with request.app.state.pool.connection() as connection:
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.')
        current = await require_task(connection, org_id, task_id)
        if not member_access.can_view(actor_position, current['task_visibility']):
            raise HTTPException(422, detail='Requested item is unavailable.')
        detail = {key: current[key] for key in
                  ('task_id', 'task_name', 'task_visibility', 'status', 'overview', 'due_date', 'to_dos')}
        detail['assignees'] = await load_people(connection, current['assignees'])
        detail['history_count'] = await count_task_history(connection, task_id)
    return detail


async def handle_read_task_history(request: Request):
    """Return all snapshots after checking current task visibility and source-meeting access."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    async with request.app.state.pool.connection() as connection:
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.')
        current = await require_task(connection, org_id, task_id)
        if not member_access.can_view(actor_position, current['task_visibility']):
            raise HTTPException(422, detail='Requested item is unavailable.')
        snapshots = await load_task_history(connection, task_id)
        user_ids = {user_id for snapshot in snapshots for user_id in snapshot['assignees']}
        user_ids.update(snapshot['editor'] for snapshot in snapshots if snapshot['editor'] is not None)
        people = await load_people(connection, sorted(user_ids)) if user_ids else []
        people_by_id = {person['user_id']: person for person in people}
        history = []
        for snapshot in snapshots:
            entry = dict(task_history_id=snapshot['task_history_id'], task_history_ts=snapshot['task_history_ts'])
            entry |= {key: snapshot[key] for key in
                      ('task_name', 'task_visibility', 'status', 'overview', 'due_date', 'to_dos')}
            if snapshot['source_meeting_visibility'] is not None and (
                member_access.can_view(actor_position, snapshot['source_meeting_visibility'])
            ):
                entry['meeting_id'] = snapshot['meeting_id']
                entry['meeting_title'] = snapshot['source_meeting_title']
            editor = snapshot['editor']
            entry['editor'] = people_by_id[editor] if editor is not None else None
            assignee_ids = set(snapshot['assignees'])
            entry['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
            history.append(entry)
    return dict(task_id=task_id, task_name=current['task_name'], history=history)


async def handle_change_task_overview(request: Request):
    """Append a complete snapshot replacing only the authorized task's overview."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    overview = args.get('overview')
    if not isinstance(overview, str):
        raise HTTPException(422, detail='overview must be a string.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        snapshot = await change_task_field(connection, org_id, task_id, 'overview', overview)
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_to_dos(request: Request):
    """Append a complete snapshot replacing the ordered to-do descriptions."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    to_dos = args.get('to_dos')
    if not isinstance(to_dos, list) or any(not isinstance(item, str) for item in to_dos):
        raise HTTPException(422, detail='to_dos must be a string array.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        snapshot = await change_task_field(connection, org_id, task_id, 'to_dos', to_dos)
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_due_date(request: Request):
    """Append a complete snapshot setting or clearing the validated due date."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    if 'due_date' not in args:
        raise HTTPException(422, detail='due_date is required.')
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
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        snapshot = await change_task_field(connection, org_id, task_id, 'due_date', due_date)
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_status(request: Request):
    """Append a complete snapshot changing completion status after an authority check."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    status = args.get('status')
    if status not in ('incomplete', 'complete'):
        raise HTTPException(422, detail='status must be incomplete or complete.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        snapshot = await change_task_field(connection, org_id, task_id, 'status', status)
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_visibility(request: Request):
    """Append one snapshot combining visibility changes and ineligible-assignee removal."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    task_visibility = args.get('task_visibility')
    if task_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='task_visibility must be all or executives.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        current = await require_task(connection, org_id, task_id)
        removed = await visibility_effects(connection, org_id, current['assignees'], current['task_visibility'], task_visibility)
        snapshot = {key: current[key] for key in
                        ('task_name', 'status', 'task_visibility', 'overview', 'due_date', 'to_dos', 'assignees')}
        snapshot['task_visibility'] = task_visibility
        snapshot['assignees'] = [user_id for user_id in current['assignees'] if user_id not in removed]
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_assignees(request: Request):
    """Validate additions and removals against current assignments, then save one snapshot."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    add, remove = args.get('add'), args.get('remove')
    if not isinstance(add, list) or any(type(user_id) is not int or not -(2 ** 31) <= user_id < 2 ** 31 for user_id in add):
        raise HTTPException(422, detail='add must be a supported integer array.')
    if not isinstance(remove, list) or any(type(user_id) is not int or not -(2 ** 31) <= user_id < 2 ** 31 for user_id in remove):
        raise HTTPException(422, detail='remove must be a supported integer array.')
    add, remove = list(dict.fromkeys(add)), list(dict.fromkeys(remove))
    if not add and not remove:
        raise HTTPException(422, detail='At least one assignment change is required.')
    if set(add) & set(remove):
        raise HTTPException(422, detail='add and remove must not overlap.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        current = await require_task(connection, org_id, task_id)
        current_assignees = set(current['assignees'])
        for assignee_id in add:
            if assignee_id in current_assignees:
                raise HTTPException(409, detail='Assignee is already assigned to this task.')
        for assignee_id in remove:
            if assignee_id not in current_assignees:
                raise HTTPException(409, detail='Assignee is not assigned to this task.')
        assignees = await validate_assignees(connection, org_id, add, current['task_visibility'])
        snapshot = {key: current[key] for key in
                        ('task_name', 'status', 'task_visibility', 'overview', 'due_date', 'to_dos', 'assignees')}
        snapshot['assignees'] = [user_id for user_id in current['assignees'] if user_id not in remove] + assignees
        await insert_manual_snapshot(connection, task_id, user_id, snapshot)
    return Response(status_code=204)


async def handle_delete_task(request: Request):
    """Delete an authorized task and its history while preserving source meetings."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
        await require_task(connection, org_id, task_id)
        await delete_task(connection, task_id)
    return Response(status_code=204)
