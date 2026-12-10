"""Apply organization role, membership, and visibility rules."""

from fastapi import HTTPException
from utils.common.verify import validate_id
from utils.db.members import delete_member, has_other_president, list_organization_members, list_organization_roles


PRESIDENT = 1
GUEST = 2


async def validate_member(connection, org_id, user_id, detail='Requested item is unavailable.'):
    """Require current membership and return the member's role data."""
    members = await list_organization_members(connection, org_id, [user_id])
    if not members:
        raise HTTPException(422, detail=detail)
    return members[0]


async def validate_president(connection, org_id, user_id):
    member = await validate_member(connection, org_id, user_id)
    if member['role_id'] != PRESIDENT:
        raise HTTPException(422, detail='President authority is required.')
    return member


def require_edit(member, field):
    if not member[field]:
        raise HTTPException(422, detail='Edit permission is required.')


def can_view(role_id, visibility):
    """Visibility always requires membership, including when it is unrestricted."""
    return role_id is not None and (role_id == PRESIDENT or visibility is None or role_id in visibility)


def parse_visibility(args, field):
    if field not in args:
        raise HTTPException(422, detail=f'{field} is required.')
    visibility = args[field]
    if visibility is None:
        return None
    if not isinstance(visibility, list) or not visibility:
        raise HTTPException(422, detail=f'{field} must be null or a nonempty role ID list.')
    return sorted({validate_id(role_id, 'role_id') for role_id in visibility})


async def validate_visibility(connection, org_id, member, visibility):
    if visibility is None:
        return
    available = {role['role_id'] for role in await list_organization_roles(connection, org_id)}
    if member['role_id'] not in visibility or not available.issuperset(visibility):
        raise HTTPException(422, detail='Visibility must contain your role and only roles in this organization.')


async def validate_president_departure(connection, org_id, member):
    if member['role_id'] == PRESIDENT and not await has_other_president(connection, org_id, member['user_id']):
        raise HTTPException(409, detail='Appoint another President before leaving this role or organization.')


async def validate_role_change(connection, org_id, actor_id, member_id, role_id):
    await validate_president(connection, org_id, actor_id)
    target = await validate_member(connection, org_id, member_id)
    if role_id not in {row['role_id'] for row in await list_organization_roles(connection, org_id)}:
        raise HTTPException(422, detail='Role is unavailable in this organization.')
    if target['role_id'] == role_id:
        raise HTTPException(409, detail='Member already has the submitted role.')
    if target['role_id'] == PRESIDENT:
        if actor_id != member_id:
            raise HTTPException(422, detail='Only a President can change their own President role.')
        await validate_president_departure(connection, org_id, target)


async def remove_membership(connection, org_id, member_user_id):
    """Return current assignment changes and remove membership."""
    from utils.information.tasks import remove_user_assignments

    changes = await remove_user_assignments(connection, org_id, member_user_id)
    await delete_member(connection, org_id, member_user_id)
    return changes
