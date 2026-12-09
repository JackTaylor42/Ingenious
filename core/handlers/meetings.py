"""Expose accessible meeting metadata, summaries, and linked-task visibility changes."""

from fastapi import HTTPException, Request
import asyncio
import json
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from starlette.responses import Response
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.information.members import Role, can_view, validate_member, validate_executive
from utils.db.organizations import lock_organization
from utils.db.members import list_organization_members
from utils.db.users import load_users
from utils.db.tasks import (load_organization_tasks, load_meeting_related_tasks, insert_manual_snapshot,
                            insert_task, load_task_detail)
from utils.db.meetings import (load_organization_meetings, set_meeting_visibility, delete_meeting,
                               load_meeting_row, set_zoom_transcript_status, set_meeting_summary_status)
from utils.information.tasks import visibility_effects
from utils.information.meetings import (validate_read_meeting, validate_change_meeting, load_meeting_summary,
                                        validate_summary_submission, prepare_summary_result)
from utils.harness.summary import run_summary_agent
from utils.common.guards import shield_operation
from utils.search.indexing import embed_index_task_history, publish_keyword_changes


logger = logging.getLogger(__name__)


async def handle_list_meetings(request: Request):
    """Return currently accessible meeting metadata in descending meeting-time order."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')

    async with request.app.state.pool.connection() as connection:
        # Get the caller's position (role) and check if the caller is a member of this org.
        role = await validate_member(connection, org_id, user_id)
        
        # select only the keys needed to display on the main meeting screen.
        meeting_keys = ('meeting_id', 'meeting_title', 'meeting_time', 'meeting_visibility',
                        'has_happened', 'transcript_status', 'summary_status', 'registered_by')
        meetings = await load_organization_meetings(connection, org_id)
        # List of dict, each dict represent a meeting that the user's role can view.
        meetings = [{key: meeting[key] for key in meeting_keys}
                    for meeting in meetings if can_view(role, meeting['meeting_visibility'])]
    return dict(meetings=meetings)


async def handle_read_meeting(request: Request):
    """Combine accessible meeting metadata, current task outcomes, and optional summary fields."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')

    async with request.app.state.pool.connection() as connection:
        # Get the caller's position (role) and check if the caller is a member of this org.
        # Return the meeting and check if the meeting belongs to the org.
        # User belongs to the org && meeting belongs to the org => user can read the meeting.
        meeting, role = await validate_read_meeting(connection, user_id, meeting_id)
        # Visibility is checked by the read helper before any linked information is returned.
        
        # Keys for meeting details except for the summary-extracted items.
        meeting_keys = ('meeting_id', 'meeting_title', 'meeting_time', 'meeting_visibility',
                        'has_happened', 'transcript_status', 'summary_status', 'registered_by',
                        'meeting_zoom_number', 'meeting_zoom_link')
        detail = {key: meeting[key] for key in meeting_keys}

        # Load related tasks.
        linked_tasks = await load_meeting_related_tasks(connection, meeting_id)
        tasks = []
        created_count = 0
        # Keys for brief task info.
        task_keys = ('task_id', 'task_history_id', 'task_name',
                     'status', 'due_date', 'assignees')
        # Check visibility for all tasks.
        for task in linked_tasks:
            if not can_view(role, task['task_visibility']):
                continue
            item = {key: task[key] for key in task_keys}
            tasks.append(item)
            created_count += task['created_by_meeting']
        detail['tasks'] = tasks
        detail['tasks_created_count'] = created_count
        detail['tasks_updated_count'] = len(tasks) - created_count

        # Get and append the meeting's summary to the return.
        summary = await load_meeting_summary(meeting_id)
        detail = detail | summary
    return detail


