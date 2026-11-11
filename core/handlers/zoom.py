"""Handle iOS OAuth redirects and explicit Marketplace test-user connections."""

import logging
import os
import uuid
import asyncio
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from psycopg.errors import UniqueViolation
from utils.verify.verify import parse_api_request, validate_id
from utils.information import members as member_access
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from utils.zoom.zoom import (connect_zoom, check_zoom_access, load_zoom_meeting_candidates,
                             load_zoom_registration, load_zoom_past_session,
                             load_zoom_past_sessions, load_zoom_meeting_summary)
from utils.db.users import check_user
from utils.db.organizations import lock_organization
from utils.db.meetings import (load_zoom_meeting, insert_zoom_meeting, associate_zoom_meeting_session,
                               set_zoom_transcript_status)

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
    parsed = await parse_api_request(request)
    code = parsed['args'].get('code')
    if not isinstance(code, str) or not code.strip():
        raise HTTPException(422, detail='code must be a nonempty string.')
    await connect_zoom(request.app.state.pool, request.app.state.zoom_client, parsed['user_id'], code)
    return Response(status_code=204)


async def handle_check_zoom_meeting(request: Request):
    parsed = await parse_api_request(request)
    zoom_number = parsed['args'].get('zoom_number')
    if type(zoom_number) is not int or not 0 < zoom_number < 2 ** 63:
        raise HTTPException(422, detail='zoom_number must be a positive 64-bit integer.')
    client = request.app.state.zoom_client
    access = await check_zoom_access(request.app.state.pool, client, parsed['user_id'])
    meetings = await load_zoom_meeting_candidates(client, access['access_token'], access['issuer_user_id'], zoom_number)
    if not meetings:
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    return dict(meetings=meetings)


