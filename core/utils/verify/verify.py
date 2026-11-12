"""Validate frontend envelopes and log safe request metadata without argument storage."""

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from fastapi import HTTPException, Request
from utils.db.sessions import load_session, refresh_session, delete_session


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def validate_id(value, field):
    """Validate an integer to be within the int range in PostgreSQL."""
    if type(value) is not int or not -(2 ** 31) <= value < 2 ** 31:
        raise HTTPException(422, detail=f'{field} must be a supported integer.')
    return value


async def parse_account_args(request):
    """Parse account related API request arguments."""
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, detail='Malformed JSON body.') from None
    if not isinstance(body, dict):
        raise HTTPException(422, detail='Request body must be a JSON object.')
    args = body.get('args')
    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')
    return args


def validate_login_fields(args):
    """Check validity of user name and password."""
    user_name, password = args.get('user_name'), args.get('password')
    # User name should be less than 30 characters without whitespae.
    if not isinstance(user_name, str) or len(user_name.lower()) > 30 or any(character.isspace() for character in user_name):
        raise HTTPException(422, detail='user_name must be a string of at most 30 characters after lowercasing.')
    # Password whould be between [8, 20] characters without whitespace.
    if not isinstance(password, str) or not 8 <= len(password) <= 20 or any(character.isspace() for character in password):
        raise HTTPException(422, detail='password must contain 8-20 characters without whitespace.')
    # Password uses UTF-8.
    try:
        password.encode('utf-8')
    except UnicodeEncodeError:
        raise HTTPException(422, detail='password must contain valid UTF-8 text.') from None


async def validate_session(pool, user_id, ticket):
    """Commit admission or matching-ticket deletion before returning to domain work."""
    ticket_hash = hashlib.sha256(ticket.encode('utf-8')).hexdigest()
    explanation = None
    async with pool.connection() as connection:
        session = await load_session(connection, user_id)
        # No session or mistaching ticket.
        if session is None or session['ticket'] != ticket_hash:
            explanation = 'Session ticket is incorrect or replaced.'
        else:
            authentication_time = datetime.now(UTC)
            expired = session['end_time'] <= authentication_time
            # Expired ticket.
            if expired:
                await delete_session(connection, user_id)
                explanation = 'Session has expired.'
            # Refresh.
            else:
                await refresh_session(connection, user_id, authentication_time + timedelta(hours=1))
    if explanation is not None:
        raise HTTPException(401, detail=explanation)


async def parse_request_envelope(request: Request) -> dict:
    """Parse user_id and args without checking or changing the session."""
    # Assess decoding error.
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, detail='Malformed JSON body.') from None
    if not isinstance(body, dict):
        raise HTTPException(400, detail='Malformed JSON body.')

    user_id = body.get('user_id')
    args = body.get('args')
    # PostgreSQL int range is smaller than Python.
    user_id = validate_id(user_id, 'user_id')
    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')

    return {'user_id': user_id, 'args': args}


async def parse_api_request(request: Request) -> dict:
    """Validate the common envelope and session, then log metadata without arguments."""
    # Generate request ID and record timestamp.
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)

    parsed = await parse_request_envelope(request)
    user_id, args = parsed['user_id'], parsed['args']

    # Format: { Authorization: Bearer <ticket> } is the standardized ticket format.
    authorization = request.headers.get('Authorization', '').split()
    if len(authorization) != 2 or authorization[0].lower() != 'bearer':
        raise HTTPException(401, detail='A Bearer session ticket is required.')
    # validate ticket and refresh unexpired ticket.
    await validate_session(request.app.state.pool, user_id, authorization[1])

    # Get API route.
    operation = request.scope['route'].path.lstrip('/')
    # Log API call.
    logger.info('API request accepted. request_id=%s operation=%s user_id=%s request_ts=%s',
                request.state.request_id, operation, user_id, request_ts.isoformat())
    parsed = {'user_id': user_id, 'args': args}

    return parsed
