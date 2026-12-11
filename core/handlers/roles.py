"""Expose the organization role catalog and President-only changes."""

from contextlib import ExitStack
from fastapi import HTTPException, Request
from psycopg.errors import UniqueViolation
from starlette.responses import JSONResponse, Response
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.db.meetings import load_organization_meetings
from utils.db.members import delete_role, insert_role, list_organization_roles, replace_member_roles, update_role
from utils.db.organizations import get_organization, lock_organization, update_default_role
from utils.db.tasks import insert_manual_snapshot, load_organization_tasks, load_task_detail
from utils.information.meetings import change_meeting_visibility
from utils.information.members import PRESIDENT, validate_member, validate_president
from utils.information.tasks import prepare_task_visibility
from utils.search.indexing import embed_index_task_history


def role_fields(args):
    fields = {}
    if 'role_name' in args:
        name = args['role_name']
        if not isinstance(name, str) or not 1 <= len(name.strip().lower()) <= 20:
            raise HTTPException(422, detail='role_name must contain 1–20 characters.')
        fields['role_name'] = name.strip().lower()
    for field in ('can_edit_meeting', 'can_edit_task'):
        if field in args:
            if type(args[field]) is not bool:
                raise HTTPException(422, detail=f'{field} must be a boolean.')
            fields[field] = args[field]
    return fields


async def get_org_role_list(request: Request):
    """Return the organization's role catalog and default role to any current member."""
    parsed = await validate_api_request(request)
    org_id = validate_id(parsed['args'].get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        # A role deletion can change both values, so read them under the same lock.
        await lock_organization(connection, org_id)
        await validate_member(connection, org_id, parsed['user_id'])
        organization = await get_organization(connection, org_id)
        roles = await list_organization_roles(connection, org_id)
    return dict(roles=roles, default_role_id=organization['default_role_id'])


async def handle_create_role(request: Request):
    parsed = await validate_api_request(request)
    args = parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    fields = role_fields(args)
    if len(fields) != 3:
        raise HTTPException(422, detail='Role name and both edit permissions are required.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        await validate_president(connection, org_id, parsed['user_id'])
        try:
            role_id = await insert_role(connection, org_id, **fields)
        except UniqueViolation:
            raise HTTPException(409, detail='Role name already exists.') from None
    return JSONResponse(dict(role_id=role_id), status_code=201)


async def handle_update_role(request: Request):
    parsed = await validate_api_request(request)
    args = parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    role_id = validate_id(args.get('role_id'), 'role_id')
    fields = role_fields(args)
    if not fields:
        raise HTTPException(422, detail='Specify a role name or edit permission.')
    if role_id == PRESIDENT and fields.keys() - {'role_name'}:
        raise HTTPException(422, detail='Only the President role name can change.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        await validate_president(connection, org_id, parsed['user_id'])
        current = next((role for role in await list_organization_roles(connection, org_id)
                        if role['role_id'] == role_id), None)
        if current is None:
            raise HTTPException(422, detail='Role is unavailable in this organization.')
        updated = current | fields
        if updated == current:
            raise HTTPException(409, detail='Role is unchanged.')
        try:
            await update_role(connection, org_id, **updated)
        except UniqueViolation:
            raise HTTPException(409, detail='Role name already exists.') from None
    return Response(status_code=204)


async def handle_set_default_role(request: Request):
    """Set the role that future self-joins receive without changing existing memberships."""
    parsed = await validate_api_request(request)
    args = parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    role_id = validate_id(args.get('role_id'), 'role_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        await validate_president(connection, org_id, parsed['user_id'])
        if role_id not in {role['role_id'] for role in await list_organization_roles(connection, org_id)}:
            raise HTTPException(422, detail='Role is unavailable in this organization.')
        if not await update_default_role(connection, org_id, role_id):
            raise HTTPException(409, detail='Default role is unchanged.')
    return Response(status_code=204)


async def handle_delete_role(request: Request):
    """Replace a role in memberships, current visibility, and the join default before deleting it."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    role_id = validate_id(args.get('role_id'), 'role_id')
    replacement_id = validate_id(args.get('replacement_role_id'), 'replacement_role_id')
    if role_id == PRESIDENT or replacement_id == role_id:
        raise HTTPException(422, detail='Choose a non-President role and a different replacement role.')

    history_ids = []
    pool = request.app.state.pool
    with ExitStack() as claims:
        async with pool.connection() as connection:
            await lock_organization(connection, org_id)
            await validate_president(connection, org_id, user_id)
            roles = {role['role_id'] for role in await list_organization_roles(connection, org_id)}
            if not roles.issuperset((role_id, replacement_id)):
                raise HTTPException(422, detail='Role is unavailable in this organization.')
            meetings = await load_organization_meetings(connection, org_id, role_id)
            for meeting in meetings:
                visibility = sorted({replacement_id if value == role_id else value
                                     for value in meeting['meeting_visibility']})
                await change_meeting_visibility(connection, request, claims, meeting, visibility)
            moved = await replace_member_roles(connection, org_id, role_id, replacement_id)
            tasks = await load_organization_tasks(connection, org_id, replaced_role_id=role_id, moved_assignee_ids=moved)
            for task in tasks:
                current = await load_task_detail(connection, task['task_id'])
                old_visibility = current['task_visibility']
                visibility = (sorted({replacement_id if value == role_id else value for value in old_visibility})
                              if old_visibility is not None else None)
                snapshot, removed = await prepare_task_visibility(connection, org_id, current, visibility)
                if visibility != old_visibility or removed:
                    history_ids.append(await insert_manual_snapshot(connection, task['task_id'], user_id, snapshot))
            organization = await get_organization(connection, org_id)
            if organization['default_role_id'] == role_id:
                await update_default_role(connection, org_id, replacement_id)
            await delete_role(connection, org_id, role_id)
    if history_ids:
        await embed_index_task_history(pool, request.app.state.search, history_ids)
    return Response(status_code=204)
