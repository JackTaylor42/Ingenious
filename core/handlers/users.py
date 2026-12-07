"""Delete accounts atomically after leadership checks and assignment cleanup."""

import asyncio
import hashlib
import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from fastapi import HTTPException, Request
from starlette.responses import Response
from psycopg.errors import ForeignKeyViolation
from utils.common.credential import validate_api_request, hash_password, verify_password
from utils.common.verify import parse_request_envelope, parse_account_args, validate_login_fields
from utils.information.members import Role, remove_membership, require_member_roles
from utils.db.sessions import load_session, upsert_session, delete_session
from utils.db.organizations import list_user_led_organizations, list_user_organizations, lock_organization
from utils.db.tasks import insert_manual_snapshot
from utils.db.users import insert_user, load_user_password, delete_user
from utils.search.indexing import embed_index_task_history


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def handle_create_user(request: Request):
    """Create an account with user name and password."""
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)
    args = await parse_account_args(request)
    # Check username/password and log request.
    validate_login_fields(args)
    if not isinstance(args.get('first_name'), str) or not isinstance(args.get('last_name'), str):
        raise HTTPException(422, detail='first_name and last_name must be strings.')
    logger.info('API request accepted. request_id=%s operation=%s request_ts=%s',
                request.state.request_id, 'users/create', request_ts.isoformat())

    # Hash the password. scrypt is slow and blocking so worked on a separate thread. 
    password_hash = await asyncio.to_thread(hash_password, args['password'])
    # Insert new user and check if it already exists.
    async with request.app.state.pool.connection() as connection:
        user_id = await insert_user(connection, args['user_name'].lower(), args['first_name'].lower(),
                                    args['last_name'].lower(), password_hash, datetime.now(UTC))
    if user_id is None:
        raise HTTPException(409, detail='Username already exists.')
    return {'user_id': user_id}


async def handle_login_user(request: Request):
    """Replace only the authenticated account's ticket after password verification."""
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)
    args = await parse_account_args(request)
    # Check username/password and log request.
    validate_login_fields(args)
    logger.info('API request accepted. request_id=%s operation=%s request_ts=%s',
                request.state.request_id, 'users/login', request_ts.isoformat())

    # Get ID and password hash and check agains login args.
    async with request.app.state.pool.connection() as connection:
        user = await load_user_password(connection, args['user_name'].lower())
    if user is None or not await asyncio.to_thread(verify_password, args['password'], user['password_hash']):
        raise HTTPException(401, detail='Invalid login credentials.')

    # Get a 1 hour login session ticket and store the ticket hash.
    ticket = secrets.token_urlsafe(32)
    ticket_hash = hashlib.sha256(ticket.encode('utf-8')).hexdigest()
    start_time = datetime.now(UTC)
    end_time = start_time + timedelta(hours=1)
    try:
        async with request.app.state.pool.connection() as connection:
            await upsert_session(connection, user['user_id'], ticket_hash, start_time, end_time)
    # Check if user_id actually exists.
    except ForeignKeyViolation as error:
        if error.diag.constraint_name != 'sessions_user_id_fkey':
            raise
        raise HTTPException(401, detail='Invalid login credentials.') from None
    # Return the ticket to the frontend.
    return dict(user_id=user['user_id'], ticket=ticket, end_time=end_time)


async def handle_logout_user(request: Request):
    """Commit matching-ticket deletion before reporting an expired session."""
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)
    parsed = await parse_request_envelope(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Check args format. It should be emtpy.
    if args:
        raise HTTPException(422, detail='Logout args must be empty.')
    
    # Check header to see if the user sends a ticket.
    authorization = request.headers.get('Authorization', '').split()
    if len(authorization) != 2 or authorization[0].lower() != 'bearer':
        raise HTTPException(401, detail='User is already logged out.')

    # Check the ticket. If there's no session with the ticket, then user's already logged out.
    ticket_hash = hashlib.sha256(authorization[1].encode('utf-8')).hexdigest()
    expired = False
    async with request.app.state.pool.connection() as connection:
        session = await load_session(connection, user_id)
        if session is None:
            raise HTTPException(401, detail='User is already logged out.')
        # If ticket if wrong, then we should not proceed
        # This means someone else may be trying to logout the user.
        if session['ticket'] != ticket_hash:
            raise HTTPException(401, detail='Session ticket is incorrect or replaced.')
        # Delete the session if the ticket matches.
        await delete_session(connection, user_id)
        expired = session['end_time'] <= datetime.now(UTC)
    # A session is seen as logged out if the ticket is expired. Raise and delete the expired row.
    if expired:
        raise HTTPException(401, detail='User is already logged out.')
    logger.info('API request accepted. request_id=%s operation=%s user_id=%s request_ts=%s',
                request.state.request_id, 'users/logout', user_id, request_ts.isoformat(),
                extra=dict(operation='users/logout', request_id=request.state.request_id,
                           user_id=user_id, request_ts=request_ts))
    return Response(status_code=204)


async def handle_delete_user(request: Request):
    """Delete an account and index assignment-cleanup snapshots that remain in organizations."""
    parsed = await validate_api_request(request)
    user_id = parsed['user_id']

    history_ids = []
    async with request.app.state.pool.connection() as connection:
        # Reject if there are organizations led by the user.
        if await list_user_led_organizations(connection, user_id):
            raise HTTPException(409, detail='Transfer leadership of every organization you lead before deleting your account.')
        memberships = await list_user_organizations(connection, user_id)
        # Every request takes org locks in the same order to prevent two requests locking each other's next org.
        memberships.sort(key=lambda row: row['org_id'])
        for membership in memberships:
            await lock_organization(connection, membership['org_id'])
        # Leadership may have changed while waiting for the organization locks.
        # Preserve the previous check to prevent locking all orgs too often.
        for membership in memberships:
            role, _ = (await require_member_roles(
                connection, membership['org_id'], [user_id], [Role.Leader]))[user_id]
            if role == Role.Leader:
                raise HTTPException(409, detail='Transfer leadership of every organization you lead before deleting your account.')
        # Remove each org's membership and assigned task.
        for membership in memberships:
            changes = await remove_membership(connection, membership['org_id'], user_id)
            for snapshot in changes:
                history_ids.append(await insert_manual_snapshot(connection, snapshot['task_id'], user_id, snapshot))
        # Delete the user.
        await delete_user(connection, user_id)
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)
