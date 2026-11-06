"""Coordinate membership deletion and return assignment changes for caller persistence."""

from utils.db.members import delete_membership
from utils.information.tasks import remove_user_assignments


async def remove_membership(connection, org_id, member_user_id):
    """Prepare all assignment removals, delete membership, and return snapshots for the caller."""
    changes = await remove_user_assignments(connection, org_id, member_user_id, 'all')
    await delete_membership(connection, org_id, member_user_id)
    return changes
