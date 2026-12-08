"""Handle iOS OAuth redirects, Zoom connections, and meeting retrieval."""

import logging
import os
import uuid
from pathlib import Path
from urllib.parse import urlencode
from fastapi import HTTPException, Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from psycopg.errors import UniqueViolation
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.information.members import validate_executive
from utils.information.meetings import validate_change_meeting
from utils.common.guards import shield_operation
from utils.zoom.credential import connect_zoom, check_zoom_access
from utils.zoom.zoom import (validate_zoom_number, load_zoom_meeting_candidates,
                             load_zoom_registration, load_zoom_past_session,
                             load_zoom_past_sessions, load_zoom_meeting_summary, save_zoom_transcript)
from utils.db.chunks import delete_meeting_chunks
from utils.search.indexing import embed_index_meeting_summary, publish_keyword_changes
from utils.db.organizations import lock_organization
from utils.db.meetings import (load_meeting_row, insert_zoom_meeting, associate_zoom_meeting_session,
                               set_zoom_transcript_status)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def handle_zoom_callback(request: Request):
    """
    Redirect callbacks carrying state to iOS for the authenticated connection request.
    """
    request.state.request_id = str(uuid.uuid4())
    logger.info('Zoom callback received. request_id=%s operation=oauth/zoom/callback',
                request.state.request_id)
    query = request.query_params

    # Callback contains auth code and state. Don't cache or refer them on browser.
    headers = {'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'}

    # Check error from Zoom. code: authentication code, state: frontend provided verification, error: error msg.
    # Always check for state and either code or error.
    code, state, error = (query.get(name) for name in ('code', 'state', 'error'))
    # Only one existence is allowed for each field in the URL.
    if any(len(query.getlist(name)) > 1 for name in ('code', 'state', 'error')):
        raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
    # Must have a state.
    if not state:
        raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
    # Either code exists and error doesn't (succeeded),
    # or error shows access_denied and code doesn't exist (failed).
    # In any other cases, zoom auth callback is invalid.
    if not (code and error is None) and not (error == 'access_denied' and code is None):
        raise HTTPException(422, detail='Invalid Zoom authorization callback.', headers=headers)
    values = dict(code=code, state=state) if code is not None else dict(error=error, state=state)
    # Tell Zoom to redirect the frontend back to the app.
    return RedirectResponse('ingenious://oauth/zoom/callback?' + urlencode(values), status_code=302, headers=headers)


async def handle_connect_zoom(request: Request):
    """Validate the frontend code and exchange token with Zoom."""
    parsed = await validate_api_request(request)
    code = parsed['args'].get('code')
    if not isinstance(code, str) or not code.strip():
        raise HTTPException(422, detail='code must be a nonempty string.')
    # Exchange auth code to token with Zoom and store tokens.
    await connect_zoom(request.app.state.pool, request.app.state.zoom_client, parsed['user_id'], code)
    return Response(status_code=204)


async def handle_check_zoom_meeting(request: Request):
    """Return eligible Zoom meeting candidates hosted by the caller's connected Zoom user."""
    parsed = await validate_api_request(request)
    zoom_number = parsed['args'].get('zoom_number')
    # Zoom meeting numbers need a larger range than local database IDs; reject booleans too.
    validate_zoom_number(zoom_number)
    client = request.app.state.zoom_client
    # Refresh Zoom credentials if needed before looking up meetings owned by that account.
    access = await check_zoom_access(request.app.state.pool, client, parsed['user_id'])
    meetings = await load_zoom_meeting_candidates(client, access['access_token'], access['issuer_user_id'], zoom_number)
    if not meetings:
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    return dict(meetings=meetings)


