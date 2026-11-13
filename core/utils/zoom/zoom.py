"""Load Zoom meeting resources and save their transcript sources."""

import os
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
import httpx
from fastapi import HTTPException


def validate_zoom_number(zoom_number):
    """Return a positive integer with at most 11 digits, rejecting booleans and other types."""
    if type(zoom_number) is not int or not 0 < zoom_number < 10**11:
        raise HTTPException(422, detail='zoom_number must be a positive integer with at most 11 digits.')
    return zoom_number


def _zoom_number(value):
    """
    Converting a Zoom number.
    Return out of bound numbers to be None.
    """
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 19:
        number = int(value)
    else:
        number = value

    if type(number) is int and 0 < number < 2 ** 63:
        return number
    else:
        return None


def _zoom_time(value):
    """Convert a time with timezone in string to datetime type and convert timezone to UTC."""
    try:
        # Parse a string in ISO 8601 format in to a Python datatime type.
        instant = datetime.fromisoformat(value) if isinstance(value, str) else None
        # The datetime instance must contain a timezone field. Convert to UTC.
        return instant.astimezone(UTC) if instant is not None and instant.utcoffset() is not None else None
    except (ValueError, OverflowError):
        return None


def _zoom_uuid_path(uuid):
    """Encode uuid path for spcial characters."""
    # The safe field excludes special characters to be encoded. We exclude nothing.
    encoded = quote(uuid, safe='')
    # Zoom documentation requires double encoding if UUID begins with '/' or contains '//'.
    return quote(encoded, safe='') if uuid.startswith('/') or '//' in uuid else encoded


def _previous_month_start(now):
    """Calculate the starting second of the previous month."""
    year, month = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    return now.replace(year=year, month=month, day=1, hour=0, minute=0, second=0, microsecond=0)


async def _load_zoom_scheduled_meeting(client, access_token, issuer_user_id, zoom_number, occurrence_id=None):
    """Retrieve one non-PMI scheduled meeting/recurrent meetings owned by the connected Zoom user."""
    detail = 'Error in retrieving Zoom meeting.'
    try:
        response = await client.get(
            f'https://api.zoom.us/v2/meetings/{zoom_number}',
            headers={'Authorization': 'Bearer ' + access_token},
            params=dict(show_previous_occurrences='true') | (
                dict(occurrence_id=occurrence_id) if occurrence_id is not None else {}),
        )
    # Error handling before gettig the target meeting.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail=detail) from None
    if response.status_code == 401:
        raise HTTPException(403, detail='Zoom authorization required.')
    if response.status_code == 404 or (response.status_code == 400 and occurrence_id is not None):
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    if response.status_code != 200:
        raise HTTPException(502, detail=detail)
    try:
        meeting = response.json()
    except ValueError:
        raise HTTPException(502, detail=detail) from None
    if not isinstance(meeting, dict) or not isinstance(meeting.get('settings', {}), dict):
        raise HTTPException(502, detail=detail)
    
    # Cannot use PMI.
    if meeting.get('settings', {}).get('use_pmi'):
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    
    # Verify ownership by host ID and make sure meeting ID match.
    # Type 2 means one-time scheduled meeting and Type 8 means scheduled recurrent meetings. Only these two are valid.
    if (_zoom_number(meeting.get('id')) != zoom_number or meeting.get('host_id') != issuer_user_id
            or meeting.get('type') not in (2, 8) or meeting.get('status') == 'deleted'):
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    return meeting