async def handle_add_zoom_meeting(request: Request):
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    meeting_visibility, title = args.get('meeting_visibility'), args.get('title')
    if meeting_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='meeting_visibility must be all or executives.')
    if not isinstance(title, str) or not title.strip():
        raise HTTPException(422, detail='title must be a nonempty string.')
    zoom_number = args.get('zoom_number')
    if type(zoom_number) is not int or not 0 < zoom_number < 2 ** 63:
        raise HTTPException(422, detail='zoom_number must be a positive 64-bit integer.')
    occurrence_id = args.get('occurrence_id')
    if occurrence_id is not None and (not isinstance(occurrence_id, str) or not occurrence_id.strip()):
        raise HTTPException(422, detail='occurrence_id must be a nonempty string.')
    pool, client = request.app.state.pool, request.app.state.zoom_client
    async with pool.connection() as connection:
        roles = await member_access.require_member_roles(
            connection, org_id, [user_id], [member_access.Role.Executive])
        actor_position, valid = roles[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
    access = await check_zoom_access(pool, client, user_id)
    meeting = await load_zoom_registration(client, access['access_token'], access['issuer_user_id'],
                                                  zoom_number, occurrence_id)
    try:
        async with pool.connection() as connection:
            await lock_organization(connection, org_id)
            roles = await member_access.require_member_roles(
                connection, org_id, [user_id], [member_access.Role.Executive])
            actor_position, valid = roles[user_id]
            if not valid:
                raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
            meeting_id = await insert_zoom_meeting(connection, org_id, user_id, title.strip(), meeting_visibility,
                                                   zoom_number, occurrence_id,
                                                   meeting['scheduled_time'], meeting['join_url'])
    except UniqueViolation as error:
        if error.diag.constraint_name != 'meetings_pending_org_zoom_number_unique':
            raise
        raise HTTPException(409, detail='A pending meeting with this Zoom number already exists in this organization.') from None
    return JSONResponse(dict(meeting_id=meeting_id), status_code=201)


async def handle_zoom_meeting_sessions(request: Request):
    parsed = await parse_api_request(request)
    user_id, meeting_id = parsed['user_id'], parsed['args'].get('meeting_id')
    validate_id(meeting_id, 'meeting_id')
    pool, client = request.app.state.pool, request.app.state.zoom_client
    async with pool.connection() as connection:
        meeting = await load_zoom_meeting(connection, meeting_id)
        if meeting is None:
            raise HTTPException(422, detail='Requested item is unavailable.')
        roles = await member_access.require_member_roles(
            connection, meeting['org_id'], [user_id], [member_access.Role.Executive])
        actor_position, valid = roles[user_id]
        if not valid:
            raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
    access = await check_zoom_access(pool, client, user_id)
    sessions = await load_zoom_past_sessions(client, access['access_token'], access['issuer_user_id'], meeting['meeting_zoom_number'])
    return dict(sessions=sessions)


async def handle_zoom_meeting_transcript(request: Request):
    parsed = await parse_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    meeting_id, selected_uuid = args.get('meeting_id'), args.get('uuid')
    validate_id(meeting_id, 'meeting_id')
    guards = request.app.state.meeting_guards
    if meeting_id in guards:
        raise HTTPException(409, detail='Transcript retrieval is already in progress.')
    owner = request.state.request_id
    guards[meeting_id] = owner
    associated = False
    pool, client = request.app.state.pool, request.app.state.zoom_client
    try:
        if not isinstance(selected_uuid, str) or not selected_uuid.strip():
            raise HTTPException(422, detail='uuid must be a nonempty string.')
        async with pool.connection() as connection:
            meeting = await load_zoom_meeting(connection, meeting_id)
            if meeting is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            roles = await member_access.require_member_roles(
                connection, meeting['org_id'], [user_id], [member_access.Role.Executive])
            actor_position, valid = roles[user_id]
            if not valid:
                raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
            if meeting['summary_status'] == 'ready':
                raise HTTPException(409, detail='Meeting has already been processed.')
        access = await check_zoom_access(pool, client, user_id)
        session = await load_zoom_past_session(client, access['access_token'], selected_uuid)
        if (session['uuid'] != selected_uuid or session['host_id'] != access['issuer_user_id']
                or session['id'] != meeting['meeting_zoom_number']):
            raise HTTPException(422, detail='Zoom meeting is unavailable.')
        async with pool.connection() as connection:
            await lock_organization(connection, meeting['org_id'])
            roles = await member_access.require_member_roles(
                connection, meeting['org_id'], [user_id], [member_access.Role.Executive])
            actor_position, valid = roles[user_id]
            if not valid:
                raise HTTPException(422, detail='Requested item is unavailable.' if actor_position is None else 'Executive or Leader authority is required.')
            current = await load_zoom_meeting(connection, meeting_id)
            if current is None or current['org_id'] != meeting['org_id']:
                raise HTTPException(422, detail='Requested item is unavailable.')
            if current['summary_status'] == 'ready':
                raise HTTPException(409, detail='Meeting has already been processed.')
            count = await associate_zoom_meeting_session(connection, meeting['org_id'], meeting_id, selected_uuid, session['start_time'])
            if count is None:
                raise HTTPException(409, detail='Zoom session is already assigned to another meeting in this organization.')
            if count != 1:
                raise HTTPException(422, detail='Requested item is unavailable.')
        associated = True
        access = await check_zoom_access(pool, client, user_id)
        if access['issuer_user_id'] != session['host_id']:
            raise HTTPException(422, detail='Zoom meeting is unavailable.')
        summary = await load_zoom_meeting_summary(client, access['access_token'], selected_uuid)
        content = summary.get('summary_content')
        if not isinstance(content, str) or not content.strip():
            raise HTTPException(400, detail='Zoom summary content is unavailable.')
        directory = os.environ.get('TRANSCRIPT_DIRECTORY')
        if not directory or not directory.strip():
            raise HTTPException(500, detail='Internal server error.')
        directory = Path(__file__).resolve().parents[1] / directory

        def publish():
            directory.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory, delete=False) as transcript:
                    temporary = Path(transcript.name)
                    transcript.write(content)
                os.replace(temporary, directory / f'{meeting_id}.md')
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

        async with asyncio.TaskGroup() as group:
            publication = group.create_task(asyncio.to_thread(publish))
            try:
                await asyncio.shield(publication)
            except asyncio.CancelledError:
                # Cancellation cannot release ownership while the thread still replaces this meeting's file.
                while not publication.done():
                    try:
                        await asyncio.shield(publication)
                    except asyncio.CancelledError:
                        pass
                raise
        async with pool.connection() as connection:
            if await set_zoom_transcript_status(connection, [meeting_id], 'ready') != 1:
                raise HTTPException(500, detail='Internal server error.')
        return Response(status_code=204)
    except Exception as error:
        if associated:
            try:
                async with pool.connection() as connection:
                    if await set_zoom_transcript_status(connection, [meeting_id], 'error') != 1:
                        raise HTTPException(500, detail='Internal server error.')
            except Exception as failure:
                logger.error('Transcript error status could not be saved.',
                             extra=dict(operation='zoom/meeting/transcript', request_id=owner, error_type=type(failure).__name__))
        if isinstance(error, (HTTPException, PoolTimeout, OperationalError)):
            raise
        logger.error('Zoom transcript processing failed.',
                     extra=dict(operation='zoom/meeting/transcript', request_id=owner,
                                status_code=500, error_type=type(error).__name__))
        raise HTTPException(500, detail='Internal server error.') from None
    finally:
        if guards.get(meeting_id) == owner:
            del guards[meeting_id]