async def handle_add_zoom_meeting(request: Request):
    """Verify a Zoom meeting and register it in an organization under the caller's chosen title and visibility."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Local organization IDs must fit PostgreSQL's integer range.
    org_id = validate_id(args.get('org_id'), 'org_id')

    # Check meeting params.
    meeting_visibility, title = args.get('meeting_visibility'), args.get('title')
    if meeting_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='meeting_visibility must be all or executives.')
    if not isinstance(title, str) or not title.strip():
        raise HTTPException(422, detail='title must be a nonempty string.')
    zoom_number = args.get('zoom_number')
    validate_zoom_number(zoom_number)
    occurrence_id = args.get('occurrence_id')
    if occurrence_id is not None and (not isinstance(occurrence_id, str) or not occurrence_id.strip()):
        raise HTTPException(422, detail='occurrence_id must be a nonempty string.')

    # Get meeting information from Zoom.
    pool, client = request.app.state.pool, request.app.state.zoom_client
    async with pool.connection() as connection:
        # Reject callers without Executive or Leader authority before contacting Zoom.
        await validate_executive(connection, org_id, user_id)
    # Check and refresh Zoom credentials.
    access = await check_zoom_access(pool, client, user_id)
    # Reload the selected occurrence from Zoom instead of trusting frontend meeting details.
    meeting = await load_zoom_registration(client, access['access_token'], access['issuer_user_id'],
                                                  zoom_number, occurrence_id)

    # Store meeting details to the database.
    try:
        async with pool.connection() as connection:
            # Serialize organization changes and recheck authority before storing.
            await lock_organization(connection, org_id)
            await validate_executive(connection, org_id, user_id)
            meeting_id = await insert_zoom_meeting(
                connection, org_id, user_id, title.strip(), meeting_visibility,
                zoom_number, occurrence_id,
                meeting['scheduled_time'], meeting['join_url']
            )
    # No multiple scheduled meetings same Zoom number allowed in the same org.
    except UniqueViolation as error:
        if error.diag.constraint_name != 'meetings_pending_org_zoom_number_unique':
            raise
        raise HTTPException(409, detail='A pending meeting with this Zoom number already exists in this organization.') from None
    return JSONResponse(dict(meeting_id=meeting_id), status_code=201)


async def handle_zoom_meeting_sessions(request: Request):
    """List past Zoom sessions with the Zoom meeting number of a registered meeting."""
    parsed = await validate_api_request(request)
    user_id, meeting_id = parsed['user_id'], parsed['args'].get('meeting_id')
    # The input is the meeting ID primary key in the database, not a Zoom meeting number.
    validate_id(meeting_id, 'meeting_id')

    # Verify caller's exec role.
    pool, client = request.app.state.pool, request.app.state.zoom_client
    async with pool.connection() as connection:
        # Use the meeting's stored organization to check the caller's authority.
        meeting = await load_meeting_row(connection, meeting_id)
        if meeting is None:
            raise HTTPException(422, detail='Requested item is unavailable.')
        await validate_executive(connection, meeting['org_id'], user_id)

    # Release the database connection before refreshing credentials and requesting Zoom sessions.
    access = await check_zoom_access(pool, client, user_id)
    sessions = await load_zoom_past_sessions(client, access['access_token'], access['issuer_user_id'], meeting['meeting_zoom_number'])
    return dict(sessions=sessions)


async def handle_zoom_meeting_transcript(request: Request):
    """Save a Zoom summary and replace its searchable meeting chunks."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    meeting_id, selected_uuid = args.get('meeting_id'), args.get('uuid')
    # The local meeting ID must fit PostgreSQL's integer range.
    validate_id(meeting_id, 'meeting_id')
    # Keep other transcript and summary operations from processing this meeting at the same time.
    guards = request.app.state.meeting_guards
    if meeting_id in guards:
        raise HTTPException(409, detail='Transcript retrieval is already in progress.')
    owner = request.state.request_id
    guards[meeting_id] = owner

    # Only mark retrieval errors after session association has committed (There is actaully a UUID assigned).
    associated = False
    pool, client = request.app.state.pool, request.app.state.zoom_client

    try:
        # Validate the selected UUID before looking up its Zoom session.
        if not isinstance(selected_uuid, str) or not selected_uuid.strip():
            raise HTTPException(422, detail='uuid must be a nonempty string.')
        async with pool.connection() as connection:
            # Load the stored organization and Zoom number for session verification.
            meeting = await load_meeting_row(connection, meeting_id)
            if meeting is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
        # Check and refresh tokens.
        access = await check_zoom_access(pool, client, user_id)
        # Get the information of the meeting from zoom by user provided UUID.
        session = await load_zoom_past_session(client, access['access_token'], selected_uuid)
        # The selected session must match both the registered meeting number and the connected Zoom host.
        if (session['host_id'] != access['issuer_user_id'] or session['id'] != meeting['meeting_zoom_number']):
            raise HTTPException(422, detail='Zoom meeting is unavailable.')

        async with pool.connection() as connection:
            # One change regarding one org at a time.
            # Check that the submitted meeting ID is in the caller's org again
            # to prevent changes between two connections.
            # Check executive position of the caller in the meeting's org.
            current = await validate_change_meeting(connection, user_id, meeting['org_id'], meeting_id)
            # Prohibit extracting another source transcript after ingenious summary has already generated.
            if current['summary_status'] == 'ready':
                raise HTTPException(409, detail='Meeting has already been processed.')
            # First update the uuid and actual start time to the submitted meeting ID.
            count = await associate_zoom_meeting_session(
                connection, meeting['org_id'], meeting_id, selected_uuid, session['start_time']
            )
            # If the function returns nothing, this UUID is already associated to another meeting in that org.
            if count is None:
                raise HTTPException(409, detail='Zoom session is already assigned to another meeting in this organization.')
            if count != 1:
                raise HTTPException(422, detail='Requested item is unavailable.')
            await delete_meeting_chunks(connection, meeting_id)
        associated = True
        await publish_keyword_changes(request.app.state.search, [meeting_id], [], [])

        # Double-check the credential before each Zoom API call.
        access = await check_zoom_access(pool, client, user_id)
        if access['issuer_user_id'] != session['host_id']:
            raise HTTPException(422, detail='Zoom meeting is unavailable.')

        # This prototype uses Zoom's meeting summary as the source for local task extraction (transcript in db and path name).
        summary = await load_zoom_meeting_summary(client, access['access_token'], selected_uuid)
        content = summary.get('summary_content')
        if not isinstance(content, str) or not content.strip():
            raise HTTPException(400, detail='Zoom summary content is unavailable.')
        directory = os.environ.get('TRANSCRIPT_DIRECTORY')
        if not directory or not directory.strip():
            raise HTTPException(500, detail='Internal server error.')
        # Resolve relative paths against core.
        directory = Path(__file__).resolve().parents[1] / directory

        # Cancellation cannot release guard before zoom summary is saved.
        await shield_operation(save_zoom_transcript, directory, meeting_id, content)
        # Claim readiness only after the complete source file is available.
        async with pool.connection() as connection:
            if await set_zoom_transcript_status(connection, meeting_id, 'ready') != 1:
                raise HTTPException(500, detail='Internal server error.')
    except Exception:
        if associated:
            # If the actual time and UUID is saved to the meeting db row,
            # mark the transcript status to error,
            # else keep transcript status the way it is.
            try:
                async with pool.connection() as connection:
                    if await set_zoom_transcript_status(connection, meeting_id, 'error') != 1:
                        raise RuntimeError('Zoom summary status was not saved.')
            except Exception as failure:
                logger.error('Zoom summary error status could not be saved.', extra=dict(operation='meetings/transcript',
                             request_id=request.state.request_id, error_type=type(failure).__name__))
            raise
        # The shared HTTP handler formats and logs the original failure.
        raise
    else:
        await embed_index_meeting_summary(pool, request.app.state.search, meeting_id, content, meeting['meeting_title'])
        return Response(status_code=204)
    finally:
        # Release the guard owned by this request, including on cancellation.
        if guards.get(meeting_id) == owner:
            del guards[meeting_id]