async def handle_preview_meeting_visibility(request: Request):
    """Preview changed linked-task visibility and removed assignees without changing DB."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    meeting_visibility = args.get('meeting_visibility')
    if meeting_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='meeting_visibility must be all or executives.')

    async with request.app.state.pool.connection() as connection:
        # Get the caller's position (role) and check if the caller is an executive/leader of this org.
        # Return the meeting and check if the meeting belongs to the org.
        # User belongs to the org && meeting belongs to the org => user can read the meeting.
        meeting, role = await validate_read_meeting(connection, user_id, meeting_id)
        if role < Role.Executive:
            raise HTTPException(422, detail='Executive or Leader authority is required.')
        org_id = meeting['org_id']
        # Get all meeting's related tasks.

        tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id)
        modified_tasks = []
        for task in tasks:
            # Skip when task visibility is already the target visibility.
            task_visibility = task['task_visibility']
            if task_visibility == meeting_visibility:
                continue
            # Get the list of removed user IDs.
            removed = await visibility_effects(
                connection, org_id, task['assignees'],
                task_visibility, meeting_visibility
            )
            modified_tasks.append(dict(
                task_id=task['task_id'],
                task_name=task['task_name'],
                task_status=task['status'],
                task_visibility=meeting_visibility,
                # Get removed users' information
                removed_assignees=await load_users(connection, removed)
            ))
    return dict(modified_tasks=modified_tasks)


async def handle_change_meeting_visibility(request: Request):
    """Apply visibility changes and index any resulting task snapshots."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    meeting_visibility = args.get('meeting_visibility')
    if meeting_visibility not in ('all', 'executives'):
        raise HTTPException(422, detail='meeting_visibility must be all or executives.')
    apply_to_linked_tasks = args.get('apply_to_linked_tasks', False)
    if type(apply_to_linked_tasks) is not bool:
        raise HTTPException(422, detail='apply_to_linked_tasks must be a boolean.')
    
    history_ids = []
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        # Check that caller is an executive/leader of this org.
        # Return the meeting and check if the meeting belongs to the org.
        # User belongs to the org && meeting belongs to the org => user can read the meeting.        
        meeting = await validate_change_meeting(connection, user_id, org_id, meeting_id)

        # Check if anything has changed from this request. Start with if the visibility has changed.
        changed = meeting['meeting_visibility'] != meeting_visibility
        # Keys for task full infos.
        task_keys = (
            'task_id', 'task_name', 'status', 'task_visibility',
            'overview', 'due_date', 'to_dos', 'assignees',
        )
        if apply_to_linked_tasks:
            # Load tasks related to this meeting.
            tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id)
            for task in tasks:
                # Skip if the task visibility is already equal to the target visibility.
                task_visibility = task['task_visibility']
                if task_visibility == meeting_visibility:
                    continue
                # Get removed assignees' IDs.
                removed = await visibility_effects(
                    connection, org_id, task['assignees'],
                    task_visibility, meeting_visibility,
                )
                # Get the full task info and change assignees to the modified version.
                task = await load_task_detail(connection, task['task_id'])
                if task is None or task['org_id'] != org_id:
                    raise HTTPException(422, detail='Requested item is unavailable.')
                snapshot = {key: task[key] for key in task_keys}
                snapshot['task_visibility'] = meeting_visibility
                snapshot['assignees'] = [user_id for user_id in task['assignees'] if user_id not in removed]
                # Insert the new task history with caller as the editor
                history_ids.append(await insert_manual_snapshot(connection, snapshot['task_id'], user_id, snapshot))
                # Any task reassignment is marked as a change
                changed = True

        # Finally, set the visibility of the meeting.
        if meeting['meeting_visibility'] != meeting_visibility:
            await set_meeting_visibility(connection, meeting_id, meeting_visibility)
        # Error if nothing this function changes no meeting/task status.
        if not changed:
            raise HTTPException(409, detail='Meeting and linked task visibility are unchanged.')
    if history_ids:
        await embed_index_task_history(request.app.state.pool, request.app.state.search, history_ids)
    return Response(status_code=204)


