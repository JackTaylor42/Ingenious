"""Validate frontend envelopes and log safe request metadata without argument storage."""

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from fastapi import HTTPException, Request
from utils.db.sessions import load_session, check_session, refresh_session, delete_session


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def validate_session(pool, user_id, ticket, logout=False):
    """Commit admission or matching-ticket deletion before returning to domain work."""
    ticket_hash = hashlib.sha256(ticket.encode('utf-8')).hexdigest()
    explanation = None
    async with pool.connection() as connection:
        session = await load_session(connection, user_id, ticket_hash)
        if session is None:
            explanation = ('User is already logged out.' if logout and not await check_session(connection, user_id)
                           else 'Session ticket is incorrect or replaced.')
        else:
            authentication_time = datetime.now(UTC)
            expired = session['end_time'] <= authentication_time
            if expired or logout:
                await delete_session(connection, user_id, ticket_hash)
                if expired:
                    explanation = 'User is already logged out.' if logout else 'Session has expired.'
            else:
                await refresh_session(connection, user_id, ticket_hash, authentication_time + timedelta(hours=1))
    if explanation is not None:
        raise HTTPException(401, detail=explanation)


async def parse_api_request(request: Request, request_api_name: str) -> dict:
    """Validate the common envelope and session, then log metadata without arguments.

    request_api_name is a fixed backend operation name. The generated request UUID
    is correlation and guard ownership metadata, never a conversation ordering key.
    """
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        # Parser exceptions can contain submitted content.
        raise HTTPException(400, detail='Malformed JSON body.') from None


    if not isinstance(body, dict):
        raise HTTPException(422, detail='Request body must be a JSON object.')

    user_id = body.get('user_id')
    args = body.get('args')
    public = request_api_name in {'users/create', 'users/login'}
    if public:
        if not isinstance(args, dict):
            raise HTTPException(422, detail='args must be a JSON object.')
        user_name, password = args.get('user_name'), args.get('password')
        if not isinstance(user_name, str) or len(user_name.lower()) > 30:
            raise HTTPException(422, detail='user_name must be a string of at most 30 characters after lowercasing.')
        if not isinstance(password, str) or not 8 <= len(password) <= 20 or any(character.isspace() for character in password):
            raise HTTPException(422, detail='password must contain 8–20 characters without whitespace.')
        try:
            password.encode('utf-8')
        except UnicodeEncodeError:
            raise HTTPException(422, detail='password must contain valid UTF-8 text.') from None
        logger.info('API request accepted. request_id=%s operation=%s request_ts=%s',
                    request.state.request_id, request_api_name, request_ts.isoformat(),
                    extra=dict(operation=request_api_name, request_id=request.state.request_id,
                               request_ts=request_ts))
        return {'args': args}

    # Boolean is an integer subclass but cannot identify a user.
    if type(user_id) is not int:
        raise HTTPException(422, detail='user_id must be an integer.')
    if not -(2 ** 31) <= user_id < 2 ** 31:
        raise HTTPException(422, detail='user_id is outside the supported integer range.')


    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')

    logout = request_api_name == 'users/logout'
    if logout and args:
        raise HTTPException(422, detail='Logout args must be empty.')
    authorization = request.headers.get('Authorization', '').split()
    if len(authorization) != 2 or authorization[0].lower() != 'bearer':
        raise HTTPException(401, detail='A Bearer session ticket is required.')
    await validate_session(request.app.state.pool, user_id, authorization[1], logout=logout)


    logger.info('API request accepted. request_id=%s operation=%s user_id=%s request_ts=%s',
                request.state.request_id, request_api_name, user_id, request_ts.isoformat(),
                extra=dict(operation=request_api_name, request_id=request.state.request_id,
                           user_id=user_id, request_ts=request_ts))
    parsed = {'user_id': user_id, 'args': args}

    return parsed
