"""Coordinate membership deletion and return assignment changes for caller persistence."""

from fastapi import HTTPException
from utils.db.members import delete_membership, list_organization_members
from utils.information.tasks import remove_user_assignments


async def load_member_roles(connection, org_id, user_ids):
    """Load all members and their roles in a given organization."""
    return {row['user_id']: row['position'] for row in
            await list_organization_members(connection, org_id, user_ids)}


def require_member_role(roles, user_id, allowed_roles=None, detail=None):
    """Check if a user's role is superior or equal to allowed roles."""
    position = roles.get(user_id)
    if position is None:
        raise HTTPException(422, detail=detail or 'Requested item is unavailable.')
    # No allowed_roles field means no restriction.
    if allowed_roles is not None and position not in allowed_roles:
        raise HTTPException(422, detail=detail or 'Executive or Leader authority is required.')
    return position


def can_view(position, visibility):
    """Returns is a position can have a certain level of visibility."""
    return visibility == 'all' or position in ('Executive', 'Leader')


async def remove_membership(connection, org_id, member_user_id):
    """Return all related snapshots after assignment removals and delete membership."""
    changes = await remove_user_assignments(connection, org_id, member_user_id, 'all')
    await delete_membership(connection, org_id, member_user_id)
    return changes
