"""Apply organization membership and leadership rules in caller-owned action transactions."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from utils.verify.verify import parse_api_request
from utils.db.organizations import lock_organization, get_organization, update_organization_leader
from utils.db.members import list_member_positions, insert_membership, update_member_role
from utils.db.tasks import load_organization_tasks, insert_snapshot
from utils.information.tasks import remove_user_assignments
from utils.information.members import remove_membership


async def handle_add_member(request: Request):
    """Join an existing organization as the acting user without overwriting membership."""
    try:
        parsed = await parse_api_request(request, 'organizations/add-member')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            if await get_organization(connection, org_id) is None:
                raise HTTPException(422, detail='Organization does not exist')
            if not await insert_membership(connection, org_id, user_id, 'Member'):
                raise HTTPException(409, detail='Already a member of this organization')
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_preview_member_role(request: Request):
    """Preview restricted assignment removals for a Leader-approved role change."""
    try:
        parsed = await parse_api_request(request, 'organizations/member-role-preview')
        user_id, args = parsed['user_id'], parsed['args']
        org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        if type(member_user_id) is not int or not -(2 ** 31) <= member_user_id < 2 ** 31:
            raise HTTPException(422, detail='member_user_id must be a supported integer.')
        if position not in ('Member', 'Executive'):
            raise HTTPException(422, detail='position must be Member or Executive.')
        async with request.app.state.pool.connection() as connection:
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id, member_user_id])}
            actor_position, target_position = positions_by_user_id.get(user_id), positions_by_user_id.get(member_user_id)
            if actor_position != 'Leader':
                raise HTTPException(422, detail='Leader authority is required.')
            if target_position is None or target_position == 'Leader' or member_user_id == user_id:
                raise HTTPException(422, detail='Choose another non-Leader member.')
            if target_position == position:
                raise HTTPException(409, detail='Member already has the submitted role.')
            tasks = await load_organization_tasks(connection, org_id, assignee_id=member_user_id,
                                                   task_visibility='executives') if position == 'Member' else []
            removed_assignment = [dict(task_id=task['task_id'], task_name=task['task_name'],
                                       task_status=task['status'], task_visibility=task['task_visibility']) for task in tasks]
        return dict(removed_assignment=removed_assignment)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_change_member_role(request: Request):
    """Change another member's role and save demotion cleanup in one transaction."""
    try:
        parsed = await parse_api_request(request, 'organizations/member-role')
        user_id, args = parsed['user_id'], parsed['args']
        org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        if type(member_user_id) is not int or not -(2 ** 31) <= member_user_id < 2 ** 31:
            raise HTTPException(422, detail='member_user_id must be a supported integer.')
        if position not in ('Member', 'Executive'):
            raise HTTPException(422, detail='position must be Member or Executive.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id, member_user_id])}
            actor_position, target_position = positions_by_user_id.get(user_id), positions_by_user_id.get(member_user_id)
            if actor_position != 'Leader':
                raise HTTPException(422, detail='Leader authority is required.')
            if target_position is None or target_position == 'Leader' or member_user_id == user_id:
                raise HTTPException(422, detail='Choose another non-Leader member.')
            if target_position == position:
                raise HTTPException(409, detail='Member already has the submitted role.')
            if position == 'Member':
                changes = await remove_user_assignments(connection, org_id, member_user_id, 'executives')
                for change in changes:
                    await insert_snapshot(connection, change['task_id'], user_id, change['snapshot'])
            await update_member_role(connection, org_id, member_user_id, position)
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_transfer_leadership(request: Request):
    """Promote the recipient if needed and transfer leadership atomically."""
    try:
        parsed = await parse_api_request(request, 'organizations/transfer-leadership')
        user_id, args = parsed['user_id'], parsed['args']
        org_id, new_leader_user_id = args.get('org_id'), args.get('new_leader_user_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        if type(new_leader_user_id) is not int or not -(2 ** 31) <= new_leader_user_id < 2 ** 31:
            raise HTTPException(422, detail='new_leader_user_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id, new_leader_user_id])}
            actor_position, target_position = positions_by_user_id.get(user_id), positions_by_user_id.get(new_leader_user_id)
            if actor_position != 'Leader':
                raise HTTPException(422, detail='Leader authority is required.')
            if target_position is None:
                raise HTTPException(422, detail='New Leader must be a member of this organization.')
            if new_leader_user_id == user_id:
                raise HTTPException(409, detail='You already lead this organization.')
            if target_position == 'Member':
                await update_member_role(connection, org_id, new_leader_user_id, 'Executive')
            await update_organization_leader(connection, org_id, new_leader_user_id)
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_remove_member(request: Request):
    """Remove an ordinary member and record assignment cleanup with actor attribution."""
    try:
        parsed = await parse_api_request(request, 'organizations/remove-member')
        user_id, args = parsed['user_id'], parsed['args']
        org_id, member_user_id = args.get('org_id'), args.get('member_user_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        if type(member_user_id) is not int or not -(2 ** 31) <= member_user_id < 2 ** 31:
            raise HTTPException(422, detail='member_user_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id, member_user_id])}
            actor_position, target_position = positions_by_user_id.get(user_id), positions_by_user_id.get(member_user_id)
            if actor_position not in ('Executive', 'Leader'):
                raise HTTPException(422, detail='Executive or Leader authority is required.')
            if target_position is None or target_position == 'Leader':
                raise HTTPException(422, detail='Choose a non-Leader member.')
            if target_position == 'Executive':
                raise HTTPException(409, detail='Demote the Executive to Member before removal.')
            changes = await remove_membership(connection, org_id, member_user_id)
            for change in changes:
                await insert_snapshot(connection, change['task_id'], user_id, change['snapshot'])
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_leave_organization(request: Request):
    """Remove the caller's non-Leader membership and current assignments atomically."""
    try:
        parsed = await parse_api_request(request, 'organizations/leave')
        user_id, args = parsed['user_id'], parsed['args']
        org_id = args.get('org_id')
        if type(org_id) is not int or not -(2 ** 31) <= org_id < 2 ** 31:
            raise HTTPException(422, detail='org_id must be a supported integer.')
        async with request.app.state.pool.connection() as connection:
            await lock_organization(connection, org_id)
            positions_by_user_id = {row['user_id']: row['position'] for row in
                                    await list_member_positions(connection, org_id, [user_id])}
            actor_position = positions_by_user_id.get(user_id)
            if actor_position is None:
                raise HTTPException(422, detail='Organization membership is required.')
            if actor_position == 'Leader':
                raise HTTPException(409, detail='Transfer leadership before leaving this organization.')
            changes = await remove_membership(connection, org_id, user_id)
            for change in changes:
                await insert_snapshot(connection, change['task_id'], user_id, change['snapshot'])
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None
