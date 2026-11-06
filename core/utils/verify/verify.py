"""Validate frontend envelopes and log safe request metadata without argument storage."""

import json
import logging
import uuid
from datetime import UTC, datetime
from fastapi import HTTPException, Request
from utils.db.users import check_user


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def parse_api_request(request: Request, request_api_name: str) -> dict:
    """Validate the common envelope and current user, then log metadata without arguments.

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
    # Boolean is an integer subclass but cannot identify a user.
    if type(user_id) is not int:
        raise HTTPException(422, detail='user_id must be an integer.')
    if not -(2 ** 31) <= user_id < 2 ** 31:
        raise HTTPException(422, detail='user_id is outside the supported integer range.')


    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')

    pool = request.app.state.pool

    async with pool.connection() as connection:
        if not await check_user(connection, user_id):
            raise HTTPException(422, detail='User not found.')


    logger.info('API request accepted. request_id=%s operation=%s user_id=%s request_ts=%s',
                request.state.request_id, request_api_name, user_id, request_ts.isoformat(),
                extra=dict(operation=request_api_name, request_id=request.state.request_id,
                           user_id=user_id, request_ts=request_ts))
    parsed = {'user_id': user_id, 'args': args}

    return parsed
