"""Validate frontend envelopes and log safe request metadata without argument storage."""

import json
from fastapi import HTTPException, Request


def validate_id(value, field):
    """Validate an integer to be within the int range in PostgreSQL."""
    if type(value) is not int or not -(2 ** 31) <= value < 2 ** 31:
        raise HTTPException(422, detail=f'{field} must be a supported integer.')
    return value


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
