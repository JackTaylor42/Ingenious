import json
import logging
import uuid
from datetime import UTC, datetime
from fastapi import HTTPException, Request

# Shared database operations keep SQL outside input parsing.
from utils.db.users import check_user


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# DEPRECATED: Record a valid envelope before the API performs its specific action.
async def parse_api_request(request: Request, request_api_name: str) -> dict:
    request.state.request_id = str(uuid.uuid4())
    request_ts = datetime.now(UTC)  # Arrival time excludes body-loading latency.
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        # Parser exceptions can contain submitted content.
        raise HTTPException(400, detail='Malformed JSON body.') from None

    # A common envelope gives every API the same ownership and argument shape.
    if not isinstance(body, dict):
        raise HTTPException(422, detail='Request body must be a JSON object.')

    user_id = body.get('user_id')
    args = body.get('args')
    # Boolean is an integer subclass but cannot identify a user.
    if type(user_id) is not int:
        raise HTTPException(422, detail='user_id must be an integer.')
    if not -(2 ** 31) <= user_id < 2 ** 31:
        raise HTTPException(422, detail='user_id is outside the supported integer range.')

    # Each API remains responsible for validating the contents of args.
    if not isinstance(args, dict):
        raise HTTPException(422, detail='args must be a JSON object.')

    pool = request.app.state.pool
    # DEPRECATED: Unknown users must fail before the request owner foreign key is written.
    async with pool.connection() as connection:
        if not await check_user(connection, user_id):
            raise HTTPException(422, detail='User not found.')

    # DEPRECATED: Commit API recording before publishing the request identity or taking a guard.
    logger.info('API request accepted. request_id=%s operation=%s user_id=%s request_ts=%s',
                request.state.request_id, request_api_name, user_id, request_ts.isoformat(),
                extra=dict(operation=request_api_name, request_id=request.state.request_id,
                           user_id=user_id, request_ts=request_ts))
    parsed = {'user_id': user_id, 'args': args}
    # DEPRECATED: Retain the recorded identity for shared logging and chat guard ownership.
    return parsed
