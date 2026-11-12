"""Expose task reads and atomic edits under current organization permissions."""

from datetime import date
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, Response
from utils.verify.verify import parse_api_request, validate_id
from utils.information.members import Role, can_view, validate_member, validate_executive
from utils.information.tasks import validate_task_fields
from utils.db.organizations import lock_organization
from utils.db.users import load_people
from utils.db.tasks import (load_organization_tasks, load_task_history, count_task_history,
                            insert_task, insert_manual_snapshot, delete_task)
from utils.information.tasks import require_task, validate_assignees, visibility_effects, change_task_field


async def handle_list_tasks(request: Request):
    """Return accessible current tasks grouped by completion and ordered by due date."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    scope = args.get('scope')
    if scope not in ('all', 'mine'):
        raise HTTPException(422, detail='scope must be all or mine.')
    
    async with request.app.state.pool.connection() as connection:
        # Caller must be a member of the org
        role = await validate_member(connection, org_id, user_id)

        # Load all tasks based on the assignee and visibility filter.
        tasks = await load_organization_tasks(
            connection, org_id,
            assignee_id=user_id if scope == 'mine' else None,
            task_visibility='all' if role == Role.Member else None,
        )
        # Keys for tasks' brief info.
        task_keys = ('task_id', 'task_name', 'task_visibility', 'status', 'due_date')

        # Get the information of all related users.
        user_ids = {user_id for task in tasks for user_id in task['assignees']}
        people = await load_people(connection, sorted(user_ids))
        completed_tasks, incompleted_tasks = [], []
        for task in tasks:
            item = {key: task[key] for key in task_keys}
            # Get the full info of assignees for the current task.
            assignee_ids = set(task['assignees'])
            item['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
            # Append based on completion status.
            (completed_tasks if task['status'] == 'complete' else incompleted_tasks).append(item)
        # Incompleted tasks: first sort by existence of due date, then sort by ascending due date, then task ID.
        incompleted_tasks.sort(key=lambda task: (task['due_date'] is None, task['due_date'] or date.max, task['task_id']))
        # Completed tasks: first sort by existence of due date, then sort by descending due date, then task ID.
        completed_tasks.sort(key=lambda task: (task['due_date'] is None,
                                              -task['due_date'].toordinal() if task['due_date'] else 0, task['task_id']))
    return dict(completed_tasks=completed_tasks, incompleted_tasks=incompleted_tasks)


async def handle_create_task(request: Request):
    """Manually create task and its initial manual snapshot."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Validate all fields.
    org_id, task_name, task_visibility, overview, due_date, to_dos, assignee_ids = await validate_task_fields(args)

    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # Check if the user is an executive.
        await validate_executive(connection, org_id, user_id)
        # Check assginees to see if all matches the task's visibility and insert task with first task history.
        assignees = await validate_assignees(connection, org_id, assignee_ids, task_visibility)
        task_id = await insert_task(connection, org_id)
        snapshot = dict(task_id=task_id, task_name=task_name, status='incomplete', task_visibility=task_visibility,
                        overview=overview, due_date=due_date, to_dos=to_dos, assignees=assignees)
        await insert_manual_snapshot(connection, user_id, snapshot)
    return JSONResponse(dict(task_id=task_id), status_code=201)


async def handle_read_task(request: Request):
    """Return current task details and history count."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')

    async with request.app.state.pool.connection() as connection:
        # Check user's membership to match task visibility
        role = await validate_member(connection, org_id, user_id)
        current = await require_task(connection, org_id, task_id)
        if not can_view(role, current['task_visibility']):
            raise HTTPException(422, detail='Requested item is unavailable.')

        # Keys for a task detail page.
        task_keys = ('task_id', 'task_name', 'task_visibility',
                     'status', 'overview', 'due_date', 'to_dos')
        detail = {key: current[key] for key in task_keys}
        # Get the names of the assignees and conut history.
        detail['assignees'] = await load_people(connection, current['assignees'])
        detail['history_count'] = await count_task_history(connection, task_id)
    return detail


async def handle_read_task_history(request: Request):
    """Return all snapshots after checking current task visibility and source-meeting access."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')

    async with request.app.state.pool.connection() as connection:
        # Check user's membership to match task visibility
        role = await validate_member(connection, org_id, user_id)
        current = await require_task(connection, org_id, task_id)
        if not can_view(role, current['task_visibility']):
            raise HTTPException(422, detail='Requested item is unavailable.')

        # Load all snapshots.
        snapshots = await load_task_history(connection, task_id)
        # Get all user IDs in all past assignees and editor of each history and their info.
        user_ids = {user_id for snapshot in snapshots for user_id in snapshot['assignees']}
        user_ids.update(snapshot['editor'] for snapshot in snapshots if snapshot['editor'] is not None)
        people = await load_people(connection, sorted(user_ids))
        people_by_id = {person['user_id']: person for person in people}

        history = []
        task_keys = ('task_name', 'task_visibility', 'status', 'overview',
                     'due_date', 'to_dos', 'task_history_id', 'task_history_ts')
        for snapshot in snapshots:
            # Extract fields from history.
            entry = {key: snapshot[key] for key in task_keys}
            # Optional source meeting and editor.
            if snapshot['meeting_visibility'] is not None and (
                can_view(role, snapshot['meeting_visibility'])
            ):
                entry['meeting_id'] = snapshot['meeting_id']
                entry['meeting_title'] = snapshot['meeting_title']
            editor = snapshot['editor']
            entry['editor'] = people_by_id[editor] if editor is not None else None
            # Get assignee info.
            assignee_ids = set(snapshot['assignees'])
            entry['assignees'] = [person for person in people if person['user_id'] in assignee_ids]
            history.append(entry)
    return dict(task_id=task_id, task_name=current['task_name'], history=history)


