import json
from datetime import UTC, datetime
from fastapi import HTTPException, Request
from psycopg.errors import InvalidTextRepresentation, UntranslatableCharacter

# Shared database operations keep SQL outside input parsing.
from utils.db.common import save_request
from utils.db.users import check_user


# Record a valid envelope before the API performs its specific action.
async def parse_api_input(request: Request, request_api_name: str) -> dict:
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
    # Unknown users must fail before the request owner foreign key is written.
    async with pool.connection() as connection:
        if not await check_user(connection, user_id):
            raise HTTPException(422, detail='User not found.')
        # Commit API recording before publishing the request identity or taking a guard.
        try:
            request_id = await save_request(
                connection, user_id, request_api_name, args, request_ts,
            )
        except (InvalidTextRepresentation, UntranslatableCharacter, UnicodeEncodeError):
            raise HTTPException(422, detail='args contains values that cannot be stored as JSON.') from None

    parsed = {'user_id': user_id, 'args': args}
    # Retain the recorded identity for shared logging and chat guard ownership.
    request.state.request_id = request_id
    return parsed
