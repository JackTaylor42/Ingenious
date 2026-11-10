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


async def parse_api_request(request: Request) -> dict:
    """
    Validate the common envelope and session, then log metadata without arguments.
    """
    # Generate request ID and record timestamp.
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)

    # Assess decoding error.
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, detail='Malformed JSON body.') from None
    if not isinstance(body, dict):
        raise HTTPException(400, detail='Malformed JSON body.')

    user_id = body.get('user_id')
    args = body.get('args')
    # User ID could only be int and not None.
    if type(user_id) is not int:
        raise HTTPException(422, detail='user_id must be an integer.')
    # PostgreSQL int range is smaller than Python.
    if not -(2 ** 31) <= user_id < 2 ** 31:
        raise HTTPException(422, detail='user_id is outside the supported integer range.')
    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')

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
