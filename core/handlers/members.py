"""Apply organization membership and leadership rules in caller-owned action transactions."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from utils.verify.verify import parse_api_request, validate_id
from utils.information import members as member_access
from utils.db.organizations import lock_organization, get_organization, update_organization_leader
from utils.db.members import insert_membership, update_member_role
from utils.db.tasks import load_organization_tasks, insert_manual_snapshot
from utils.information.tasks import remove_user_assignments
from utils.information.members import remove_membership


async def handle_add_member(request: Request):
    """Join an existing organization as the acting user without overwriting membership."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        if await get_organization(connection, org_id) is None:
            raise HTTPException(422, detail='Organization does not exist')
        if not await insert_membership(connection, org_id, user_id, 'Member'):
            raise HTTPException(409, detail='Already a member of this organization')
    return Response(status_code=204)


async def handle_preview_member_role(request: Request):
    """Preview restricted assignment removals for a Leader-approved role change."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    if position not in ('Member', 'Executive'):
        raise HTTPException(422, detail='position must be Member or Executive.')
    async with request.app.state.pool.connection() as connection:
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id, member_user_id], [member_access.Role.Leader, member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Leader authority is required.')
        target_position = positions_by_user_id[member_user_id][0]
        if target_position is None or target_position == member_access.Role.Leader or member_user_id == user_id:
            raise HTTPException(422, detail='Choose another non-Leader member.')
        if target_position == member_access.Role[position]:
            raise HTTPException(409, detail='Member already has the submitted role.')
        tasks = await load_organization_tasks(connection, org_id, assignee_id=member_user_id,
                                               task_visibility='executives') if position == 'Member' else []
        removed_assignment = [dict(task_id=task['task_id'], task_name=task['task_name'],
                                   task_status=task['status'], task_visibility=task['task_visibility']) for task in tasks]
    return dict(removed_assignment=removed_assignment)


async def handle_change_member_role(request: Request):
    """Change another member's role and save demotion cleanup in one transaction."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    if position not in ('Member', 'Executive'):
        raise HTTPException(422, detail='position must be Member or Executive.')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id, member_user_id], [member_access.Role.Leader, member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Leader authority is required.')
        target_position = positions_by_user_id[member_user_id][0]
        if target_position is None or target_position == member_access.Role.Leader or member_user_id == user_id:
            raise HTTPException(422, detail='Choose another non-Leader member.')
        if target_position == member_access.Role[position]:
            raise HTTPException(409, detail='Member already has the submitted role.')
        if position == 'Member':
            changes = await remove_user_assignments(connection, org_id, member_user_id, 'executives')
            for change in changes:
                await insert_manual_snapshot(connection, change['task_id'], user_id, change['snapshot'])
        await update_member_role(connection, org_id, member_user_id, position)
    return Response(status_code=204)


async def handle_transfer_leadership(request: Request):
    """Promote the recipient if needed and transfer leadership atomically."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, new_leader_user_id = args.get('org_id'), args.get('new_leader_user_id')
    validate_id(org_id, 'org_id')
    validate_id(new_leader_user_id, 'new_leader_user_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id, new_leader_user_id], [member_access.Role.Leader, member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Leader authority is required.')
        target_position = positions_by_user_id[new_leader_user_id][0]
        if target_position is None:
            raise HTTPException(422, detail='New Leader must be a member of this organization.')
        if new_leader_user_id == user_id:
            raise HTTPException(409, detail='You already lead this organization.')
        if target_position == member_access.Role.Member:
            await update_member_role(connection, org_id, new_leader_user_id, 'Executive')
        await update_organization_leader(connection, org_id, new_leader_user_id)
    return Response(status_code=204)


async def handle_remove_member(request: Request):
    """Remove an ordinary member and record assignment cleanup with actor attribution."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id = args.get('org_id'), args.get('member_user_id')
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id, member_user_id], [member_access.Role.Executive, member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Executive or Leader authority is required.')
        target_position = positions_by_user_id[member_user_id][0]
        if target_position is None or target_position == member_access.Role.Leader:
            raise HTTPException(422, detail='Choose a non-Leader member.')
        if target_position == member_access.Role.Executive:
            raise HTTPException(409, detail='Demote the Executive to Member before removal.')
        changes = await remove_membership(connection, org_id, member_user_id)
        for change in changes:
            await insert_manual_snapshot(connection, change['task_id'], user_id, change['snapshot'])
    return Response(status_code=204)


async def handle_leave_organization(request: Request):
    """Remove the caller's non-Leader membership and current assignments atomically."""
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        await lock_organization(connection, org_id)
        positions_by_user_id = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Member])
        actor_position, valid = positions_by_user_id[user_id]
        if not valid:
            raise HTTPException(422, detail='Organization membership is required.')
        if actor_position == member_access.Role.Leader:
            raise HTTPException(409, detail='Transfer leadership before leaving this organization.')
        changes = await remove_membership(connection, org_id, user_id)
        for change in changes:
            await insert_manual_snapshot(connection, change['task_id'], user_id, change['snapshot'])
    return Response(status_code=204)
