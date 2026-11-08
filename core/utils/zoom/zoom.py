"""Exchange Zoom tokens and coordinate shared credential refresh transactions."""

import os
import logging
from calendar import monthrange
from datetime import UTC, datetime, timedelta
from urllib.parse import quote, urlsplit
import httpx
from fastapi import HTTPException
from psycopg.errors import ForeignKeyViolation
from utils.db.credentials import (load_credential, lock_issuer_credentials, upsert_credential,
                                  update_issuer_credentials, delete_issuer_credentials)


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


async def exchange_zoom_code(client, code):
    """Exchange a code for a complete token pair using the current token error contract."""
    client_id = os.environ.get('ZOOM_CLIENT_ID', '')
    client_secret = os.environ.get('ZOOM_CLIENT_SECRET', '')
    redirect_url = os.environ.get('ZOOM_REDIRECT_URL', '')
    try:
        redirect = urlsplit(redirect_url)
        valid_redirect = (redirect.scheme == 'https' and redirect.hostname and
                          redirect.path == '/oauth/zoom/callback' and not redirect.query and
                          not redirect.fragment and redirect.username is None and redirect.password is None)
        redirect.port
    except ValueError:
        raise HTTPException(500, detail='Internal server error.') from None
    if not client_id.strip() or not client_secret.strip() or not valid_redirect:
        raise HTTPException(500, detail='Internal server error.')
    started_at = datetime.now(UTC)
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='authorization_code', code=code, redirect_uri=redirect_url),
        )
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Internal server error.') from None
    except httpx.RequestError as error:
        logger.warning('Zoom transport failed. operation=exchange_zoom_code error_type=%s',
                       type(error).__name__, extra=dict(operation='exchange_zoom_code', error_type=type(error).__name__))
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    logger.info('Zoom response received. operation=exchange_zoom_code status_code=%s',
                response.status_code, extra=dict(operation='exchange_zoom_code', status_code=response.status_code))
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    if response.status_code == 400 and error == 'invalid_grant':
        raise HTTPException(422, detail='Zoom authorization code is invalid or expired.')
    if response.status_code == 400 and error in ('invalid_client', 'unsupported_grant_type'):
        raise HTTPException(500, detail='Internal server error.')
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def _exchange_zoom_refresh_token(client, refresh_token):
    """Refresh a complete token pair, returning None only for definite refresh rejection."""
    client_id = os.environ.get('ZOOM_CLIENT_ID', '')
    client_secret = os.environ.get('ZOOM_CLIENT_SECRET', '')
    if not client_id.strip() or not client_secret.strip():
        raise HTTPException(500, detail='Internal server error.')
    started_at = datetime.now(UTC)
    try:
        response = await client.post(
            'https://zoom.us/oauth/token', auth=httpx.BasicAuth(client_id, client_secret),
            data=dict(grant_type='refresh_token', refresh_token=refresh_token),
        )
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError):
        raise HTTPException(500, detail='Internal server error.') from None
    except httpx.RequestError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    error = payload.get('error')
    if response.status_code == 400 and error == 'invalid_grant':
        return None
    if response.status_code == 400 and error in ('invalid_client', 'unsupported_grant_type'):
        raise HTTPException(500, detail='Internal server error.')
    access_token, refresh_token, expires_in = (payload.get(name) for name in ('access_token', 'refresh_token', 'expires_in'))
    if (response.status_code != 200 or 'error' in payload or not isinstance(access_token, str) or not access_token or
            not isinstance(refresh_token, str) or not refresh_token or type(expires_in) is not int or expires_in <= 0):
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    try:
        expires_at = started_at + timedelta(seconds=expires_in)
    except OverflowError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    return dict(access_token=access_token, refresh_token=refresh_token, access_token_expires_at=expires_at)


async def load_zoom_user_id(client, access_token):
    """Return the provider-verified user ID from /users/me without retaining the profile."""
    try:
        response = await client.get('https://api.zoom.us/v2/users/me',
                                    headers={'Authorization': 'Bearer ' + access_token})
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError) as error:
        logger.warning('Zoom transport failed. operation=load_zoom_user_id error_type=%s',
                       type(error).__name__, extra=dict(operation='load_zoom_user_id', error_type=type(error).__name__))
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    logger.info('Zoom response received. operation=load_zoom_user_id status_code=%s',
                response.status_code, extra=dict(operation='load_zoom_user_id', status_code=response.status_code))
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail='Unable to communicate with Zoom.') from None
    if (response.status_code == 401 and isinstance(payload, dict) and
            type(payload.get('code')) is int and payload['code'] == 124):
        raise HTTPException(403, detail='Zoom authorization required.')
    identity = payload.get('id') if isinstance(payload, dict) else None
    if response.status_code != 200 or not isinstance(identity, str) or not identity:
        raise HTTPException(502, detail='Unable to communicate with Zoom.')
    return identity


