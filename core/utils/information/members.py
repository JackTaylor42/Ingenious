"""Coordinate membership deletion and return assignment changes for caller persistence."""

from enum import IntEnum
from utils.db.members import delete_membership, list_organization_members
from utils.information.tasks import remove_user_assignments


class Role(IntEnum):
    Member = 1
    Executive = 2
    Leader = 3


async def load_member_roles(connection, org_id, user_ids):
    """Load all members' ID and their roles in a given organization in {ID: position} format."""
    return {row['user_id']: row['position'] for row in
            await list_organization_members(connection, org_id, user_ids)}


async def require_member_roles(connection, org_id, user_ids, required_roles) -> dict[int, tuple[Role | None, bool]]:
    """Return actual roles and whether each user meets every requested minimum role."""
    thresholds = {}
    # The actor and target can be the same user; neither requirement may overwrite a stricter one.
    for user_id, role in zip(user_ids, required_roles, strict=True):
        thresholds[user_id] = max(thresholds.get(user_id, Role.Member), Role(role))
    roles = await load_member_roles(connection, org_id, list(thresholds))
    result = {}
    for user_id, threshold in thresholds.items():
        role = Role[roles[user_id]] if user_id in roles else None
        result[user_id] = (role, role is not None and role >= threshold)
    return result


# DEPRECATED: No allowed_roles field means no restriction.


def can_view(position, visibility):
    """Returns is a position can have a certain level of visibility."""
    return position is not None and (visibility == 'all' or position >= Role.Executive)


async def remove_membership(connection, org_id, member_user_id):
    """Return all related snapshots after assignment removals and delete membership."""
    changes = await remove_user_assignments(connection, org_id, member_user_id, 'all')
    await delete_membership(connection, org_id, member_user_id)
    return changes