async def load_zoom_meeting_candidates(client, access_token, issuer_user_id, zoom_number):
    """Return scheduled times since the start of last month for the host's non-PMI Zoom meetings."""
    detail = 'Error in retrieving Zoom meeting.'
    meeting = await _load_zoom_scheduled_meeting(client, access_token, issuer_user_id, zoom_number)
    start = _previous_month_start(datetime.now(UTC))

    # Get the meeting title from Zoom for frontend display.
    title = meeting.get('topic')
    if not isinstance(title, str):
        raise HTTPException(502, detail=detail)

    # type 8 means a recurrent meeting.
    recurring = meeting['type'] == 8
    # List individual future occurrences for recurrent meetings.
    occurrences = (meeting.get('occurrences') if recurring else
                   [dict(start_time=meeting.get('start_time'), occurrence_id=None)])
    if not isinstance(occurrences, list) or not all(isinstance(item, dict) for item in occurrences):
        raise HTTPException(502, detail=detail)
    candidates = []
    for occurrence in occurrences:
        start_time = _zoom_time(occurrence.get('start_time'))
        occurrence_id = occurrence.get('occurrence_id')
        # Meeting must be after the beginning of the previous month.
        if (start_time is None or start_time < start
                or (recurring and (occurrence.get('status') != 'available'
                                   or not isinstance(occurrence_id, str) or not occurrence_id.strip()))):
            continue
        candidates.append(dict(title=title, start_time=start_time, zoom_number=zoom_number,
                               occurrence_id=occurrence_id))
    # Return by ascending start time.
    return sorted(candidates, key=lambda candidate: candidate['start_time'])


async def load_zoom_registration(client, access_token, issuer_user_id, zoom_number, occurrence_id=None):
    """Check a selected meeting's host and schedule, then return its registration fields."""
    meeting = await _load_zoom_scheduled_meeting(client, access_token, issuer_user_id, zoom_number, occurrence_id)
    # Reject when not passing a particular occurrence ID but get a recurrent meeting.
    if occurrence_id is None and (meeting['type'] == 8 or 'occurrences' in meeting):
        raise HTTPException(422, detail='An explicit Zoom occurrence selection is required for a recurrent meeting.')
    # The other way is also rejected when an occurence ID is specified but the meeting is not reccurrent.
    if occurrence_id is not None and meeting['type'] != 8:
        raise HTTPException(422, detail='Zoom meeting is not recurrent but occurrence ID is specified.')

    # Check starting time is greater than the beginning of the previous month.
    start_time = _zoom_time(meeting.get('start_time'))
    if start_time is None or start_time < _previous_month_start(datetime.now(UTC)):
        raise HTTPException(422, detail='Zoom meeting is unavailable.')

    # Meeting should have a valid join URL.
    join_url = meeting.get('join_url')
    if not isinstance(join_url, str) or not join_url.strip():
        raise HTTPException(502, detail='Unable to retrieve Zoom meeting.')
    return dict(zoom_number=zoom_number, occurrence_id=occurrence_id,
                scheduled_time=start_time, join_url=join_url)


async def load_zoom_past_session(client, access_token, search_uuid):
    """Fetch one completed session's UUID, room number, host, and start/end times."""
    detail = 'Error in retrieving Zoom session.'
    try:
        response = await client.get(
            'https://api.zoom.us/v2/past_meetings/' + _zoom_uuid_path(search_uuid),
            headers={'Authorization': 'Bearer ' + access_token},
            params=None,
        )
    # Error handling before extracting the target session.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail=detail) from None
    if response.status_code == 401:
        raise HTTPException(403, detail='Zoom authorization required.')
    if response.status_code == 404:
        raise HTTPException(422, detail='Zoom meeting is unavailable.')
    if response.status_code != 200:
        raise HTTPException(502, detail=detail)
    try:
        session = response.json()
    except ValueError:
        raise HTTPException(502, detail=detail) from None
    if not isinstance(session, dict):
        raise HTTPException(502, detail=detail)

    # Make sure UUID matches.
    return_uuid = session.get('uuid')
    if not isinstance(return_uuid, str) or not return_uuid == search_uuid:
        raise HTTPException(422, detail='Zoom meeting is unavailable.')

    host_id = session.get('host_id')
    id = _zoom_number(session.get('id'))
    start_time, end_time = (_zoom_time(session.get(field)) for field in ('start_time', 'end_time'))
    # Check other fields.
    if (id is None or start_time is None or end_time is None
            or not isinstance(host_id, str) or not host_id.strip()):
        raise HTTPException(502, detail=detail)
    return dict(uuid=return_uuid, id=id, host_id=host_id, start_time=start_time, end_time=end_time)


