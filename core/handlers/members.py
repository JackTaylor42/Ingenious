"""Apply organization membership and leadership rules in caller-owned action transactions."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.information.members import Role, remove_membership, validate_member, validate_executive, validate_leader
from utils.db.organizations import lock_organization, get_organization, update_organization_leader
from utils.db.members import insert_member, update_member_role
from utils.db.tasks import load_organization_tasks, insert_manual_snapshot
from utils.information.tasks import remove_user_assignments
from utils.search.indexing import embed_index_task_history


async def handle_add_member(request: Request):
    """Join an existing organization as the acting user without overwriting membership."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        await lock_organization(connection, org_id)
        if await get_organization(connection, org_id) is None:
            raise HTTPException(422, detail='Organization does not exist')
        if not await insert_member(connection, org_id, user_id):
            raise HTTPException(409, detail='Already a member of this organization')
    return Response(status_code=204)


async def handle_preview_member_role(request: Request):
    """Preview sassignment removals for a role change."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    # Do not include leadership. That's another API and won't cause loosing assignment.
    if position not in ('Member', 'Executive'):
        raise HTTPException(422, detail='position must be Member or Executive.')
    
    async with request.app.state.pool.connection() as connection:
        # Caller must be a leader. Target must be a member.
        await validate_leader(connection, org_id, user_id)
        target_position = await validate_member(
            connection, org_id, member_user_id, detail='Choose another non-Leader member.')
        # Cannot change the position of the caller (leader) by oneself.
        if member_user_id == user_id:
            raise HTTPException(422, detail='Choose another non-Leader member.')
        if target_position == Role[position]:
            raise HTTPException(409, detail='Member already has the submitted role.')
        
        # Load tasks assigned to the target in current org with exec-only visibility if demoting the target.
        tasks = await load_organization_tasks(connection, org_id, assignee_id=member_user_id,
                                              task_visibility='executives') if position == 'Member' else []
        removed_assignment = [dict(task_id=task['task_id'], task_name=task['task_name'],
                                   task_status=task['status'], task_visibility=task['task_visibility']) for task in tasks]
    return dict(removed_assignment=removed_assignment)


async def handle_change_member_role(request: Request):
    """Change a member’s role and index resulting assignment-cleanup snapshots."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id, position = args.get('org_id'), args.get('member_user_id'), args.get('position')
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    # Do not include leadership. That's another API and won't cause loosing assignment.
    if position not in ('Member', 'Executive'):
        raise HTTPException(422, detail='position must be Member or Executive.')
    
    history_ids = []
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        await lock_organization(connection, org_id)
        # Caller must be a leader. Target must be a member.
        await validate_leader(connection, org_id, user_id)
        target_position = await validate_member(
            connection, org_id, member_user_id, detail='Choose another non-Leader member.')
        # Cannot change the position of the caller (leader) by oneself.
        if member_user_id == user_id:
            raise HTTPException(422, detail='Choose another non-Leader member.')
        if target_position == Role[position]:
            raise HTTPException(409, detail='Member already has the submitted role.')

        # Remove exec-only task assignment on demotion.
        if position == 'Member':
            # Get the changed snapshots and insert them.
            changes = await remove_user_assignments(connection, org_id, member_user_id, 'executives')
            for snapshot in changes:
                history_ids.append(await insert_manual_snapshot(connection, snapshot['task_id'], user_id, snapshot))
        # Changed the role.
        await update_member_role(connection, org_id, member_user_id, position)
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204) 


async def handle_transfer_leadership(request: Request):
    """Promote the recipient if needed and transfer leadership."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, new_leader_user_id = args.get('org_id'), args.get('new_leader_user_id')
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    validate_id(org_id, 'org_id')
    validate_id(new_leader_user_id, 'new_leader_user_id')

    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        await lock_organization(connection, org_id)
        # Caller must be a leader. Target must be a member.
        await validate_leader(connection, org_id, user_id)
        target_position = await validate_member(
            connection, org_id, new_leader_user_id, detail='New Leader must be a member of this organization.')
        # Cannot make the caller whose already leader a new leader
        if new_leader_user_id == user_id:
            raise HTTPException(409, detail='You already lead this organization.')

        # First promote to executive then make the leader.
        if target_position == Role.Member:
            await update_member_role(connection, org_id, new_leader_user_id, 'Executive')
        await update_organization_leader(connection, org_id, new_leader_user_id)
    return Response(status_code=204)


async def handle_remove_member(request: Request):
    """Remove a member and index resulting assignment-cleanup snapshots."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id, member_user_id = args.get('org_id'), args.get('member_user_id')
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    validate_id(org_id, 'org_id')
    validate_id(member_user_id, 'member_user_id')
    # Cannot remove oneself in this API.
    if member_user_id == user_id:
        raise HTTPException(422, detail='Use leave organization to remove yourself.')

    history_ids = []
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        await lock_organization(connection, org_id)
        # Caller must be executive and target must be member.
        await validate_executive(connection, org_id, user_id)
        target_position = await validate_member(
            connection, org_id, member_user_id, detail='Choose a non-Leader member.')
        if target_position == Role.Leader:
            raise HTTPException(422, detail='Choose a non-Leader member.')
        if target_position == Role.Executive:
            raise HTTPException(409, detail='Demote the Executive to Member before removal.')
        
        # Remove and return changes in assignment.
        changes = await remove_membership(connection, org_id, member_user_id)
        for snapshot in changes:
            history_ids.append(await insert_manual_snapshot(connection, snapshot['task_id'], user_id, snapshot))
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)


async def handle_leave_organization(request: Request):
    """Remove the caller’s membership and index resulting task snapshots."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')

    history_ids = []
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        await lock_organization(connection, org_id)
        # Caller must be a non-leader member.
        role = await validate_member(connection, org_id, user_id, detail='Organization membership is required.')
        if role == Role.Leader:
            raise HTTPException(409, detail='Transfer leadership before leaving this organization.')

        # Remove and return changes in assignment.
        changes = await remove_membership(connection, org_id, user_id)
        for snapshot in changes:
            history_ids.append(await insert_manual_snapshot(connection, snapshot['task_id'], user_id, snapshot))
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)
