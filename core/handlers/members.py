"""Change organization membership and record assignment effects."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.db.members import insert_member, update_member_role
from utils.db.organizations import get_organization, lock_organization
from utils.db.tasks import insert_manual_snapshot
from utils.db.users import lock_user_account
from utils.information.members import (PRESIDENT, remove_membership, validate_member, validate_president,
                                       validate_president_departure, validate_role_change)
from utils.information.tasks import remove_user_assignments
from utils.search.indexing import embed_index_task_history


async def handle_add_member(request: Request):
    """Join with the current default role without replacing an existing membership."""
    parsed = await validate_api_request(request)
    user_id = parsed['user_id']
    org_id = validate_id(parsed['args'].get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        if not await lock_user_account(connection, user_id):
            raise HTTPException(422, detail='Requested item is unavailable.')
        await lock_organization(connection, org_id)
        if await get_organization(connection, org_id) is None:
            raise HTTPException(422, detail='Organization does not exist')
        if not await insert_member(connection, org_id, user_id):
            raise HTTPException(409, detail='Already a member of this organization')
    return Response(status_code=204)


async def handle_preview_member_role(request: Request):
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    member_id = validate_id(args.get('member_user_id'), 'member_user_id')
    role_id = validate_id(args.get('role_id'), 'role_id')
    async with request.app.state.pool.connection() as connection:
        await validate_role_change(connection, org_id, user_id, member_id, role_id)
        changes = await remove_user_assignments(connection, org_id, member_id, role_id)
    return dict(removed_assignment=[
        dict(task_id=task['task_id'], task_name=task['task_name'],
             task_status=task['status'], task_visibility=task['task_visibility'])
        for task in changes
    ])


async def handle_change_member_role(request: Request):
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    member_id = validate_id(args.get('member_user_id'), 'member_user_id')
    role_id = validate_id(args.get('role_id'), 'role_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        await validate_role_change(connection, org_id, user_id, member_id, role_id)
        changes = await remove_user_assignments(connection, org_id, member_id, role_id)
        await update_member_role(connection, org_id, member_id, role_id)
        history_ids = [await insert_manual_snapshot(connection, task['task_id'], user_id, task) for task in changes]
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)


async def handle_remove_member(request: Request):
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    member_id = validate_id(args.get('member_user_id'), 'member_user_id')
    if member_id == user_id:
        raise HTTPException(422, detail='Use leave organization to remove yourself.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        await validate_president(connection, org_id, user_id)
        target = await validate_member(connection, org_id, member_id)
        if target['role_id'] == PRESIDENT:
            raise HTTPException(422, detail='A President can only leave or change their own role.')
        changes = await remove_membership(connection, org_id, member_id)
        history_ids = [await insert_manual_snapshot(connection, task['task_id'], user_id, task) for task in changes]
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)


async def handle_leave_organization(request: Request):
    parsed = await validate_api_request(request)
    user_id = parsed['user_id']
    org_id = validate_id(parsed['args'].get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        member = await validate_member(connection, org_id, user_id)
        await validate_president_departure(connection, org_id, member)
        changes = await remove_membership(connection, org_id, user_id)
        history_ids = [await insert_manual_snapshot(connection, task['task_id'], user_id, task) for task in changes]
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)
