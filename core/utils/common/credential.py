"""Manage login credentials."""

import hashlib
import hmac
import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from fastapi import HTTPException, Request
from utils.common.settings import integer_setting
from utils.common.verify import parse_request_envelope
from utils.db.sessions import load_session, refresh_session, delete_session


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def hash_password(password):
    """User scrypt to hash a password with salt."""
    salt = secrets.token_bytes(16)
    result = hashlib.scrypt(password.encode('utf-8'), salt=salt,
                            n=131072, r=8, p=1, dklen=64, maxmem=268435456)
    return f'scrypt$131072$8$1${salt.hex()}${result.hex()}'


def verify_password(password, password_hash):
    """Verify a password against the stored hash."""
    # extract hash and salt from stored data.
    algorithm, cost, block_size, parallelism, salt, expected = password_hash.split('$')
    # hash password to be verified.
    result = hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt),
                            n=int(cost), r=int(block_size), p=int(parallelism),
                            dklen=64, maxmem=268435456)
    # compare all digits to prevent timing attack.
    return hmac.compare_digest(result, bytes.fromhex(expected))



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
                await refresh_session(connection, user_id, authentication_time + timedelta(seconds=integer_setting('SESSION_TTL_SECONDS')))
    if explanation is not None:
        raise HTTPException(401, detail=explanation)


async def validate_api_request(request: Request) -> dict:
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
