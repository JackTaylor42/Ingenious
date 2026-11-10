"""Delete accounts atomically after leadership checks and assignment cleanup."""

import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from fastapi import HTTPException, Request
from starlette.responses import Response
from psycopg import OperationalError
from psycopg.errors import ForeignKeyViolation
from psycopg_pool import PoolTimeout
from handlers.chat import lock_user, release_user
from utils.verify.verify import parse_api_request
from utils.verify.passwords import hash_password, verify_password
from utils.db.sessions import upsert_session
from utils.db.organizations import list_user_led_organizations, lock_organization
from utils.db.members import list_user_memberships, list_member_positions
from utils.db.tasks import insert_snapshot
from utils.db.users import insert_user, load_user_login, delete_user
from utils.information.members import remove_membership


async def handle_create_user(request: Request):
    """Create an account without admitting a session or granting memberships."""
    try:
        parsed = await parse_api_request(request, 'users/create')
        args = parsed['args']
        if not isinstance(args.get('first_name'), str) or not isinstance(args.get('last_name'), str):
            raise HTTPException(422, detail='first_name and last_name must be strings.')
        password_hash = await asyncio.to_thread(hash_password, args['password'])
        async with request.app.state.pool.connection() as connection:
            user_id = await insert_user(connection, args['user_name'].lower(), args['first_name'].lower(),
                                        args['last_name'].lower(), password_hash, datetime.now(UTC))
        if user_id is None:
            raise HTTPException(409, detail='Username already exists.')
        return {'user_id': user_id}
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_login_user(request: Request):
    """Replace only the authenticated account's ticket after password verification."""
    try:
        parsed = await parse_api_request(request, 'users/login')
        args = parsed['args']
        async with request.app.state.pool.connection() as connection:
            user = await load_user_login(connection, args['user_name'].lower())
        if user is None or not await asyncio.to_thread(verify_password, args['password'], user['password_hash']):
            raise HTTPException(401, detail='Invalid login credentials.')
        ticket = secrets.token_urlsafe(32)
        ticket_hash = hashlib.sha256(ticket.encode('utf-8')).hexdigest()
        start_time = datetime.now(UTC)
        end_time = start_time + timedelta(hours=1)
        try:
            async with request.app.state.pool.connection() as connection:
                await upsert_session(connection, user['user_id'], ticket_hash, start_time, end_time)
        except ForeignKeyViolation as error:
            if error.diag.constraint_name != 'sessions_user_id_fkey':
                raise
            raise HTTPException(401, detail='Invalid login credentials.') from None
        return dict(user_id=user['user_id'], ticket=ticket, end_time=end_time)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


async def handle_logout_user(request: Request):
    """Return after the parser has committed matching-ticket logout."""
    try:
        await parse_api_request(request, 'users/logout')
        return Response(status_code=204)
    except (PoolTimeout, OperationalError) as error:
        if error.sqlstate is not None and not error.sqlstate.startswith('08'):
            raise
        raise HTTPException(503, detail='Database is unavailable.') from None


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
