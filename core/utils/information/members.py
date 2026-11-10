"""Coordinate membership deletion and return assignment changes for caller persistence."""

from utils.db.members import delete_membership
from utils.information.tasks import remove_user_assignments


async def remove_membership(connection, org_id, member_user_id):
    """Return all related snapshots after assignment removals and delete membership."""
    changes = await remove_user_assignments(connection, org_id, member_user_id, 'all')
    await delete_membership(connection, org_id, member_user_id)
    return changes