async def handle_change_task_overview(request: Request):
    """Append a complete snapshot replacing the task's overview."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    overview = args.get('overview')
    if not isinstance(overview, str):
        raise HTTPException(422, detail='overview must be a string.')

    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Get the updated snapshot and insert history.
        snapshot = await change_task_field(connection, org_id, task_id, 'overview', overview)
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_to_dos(request: Request):
    """Append a complete snapshot replacing to-do descriptions."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    to_dos = args.get('to_dos')
    if not isinstance(to_dos, list) or any(not isinstance(item, str) for item in to_dos):
        raise HTTPException(422, detail='to_dos must be a string array.')
    
    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Get the updated snapshot and insert history.
        snapshot = await change_task_field(connection, org_id, task_id, 'to_dos', to_dos)
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_due_date(request: Request):
    """Append a complete snapshot setting or clearing due date."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    # Require the field so an explicit null clears the due date.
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
        # Reject other date formats accepted by fromisoformat.
        if due_date.isoformat() != args['due_date']:
            raise HTTPException(422, detail='due_date must be YYYY-MM-DD or null.')

    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Get the updated snapshot and insert history.
        snapshot = await change_task_field(connection, org_id, task_id, 'due_date', due_date)
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_status(request: Request):
    """Append a complete snapshot changing completion status."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    status = args.get('status')
    if status not in ('incomplete', 'complete'):
        raise HTTPException(422, detail='status must be incomplete or complete.')
    
    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Get the updated snapshot and insert history.
        snapshot = await change_task_field(connection, org_id, task_id, 'status', status)
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_visibility(request: Request):
    """Append one snapshot combining visibility changes and ineligible-assignee removal."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    task_visibility = args.get('task_visibility')
    if task_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='task_visibility must be all or executives.')

    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Check that the task belongs to the org and get its current snapshot.
        current = await require_task(connection, org_id, task_id)
        # Get members removed from changing visibility.
        removed = await visibility_effects(connection, org_id, current['assignees'], current['task_visibility'], task_visibility)
        # Preserve the other task fields in the new history row.
        task_keys = ('task_id', 'task_name', 'status', 'task_visibility',
                     'overview', 'due_date', 'to_dos', 'assignees')
        snapshot = {key: current[key] for key in task_keys}
        # Save visibility and assignment changes.
        snapshot['task_visibility'] = task_visibility
        snapshot['assignees'] = [user_id for user_id in current['assignees'] if user_id not in removed]
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_change_task_assignees(request: Request):
    """Validate additions and removals against current assignments, then save one snapshot."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    add, remove = args.get('add'), args.get('remove')
    if not isinstance(add, list):
        raise HTTPException(422, detail='add must be a supported integer array.')
    for assignee_id in add:
        validate_id(assignee_id, 'add entry')
    if not isinstance(remove, list):
        raise HTTPException(422, detail='remove must be a supported integer array.')
    for assignee_id in remove:
        validate_id(assignee_id, 'remove entry')

    # Deduplicate IDs while preserving the submitted order.
    add, remove = list(dict.fromkeys(add)), list(dict.fromkeys(remove))
    # Reject requests with no changes or conflicting additions and removals.
    if not add and not remove:
        raise HTTPException(422, detail='At least one assignment change is required.')
    if set(add) & set(remove):
        raise HTTPException(422, detail='add and remove must not overlap.')

    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Check that the task belongs to the org and get its current snapshot.
        current = await require_task(connection, org_id, task_id)
        # Reject additions already assigned and removals that are not assigned.
        current_assignees = set(current['assignees'])
        for assignee_id in add:
            if assignee_id in current_assignees:
                raise HTTPException(409, detail='Assignee is already assigned to this task.')
        for assignee_id in remove:
            if assignee_id not in current_assignees:
                raise HTTPException(409, detail='Assignee is not assigned to this task.')

        # New assignees must be members allowed to see this task.
        new_assignees = await validate_assignees(connection, org_id, add, current['task_visibility'])
        # Preserve the other task fields in the new history row.
        task_keys = ('task_id', 'task_name', 'status', 'task_visibility',
                     'overview', 'due_date', 'to_dos', 'assignees')
        snapshot = {key: current[key] for key in task_keys}
        # Save all assignment changes in one history row.
        snapshot['assignees'] = new_assignees + [
            user_id for user_id in current['assignees'] if user_id not in remove
            ]
        await insert_manual_snapshot(connection, user_id, snapshot)
    return Response(status_code=204)


async def handle_delete_task(request: Request):
    """Delete a task and its history."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    task_id = validate_id(args.get('task_id'), 'task_id')
    
    async with request.app.state.pool.connection() as connection:
        # Only one change related to each org at a time.
        await lock_organization(connection, org_id)
        # The caller must be an exec.
        await validate_executive(connection, org_id, user_id)
        # Check that the task belongs to the org before deleting it.
        await require_task(connection, org_id, task_id)
        await delete_task(connection, task_id)
    return Response(status_code=204)
