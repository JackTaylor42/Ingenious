"""Delete accounts atomically after leadership checks and assignment cleanup."""

from fastapi import HTTPException, Request
from starlette.responses import Response
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from handlers.chat import lock_user, release_user
from utils.verify.verify import parse_api_request
from utils.db.organizations import list_user_led_organizations, lock_organization
from utils.db.members import list_user_memberships, list_member_positions
from utils.db.tasks import insert_snapshot
from utils.db.users import delete_user
from utils.information.members import remove_membership


async def handle_delete_user(request: Request):
    """Reject leadership, coordinate the user guard, and delete all account effects atomically."""
    try:
        parsed = await parse_api_request(request, 'users/delete')
        user_id, request_id = parsed['user_id'], request.state.request_id
        guards = request.app.state.guards
        if not lock_user(guards, user_id, request_id):
            raise HTTPException(409, detail='A request is already active for this user.')
        try:
            async with request.app.state.pool.connection() as connection:
                if await list_user_led_organizations(connection, user_id):
                    raise HTTPException(409, detail='Transfer leadership of every organization you lead before deleting your account.')
                memberships = await list_user_memberships(connection, user_id)
                # Every multi-organization deletion takes locks in the same order.
                memberships.sort(key=lambda row: row['org_id'])
                for membership in memberships:
                    await lock_organization(connection, membership['org_id'])
                # Leadership may have changed while waiting for the organization locks.
                for membership in memberships:
                    positions_by_user_id = {row['user_id']: row['position'] for row in
                                            await list_member_positions(connection, membership['org_id'], [user_id])}
                    actor_position = positions_by_user_id.get(user_id)
                    if actor_position == 'Leader':
                        raise HTTPException(409, detail='Transfer leadership of every organization you lead before deleting your account.')
                for membership in memberships:
                    changes = await remove_membership(connection, membership['org_id'], user_id)
                    for change in changes:
                        await insert_snapshot(connection, change['task_id'], user_id, change['snapshot'])
                await delete_user(connection, user_id)
        finally:
            release_user(guards, user_id, request_id)
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None
