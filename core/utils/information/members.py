"""Coordinate membership deletion and return assignment changes for caller persistence."""

from enum import IntEnum
from fastapi import HTTPException
from utils.db.members import delete_member, list_organization_members


class Role(IntEnum):
    Member = 1
    Executive = 2
    Leader = 3


async def load_organization_member_roles(connection, org_id, user_ids):
    """Load all members' ID and their roles in a given organization in {ID: position} format."""
    return {row['user_id']: row['position'] for row in
            await list_organization_members(connection, org_id, user_ids)}


async def require_member_roles(connection, org_id, user_ids, required_roles) -> dict[int, tuple[Role | None, bool]]:
    """Return actual roles and whether each user meets requested role."""
    thresholds = {}
    # Keep the strictest access if the same user appears multiple times.
    for user_id, role in zip(user_ids, required_roles, strict=True):
        thresholds[user_id] = max(thresholds.get(user_id, Role.Member), Role(role))
    roles = await load_organization_member_roles(connection, org_id, list(thresholds))
    result = {}
    # return a dict of {user_id: (role, is_valid)}
    for user_id, threshold in thresholds.items():
        role = Role[roles[user_id]] if user_id in roles else None
        result[user_id] = (role, role is not None and role >= threshold)
    return result


async def validate_member(connection, org_id, user_id, detail='Requested item is unavailable.'):
    """Require current organization membership and return the user's role."""
    role, valid = (await require_member_roles(connection, org_id, [user_id], [Role.Member]))[user_id]
    if not valid:
        raise HTTPException(422, detail=detail)
    return role


async def validate_executive(connection, org_id, user_id):
    """Require Executive or Leader authority and return the user's role."""
    role, valid = (await require_member_roles(connection, org_id, [user_id], [Role.Executive]))[user_id]
    if not valid:
        raise HTTPException(422, detail='Requested item is unavailable.' if role is None
                            else 'Executive or Leader authority is required.')
    return role


async def validate_leader(connection, org_id, user_id):
    """Require organization leadership and return the user's role."""
    role, valid = (await require_member_roles(connection, org_id, [user_id], [Role.Leader]))[user_id]
    if not valid:
        raise HTTPException(422, detail='Leader authority is required.')
    return role


def can_view(position, visibility):
    """Returns is a position can have a certain level of visibility."""
    return position is not None and (visibility == 'all' or position >= Role.Executive)


async def remove_membership(connection, org_id, member_user_id):
    """Return all related snapshots after assignment removals and delete membership."""
    # Prevent circular importation.
    from utils.information.tasks import remove_user_assignments

    changes = await remove_user_assignments(connection, org_id, member_user_id, 'all')
    await delete_member(connection, org_id, member_user_id)
    return changes
