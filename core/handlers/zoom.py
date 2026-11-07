"""Handle iOS OAuth redirects and explicit Marketplace test-user connections."""

import logging
import os
import uuid
from urllib.parse import urlencode
from fastapi import HTTPException, Request
from starlette.responses import RedirectResponse, Response
from utils.verify.verify import parse_api_request
from utils.zoom.zoom import connect_zoom
from utils.db.users import check_user

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def handle_zoom_callback(request: Request):
    """Redirect stateful callbacks to iOS or connect the configured code-only test user.

    ZOOM_TEST_USER_ID selects Ingenious ownership only for callbacks without state.
    An empty state remains invalid; successful code-only connections commit before 204.
    """
    request.state.request_id = str(uuid.uuid4())
    logger.info('Zoom callback received. request_id=%s operation=oauth/zoom/callback',
                request.state.request_id, extra=dict(operation='oauth/zoom/callback',
                                                    request_id=request.state.request_id))
    query = request.query_params
    headers = {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'}
    code, state, error = (query.get(name) for name in ('code', 'state', 'error'))
    if any(len(query.getlist(name)) > 1 for name in ('code', 'state', 'error')):
        raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
    if state is None:
        if not code or not code.strip() or error is not None:
            raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
        try:
            user_id = int(os.environ.get('ZOOM_TEST_USER_ID', ''))
        except ValueError:
            raise HTTPException(500, detail='Internal server error.', headers=headers) from None
        if not -(2 ** 31) <= user_id < 2 ** 31:
            raise HTTPException(500, detail='Internal server error.', headers=headers)
        pool = request.app.state.pool
        async with pool.connection() as connection:
            if not await check_user(connection, user_id):
                raise HTTPException(422, detail='User not found.', headers=headers)
        await connect_zoom(pool, request.app.state.zoom_client, user_id, code)
        return Response(status_code=204, headers=headers)
    if not state or not ((code and error is None) or (error == 'access_denied' and code is None)):
        raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
    values = dict(code=code, state=state) if code is not None else dict(error=error, state=state)
    return RedirectResponse('ingenious://oauth/zoom/callback?' + urlencode(values), status_code=302, headers=headers)


async def handle_connect_zoom(request: Request):
    """Validate the frontend code and commit the verified actor's Zoom connection before 204."""
    parsed = await parse_api_request(request, 'zoom/connect')
    code = parsed['args'].get('code')
    if not isinstance(code, str) or not code.strip():
        raise HTTPException(422, detail='code must be a nonempty string.')
    await connect_zoom(request.app.state.pool, request.app.state.zoom_client, parsed['user_id'], code)
    return Response(status_code=204)