async def handle_delete_meeting(request: Request):
    """Delete a meeting and remove its Tantivy entries while preserving task histories."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    org_id = validate_id(args.get('org_id'), 'org_id')
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    async with request.app.state.pool.connection() as connection:
        # One change related to an org at a time.
        # Check that caller is an executive/leader of this org.
        # Return the meeting and check if the meeting belongs to the org.
        # User belongs to the org && meeting belongs to the org => user can read the meeting.
        await validate_change_meeting(connection, user_id, org_id, meeting_id)
        transcript_directory = os.environ.get('TRANSCRIPT_DIRECTORY')
        summary_directory = os.environ.get('SUMMARY_DIRECTORY')
        if not transcript_directory or not transcript_directory.strip() or not summary_directory or not summary_directory.strip():
            raise HTTPException(500, detail='Internal server error.')
        await delete_meeting(connection, meeting_id)
    # Clear Tantivy indexing.
    await publish_keyword_changes(request.app.state.search, [meeting_id], [], [])
    core = Path(__file__).resolve().parents[1]
    # Remove summary files.
    await shield_operation((core / transcript_directory / f'{meeting_id}.md').unlink, missing_ok=True)
    await shield_operation((core / summary_directory / f'{meeting_id}.json').unlink, missing_ok=True)
    return Response(status_code=204)


async def handle_generate_meeting_summary(request: Request):
    """Extract meeting tasks and index their committed first snapshots."""
    parsed = await validate_api_request(request)
    user_id, meeting_id = parsed['user_id'], parsed['args'].get('meeting_id')
    # Python int has larger range than postgres. Validate the id is not out of the postgres int's bound.
    validate_id(meeting_id, 'meeting_id')
    # Front end need to pass timezone for date conversion.
    timezone = parsed['args'].get('timezone')
    if not isinstance(timezone, str) or not timezone.strip():
        raise HTTPException(422, detail='timezone must be a valid IANA timezone name.')
    try:
        timezone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, detail='timezone must be a valid IANA timezone name.') from None

    # Make sure no other request is also processing the same meeting.
    guards = request.app.state.meeting_guards
    if meeting_id in guards:
        raise HTTPException(409, detail='Meeting processing is already in progress.')
    owner = request.state.request_id
    guards[meeting_id] = owner

    try:
        pool = request.app.state.pool
        # Path to the backend root dir.
        core = Path(__file__).resolve().parents[1]

        transcript_folder_name = os.environ.get('TRANSCRIPT_DIRECTORY')
        if not transcript_folder_name or not transcript_folder_name.strip():
            raise HTTPException(500, detail='Internal server error.')
        transcript_path = core / transcript_folder_name / f'{meeting_id}.md'

        summary_folder_name = os.environ.get('SUMMARY_DIRECTORY')
        if not summary_folder_name or not summary_folder_name.strip():
            raise HTTPException(500, detail='Internal server error.')
        summary_folder_path = core / summary_folder_name
        summary_path = core / summary_folder_name / f'{meeting_id}.json'
        
        # Temporary storage of model-generated unchecked summary.
        tmp_folder_name = os.environ.get("TMP_DATA_DIRECTORY")
        if not tmp_folder_name or not tmp_folder_name.strip():
            raise HTTPException(500, detail='Internal server error.')
        tmp_path = core / tmp_folder_name / 'summary' / f'{meeting_id}.json'
        

        # Check if summary can be processed.
        async with pool.connection() as connection:
            meeting = await load_meeting_row(connection, meeting_id)
            if meeting is None:
                raise HTTPException(422, detail='Requested item is unavailable.')
            # Check that caller is an executive/leader of the org the meeting belongs to.
            await validate_executive(connection, meeting['org_id'], user_id)
            # Make sure the summary has not been processed and transcript is ready.
            # Processing a transcript with existing summary can cause duplicated tasks.
            if meeting['summary_status'] == 'ready':
                raise HTTPException(409, detail='Meeting has already been processed.')
            if meeting['transcript_status'] != 'ready':
                raise HTTPException(422, detail='Meeting transcript is not ready.')

        # Load meeting transcript.
        try:
            # Load transcript in async to prevent blocking event loop.
            transcript = await asyncio.to_thread(transcript_path.read_text, encoding='utf-8')
        # If the transcript isn't available, change the current transcript state to error and raise.
        except (OSError, UnicodeError):
            async with pool.connection() as connection:
                # A return that is not 1 indicates a DB error.
                if await set_zoom_transcript_status(connection, meeting_id, 'error') != 1:
                    raise HTTPException(500, detail='Internal server error.') from None
            raise HTTPException(500, detail='Meeting transcript is unavailable.') from None

        # Get summary from model and apply effects.
        try:
            # Convert meeting date to the caller's timezone.
            meeting_date = meeting['actual_time'].astimezone(timezone).date()
            # Get the organization roster as metadata.
            user_keys = ('user_id', 'user_name', 'first_name', 'last_name')
            async with pool.connection() as connection:
                members = await list_organization_members(connection, meeting['org_id'])
            roster = [{key: member[key] for key in user_keys} for member in members]

            # Run the agent!!! Pass transcript, meeting_id, meeting_date, and the roster to the model.
            await run_summary_agent(request.app.state.summary_runner, transcript, meeting_id, meeting_date, roster)

            # Load the agent-generated temporary json summary and check structure.
            result = json.loads(await asyncio.to_thread(tmp_path.read_text, encoding='utf-8'))
            result = validate_summary_submission(result)

            async with pool.connection() as connection:
                # Acquire lock when updating tasks and meeting rows.
                await lock_organization(connection, meeting['org_id'])
                # Get the final summary.
                members = await list_organization_members(connection, meeting['org_id'])
                applicable, summary = prepare_summary_result(result, members, meeting['meeting_visibility'])
                # Save the summary.
                await shield_operation(summary_folder_path.mkdir, parents=True, exist_ok=True)
                await shield_operation(summary_path.write_text,
                                                    json.dumps(summary, ensure_ascii=False), encoding='utf-8')
                
                # Update applicable tasks by adding the task row and the first task history row.
                history_ids = []
                for task in applicable:
                    stored = await insert_task(connection, meeting['org_id'], True, meeting_id, task)
                    history_ids.append(stored['task_history_id'])
                # Update meeting summary status at last.
                if await set_meeting_summary_status(connection, meeting_id, 'ready') != 1:
                    raise HTTPException(500, detail='Internal server error.')
        except BaseException:
            # Set the meeting summary status to error.
            # Upon database failure, log and do not raise new http errors.
            try:
                async with pool.connection() as connection:
                    if await set_meeting_summary_status(connection, meeting_id, 'error') != 1:
                        raise RuntimeError('Meeting summary status was not saved.')
            except Exception as failure:
                logger.error('Meeting summary error status could not be saved.', extra=dict(operation='meetings/summary',
                             request_id=request.state.request_id, error_type=type(failure).__name__))
            raise
        finally:
            # Close file write.
            try:
                await shield_operation(tmp_path.unlink, missing_ok=True)
            except Exception as error:
                logger.error('Meeting submission cleanup failed.', extra=dict(operation='meetings/summary',
                             request_id=request.state.request_id, error_type=type(error).__name__))
        if history_ids:
            await embed_index_task_history(pool, request.app.state.search, history_ids)
        return Response(status_code=204)
    finally:
        # Release the guard.
        if guards.get(meeting_id) == owner:
            del guards[meeting_id]