async def check_zoom_access(pool, client, user_id):
    """Return access_token and issuer_user_id, refreshing when one minute or less remains."""
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    if credential['access_token_expires_at'] > datetime.now(UTC) + timedelta(minutes=1):
        return dict(access_token=credential['access_token'], issuer_user_id=credential['issuer_user_id'])
    return await refresh_zoom_tokens(pool, client, user_id)


async def refresh_zoom_tokens(pool, client, user_id):
    """Refresh and commit shared credentials, returning access_token and issuer_user_id.

    Explicit calls refresh regardless of expiration. Definite refresh rejection
    deletes the shared group before raising 403; other failures preserve credentials.
    """
    async with pool.connection() as connection:
        credential = await load_credential(connection, user_id, 'zoom')
    if credential is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    # issuer_user_id identifies the shared Zoom account, not an Ingenious user.
    issuer_user_id = credential['issuer_user_id']
    async with pool.connection() as connection:
        # Read the current pair under the lock before sending a rotating refresh token.
        credentials = await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
        credential = next((row for row in credentials if row['user_id'] == user_id), None)
        if credential is None:
            raise HTTPException(403, detail='Zoom authorization required.')
        tokens = await _exchange_zoom_refresh_token(client, credential['refresh_token'])
        if tokens is None:
            await delete_issuer_credentials(connection, 'zoom', issuer_user_id)
            access_token = None
        else:
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
            access_token = tokens['access_token']
    # Raising within the connection context would roll back shared revocation.
    if access_token is None:
        raise HTTPException(403, detail='Zoom authorization required.')
    return dict(access_token=access_token, issuer_user_id=issuer_user_id)


async def connect_zoom(pool, client, user_id, code):
    """Exchange and verify a code, then atomically upsert the actor and replace shared tokens."""
    tokens = await exchange_zoom_code(client, code)
    issuer_user_id = await load_zoom_user_id(client, tokens['access_token'])
    try:
        async with pool.connection() as connection:
            await lock_issuer_credentials(connection, 'zoom', issuer_user_id)
            await upsert_credential(connection, user_id, 'zoom', issuer_user_id, tokens)
            await update_issuer_credentials(connection, 'zoom', issuer_user_id, tokens)
    except ForeignKeyViolation as error:
        if error.diag.constraint_name != 'credentials_user_id_fkey':
            raise
        raise HTTPException(422, detail='User not found.') from None


def _zoom_number(value):
    number = int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 19 else value
    return number if type(number) is int and 0 < number < 2 ** 63 else None


def _zoom_time(value):
    try:
        instant = datetime.fromisoformat(value) if isinstance(value, str) else None
        return instant.astimezone(UTC) if instant is not None and instant.utcoffset() is not None else None
    except (ValueError, OverflowError):
        return None


def _zoom_uuid_path(uuid):
    encoded = quote(uuid, safe='')
    return quote(encoded, safe='') if uuid.startswith('/') or '//' in uuid else encoded


async def _load_zoom_resource(client, access_token, path, detail, *, params=None, unavailable=()):
    try:
        response = await client.get('https://api.zoom.us/v2/' + path,
                                    headers={'Authorization': 'Bearer ' + access_token}, params=params)
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail=detail) from None
    if response.status_code == 401:
        raise HTTPException(403, detail='Zoom authorization required.')
    if response.status_code in unavailable:
        explanation = 'Zoom summary is unavailable.' if path.endswith('/meeting_summary') else 'Zoom meeting is unavailable.'
        raise HTTPException(422, detail=explanation)
    if response.status_code != 200:
        raise HTTPException(502, detail=detail)
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail=detail) from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail=detail)
    return payload


async def load_zoom_meeting_candidates(client, access_token, zoom_number):
    detail = 'Unable to retrieve Zoom meeting.'
    now = datetime.now(UTC)
    candidates, expanded = [], set()
    page = ''
    while True:
        params = dict(type='scheduled', page_size=300)
        if page:
            params['next_page_token'] = page
        payload = await _load_zoom_resource(client, access_token, 'users/me/meetings', detail, params=params)
        meetings = payload.get('meetings')
        if not isinstance(meetings, list) or not all(isinstance(meeting, dict) for meeting in meetings):
            raise HTTPException(502, detail=detail)
        for meeting in meetings:
            api_meeting_id = _zoom_number(meeting.get('id'))
            number = _zoom_number(meeting.get('pmi') or meeting.get('id'))
            if (api_meeting_id is None or number != zoom_number or meeting.get('type') not in (2, 8)
                    or meeting.get('status') == 'deleted'):
                continue
            recurring = meeting['type'] == 8
            if recurring:
                if api_meeting_id in expanded:
                    continue
                expanded.add(api_meeting_id)
                meeting = await _load_zoom_resource(client, access_token, f'meetings/{api_meeting_id}', detail)
                occurrences = meeting.get('occurrences')
                if not isinstance(occurrences, list) or not all(isinstance(item, dict) for item in occurrences):
                    raise HTTPException(502, detail=detail)
            else:
                occurrences = [dict(start_time=meeting.get('start_time'), occurrence_id=None)]
            title = meeting.get('topic')
            if not isinstance(title, str):
                raise HTTPException(502, detail=detail)
            for occurrence in occurrences:
                start_time = _zoom_time(occurrence.get('start_time'))
                occurrence_id = occurrence.get('occurrence_id')
                if (start_time is None or start_time <= now
                        or (recurring and (occurrence.get('status') != 'available'
                                           or not isinstance(occurrence_id, str) or not occurrence_id.strip()))):
                    continue
                candidates.append(dict(title=title, start_time=start_time, zoom_number=number,
                                       api_meeting_id=api_meeting_id, occurrence_id=occurrence_id))
        page = payload.get('next_page_token', '')
        if not isinstance(page, str):
            raise HTTPException(502, detail=detail)
        if not page:
            break
    return sorted(candidates, key=lambda candidate: candidate['start_time'])