async def load_zoom_past_sessions(client, access_token, issuer_user_id, zoom_number):
    """
    List the connected host's completed meeting sessions since the start of last month.
    Return each session's UUID, meeting start time, and meeting end time.
    """
    detail = 'Error in listing Zoom sessions.'
    now = datetime.now(UTC)
    start = _previous_month_start(now)
    # Retrieve completed meetings with matching Zoom number from the start of last month to function call time.
    try:
        response = await client.get(
            f'https://api.zoom.us/v2/past_meetings/{zoom_number}/instances',
            headers={'Authorization': 'Bearer ' + access_token},
            params={'from': start.date().isoformat(), 'to': now.date().isoformat()},
        )
    # Error handling before extracting the meetings field.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail=detail) from None
    if response.status_code == 401:
        raise HTTPException(403, detail='Zoom authorization required.')
    if response.status_code != 200:
        raise HTTPException(502, detail=detail)
    try:
        payload = response.json()
    except ValueError:
        raise HTTPException(502, detail=detail) from None
    if not isinstance(payload, dict):
        raise HTTPException(502, detail=detail)
    meetings = payload.get('meetings')
    if not isinstance(meetings, list) or not all(isinstance(meeting, dict) for meeting in meetings):
        raise HTTPException(502, detail=detail)

    # List all valid meeting sessions.
    sessions = []
    for meeting in meetings:
        start_time = _zoom_time(meeting.get('start_time'))
        uuid = meeting.get('uuid')
        # Double-check start time.
        if start_time is None or not isinstance(uuid, str) or not uuid.strip():
            raise HTTPException(502, detail=detail)
        if not start <= start_time <= now:
            continue
        # Verify each session's host before appending.
        session = await load_zoom_past_session(client, access_token, uuid)
        if session['host_id'] == issuer_user_id:
            sessions.append({field: session[field] for field in ('uuid', 'start_time', 'end_time')})
    # Return with ascending start time.
    return sorted(sessions, key=lambda session: session['start_time'])


async def load_zoom_meeting_summary(client, access_token, uuid):
    """Fetch Zoom's summary for the exact completed session selected by UUID."""
    detail = 'Error retrieving Zoom summary.'

    # Request for Zoom meeting summary by UUID.
    # We'll refer it as the "transcript" in the database to distinguish between our model-generated summary.
    try:
        response = await client.get(
            'https://api.zoom.us/v2/meetings/' + _zoom_uuid_path(uuid) + '/meeting_summary',
            headers={'Authorization': 'Bearer ' + access_token},
            params=None,
        )
    # Error handling before the getting summary response.
    except httpx.TimeoutException:
        raise HTTPException(504, detail='Zoom request timed out.') from None
    except (httpx.RequestError, httpx.InvalidURL, ValueError):
        raise HTTPException(502, detail=detail) from None
    if response.status_code == 401:
        raise HTTPException(403, detail='Zoom authorization required.')
    if response.status_code == 404:
        raise HTTPException(422, detail='Zoom summary is unavailable.')
    if response.status_code != 200:
        raise HTTPException(502, detail=detail)

    # Get the summary
    try:
        summary = response.json()
    except ValueError:
        raise HTTPException(502, detail=detail) from None
    if not isinstance(summary, dict):
        raise HTTPException(502, detail=detail)
    
    # A recurring meeting must not return a summary belonging to a different session.
    if summary.get('meeting_uuid') != uuid:
        raise HTTPException(502, detail=detail)
    return summary


def save_zoom_transcript(directory, meeting_id, content):
    """Replace the source file atomically so readers cannot see partially written content."""
    # Create the folder to store all transcripts if doesn't exist.
    directory.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # Write to a temporary file and do not delete after closing it.
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory, delete=False) as transcript:
            # Get the name of the tmp file and convert to path, then write to that file.
            temporary = transcript.name
            temporary = Path(temporary)
            transcript.write(content)
        # Move the tmp file to the final file.
        os.replace(temporary, directory / f'{meeting_id}.md')
    finally:
        # A failed write or replacement must not leave a temporary source file behind.
        if temporary is not None:
            temporary.unlink(missing_ok=True)