async def load_zoom_registration_meeting(client, access_token, issuer_user_id, zoom_number, api_meeting_id, occurrence_id=None):
    meeting = await _load_zoom_resource(
        client, access_token, f'meetings/{api_meeting_id}', 'Unable to retrieve Zoom meeting.',
        params=dict(occurrence_id=occurrence_id) if occurrence_id is not None else None,
        unavailable=(400, 404) if occurrence_id is not None else (404,),
    )
    start_time = _zoom_time(meeting.get('start_time'))
    if (_zoom_number(meeting.get('id')) != api_meeting_id or meeting.get('host_id') != issuer_user_id
            or _zoom_number(meeting.get('pmi') or meeting.get('id')) != zoom_number
            or meeting.get('type') not in (2, 8) or meeting.get('status') == 'deleted'
            or start_time is None or start_time <= datetime.now(UTC)):
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    if occurrence_id is None and 'occurrences' in meeting:
        raise HTTPException(422, detail='An explicit Zoom occurrence selection is required.')
    join_url = meeting.get('join_url')
    if not isinstance(join_url, str) or not join_url.strip():
        raise HTTPException(502, detail='Unable to retrieve Zoom meeting.')
    return dict(zoom_number=zoom_number, api_meeting_id=api_meeting_id, occurrence_id=occurrence_id,
                scheduled_time=start_time, join_url=join_url)


async def load_zoom_past_session(client, access_token, uuid):
    detail = 'Unable to retrieve Zoom session.'
    session = await _load_zoom_resource(client, access_token, 'past_meetings/' + _zoom_uuid_path(uuid), detail,
                                       unavailable=(404,))
    number = _zoom_number(session.get('id'))
    start_time, end_time = (_zoom_time(session.get(field)) for field in ('start_time', 'end_time'))
    if (number is None or start_time is None or end_time is None
            or any(not isinstance(session.get(field), str) or not session[field].strip() for field in ('uuid', 'host_id'))):
        raise HTTPException(502, detail=detail)
    return dict(uuid=session['uuid'], id=number, host_id=session['host_id'], start_time=start_time, end_time=end_time)


async def load_zoom_past_sessions(client, access_token, issuer_user_id, zoom_number):
    now = datetime.now(UTC)
    year, month = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    start = now.replace(year=year, month=month, day=min(now.day, monthrange(year, month)[1]))
    detail = 'Unable to list Zoom sessions.'
    payload = await _load_zoom_resource(client, access_token, f'past_meetings/{zoom_number}/instances', detail,
                                       params={'from': start.date().isoformat(), 'to': now.date().isoformat()})
    meetings = payload.get('meetings')
    if not isinstance(meetings, list) or not all(isinstance(meeting, dict) for meeting in meetings):
        raise HTTPException(502, detail=detail)
    sessions = []
    for meeting in meetings:
        instant = _zoom_time(meeting.get('start_time'))
        uuid = meeting.get('uuid')
        if instant is None or not isinstance(uuid, str) or not uuid.strip():
            raise HTTPException(502, detail=detail)
        if not start <= instant <= now:
            continue
        session = await load_zoom_past_session(client, access_token, uuid)
        if (session['uuid'] == uuid and session['id'] == zoom_number and session['host_id'] == issuer_user_id
                and start <= session['start_time'] <= now):
            sessions.append({field: session[field] for field in ('uuid', 'start_time', 'end_time')})
    return sorted(sessions, key=lambda session: session['start_time'])


async def load_zoom_meeting_summary(client, access_token, uuid):
    detail = 'Unable to retrieve Zoom summary.'
    summary = await _load_zoom_resource(client, access_token, 'meetings/' + _zoom_uuid_path(uuid) + '/meeting_summary',
                                       detail, unavailable=(404,))
    if summary.get('meeting_uuid') != uuid:
        raise HTTPException(502, detail=detail)
    return summary
