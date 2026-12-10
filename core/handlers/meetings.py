"""Expose accessible meeting metadata, summaries, and linked-task visibility changes."""

from fastapi import HTTPException, Request
import asyncio
import json
import logging
import os
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from starlette.responses import JSONResponse, Response
from utils.common.credential import validate_api_request
from utils.common.verify import validate_id
from utils.information.members import can_view, parse_visibility, require_edit, validate_member, validate_visibility
from utils.db.organizations import lock_organization
from utils.db.members import list_organization_members
from utils.db.users import load_users
from utils.db.tasks import (load_organization_tasks, load_meeting_related_tasks, insert_manual_snapshot,
                            insert_task, load_task_detail)
from utils.db.meetings import (load_organization_meetings, delete_meeting,
                               load_meeting_row, set_zoom_transcript_status, set_meeting_summary_status)
from utils.information.tasks import eligible_assignees, load_assignee_roles, prepare_task_visibility
from utils.information.meetings import (validate_read_meeting, validate_change_meeting, load_meeting_summary,
                                        validate_summary_submission, prepare_summary_result,
                                        change_meeting_visibility, select_proposed_tasks, validate_meeting_access)
from utils.harness.summary import run_summary_agent
from utils.common.guards import claim_meeting_guard, shield_operation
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
                    for meeting in meetings if can_view(role['role_id'], meeting['meeting_visibility'])]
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
            if not can_view(role['role_id'], task['task_visibility']):
                continue
            item = {key: task[key] for key in task_keys}
            tasks.append(item)
            created_count += task['created_by_meeting']
        detail['applied_tasks'] = tasks
        detail['tasks_created_count'] = created_count
        detail['tasks_updated_count'] = len(tasks) - created_count

        # Get and append the meeting's summary to the return.
        summary = (await load_meeting_summary(meeting_id) if meeting['summary_status'] == 'ready'
                   else dict.fromkeys(('topics', 'decisions', 'people_mentioned', 'proposed_tasks')))
        proposal_keys = ('proposed_task_id', 'task_name', 'due_date', 'assignees')
        summary['proposed_tasks'] = [{key: item[key] for key in proposal_keys}
                                     for item in summary['proposed_tasks'] or []]
        detail = detail | summary
    return detail


async def handle_preview_meeting_visibility(request: Request):
    """Preview only changes to linked tasks the caller can see."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    visibility = parse_visibility(args, 'meeting_visibility')
    async with request.app.state.pool.connection() as connection:
        meeting, member = await validate_read_meeting(connection, user_id, meeting_id)
        require_edit(member, 'can_edit_meeting')
        require_edit(member, 'can_edit_task')
        org_id = meeting['org_id']
        await validate_visibility(connection, org_id, member, visibility)
        tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id,
                                              visible_role_id=member['role_id'])
        modified_tasks = []
        for task in tasks:
            if task['task_visibility'] == visibility:
                continue
            _, removed = await prepare_task_visibility(connection, org_id, task, visibility)
            modified_tasks.append(dict(task_id=task['task_id'], task_name=task['task_name'],
                                       task_status=task['status'], task_visibility=visibility,
                                       removed_assignees=await load_users(connection, removed)))
    return dict(modified_tasks=modified_tasks)


async def handle_change_meeting_visibility(request: Request):
    """Change meeting and selected linked-task visibility atomically."""
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    org_id = validate_id(args.get('org_id'), 'org_id')
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    visibility = parse_visibility(args, 'meeting_visibility')
    apply = args.get('apply_to_linked_tasks', False)
    if type(apply) is not bool:
        raise HTTPException(422, detail='apply_to_linked_tasks must be a boolean.')

    history_ids = []
    with ExitStack() as claims:
        async with request.app.state.pool.connection() as connection:
            meeting, member = await validate_change_meeting(connection, user_id, org_id, meeting_id)
            if apply:
                require_edit(member, 'can_edit_task')
            await validate_visibility(connection, org_id, member, visibility)
            changed = await change_meeting_visibility(connection, request, claims, meeting, visibility)
            if apply:
                tasks = await load_organization_tasks(connection, org_id, meeting_id=meeting_id,
                                                      visible_role_id=member['role_id'])
                for task in tasks:
                    if task['task_visibility'] == visibility:
                        continue
                    current = await load_task_detail(connection, task['task_id'])
                    snapshot, _ = await prepare_task_visibility(connection, org_id, current, visibility)
                    history_ids.append(await insert_manual_snapshot(connection, task['task_id'], user_id, snapshot))
            if not changed and not history_ids:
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
    with claim_meeting_guard(request, meeting_id):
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
    """Publish the validated summary and proposals without creating tasks."""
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

    with claim_meeting_guard(request, meeting_id):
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
            await validate_meeting_access(connection, user_id, meeting, edit=True)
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
            if result['meeting_id'] != meeting_id:
                raise ValueError('Summary references another meeting.')

            async with pool.connection() as connection:
                # Acquire lock when updating tasks and meeting rows.
                await lock_organization(connection, meeting['org_id'])
                # Get the final summary.
                members = await list_organization_members(connection, meeting['org_id'])
                summary = prepare_summary_result(result, members)
                # Save the summary.
                await shield_operation(summary_folder_path.mkdir, parents=True, exist_ok=True)
                await shield_operation(summary_path.write_text,
                                                    json.dumps(summary, ensure_ascii=False), encoding='utf-8')
                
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
    return Response(status_code=204)


async def handle_read_proposed_task(request: Request):
    parsed = await validate_api_request(request)
    args = parsed['args']
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    proposal_id = validate_id(args.get('proposed_task_id'), 'proposed_task_id')
    async with request.app.state.pool.connection() as connection:
        meeting, _ = await validate_read_meeting(connection, parsed['user_id'], meeting_id)
        proposal, = await select_proposed_tasks(meeting, [proposal_id])
    return dict(overview=proposal['overview'], to_dos=proposal['to_dos'])


async def handle_apply_proposed_tasks(request: Request):
    parsed = await validate_api_request(request)
    user_id, args = parsed['user_id'], parsed['args']
    meeting_id = validate_id(args.get('meeting_id'), 'meeting_id')
    visibility = parse_visibility(args, 'task_visibility')
    supplied_ids = args.get('proposed_task_ids')
    if not isinstance(supplied_ids, list) or not supplied_ids:
        raise HTTPException(422, detail='proposed_task_ids must be a nonempty ID list.')
    proposal_ids = list(dict.fromkeys(validate_id(value, 'proposed_task_id') for value in supplied_ids))

    pool = request.app.state.pool
    async with pool.connection() as connection:
        meeting = await load_meeting_row(connection, meeting_id)
        if meeting is None:
            raise HTTPException(422, detail='Requested item is unavailable.')
        org_id = meeting['org_id']
        await lock_organization(connection, org_id)
        meeting, member = await validate_read_meeting(connection, user_id, meeting_id)
        require_edit(member, 'can_edit_task')
        await validate_visibility(connection, org_id, member, visibility)
        proposals = await select_proposed_tasks(meeting, proposal_ids)
        roles = await load_assignee_roles(connection, org_id, {
            person['user_id'] for proposal in proposals for person in proposal['assignees']
        })
        created = []
        for proposal in proposals:
            assignees = eligible_assignees([person['user_id'] for person in proposal['assignees']], roles, visibility)
            due_date = date.fromisoformat(proposal['due_date']) if proposal['due_date'] is not None else None
            snapshot = dict(task_name=proposal['task_name'], overview=proposal['overview'], to_dos=proposal['to_dos'],
                            status='incomplete', task_visibility=visibility, due_date=due_date, assignees=assignees)
            created.append(await insert_task(connection, org_id, True, meeting_id, snapshot))
    await embed_index_task_history(pool, request.app.state.search, [row['task_history_id'] for row in created])
    return JSONResponse(dict(task_ids=[row['task_id'] for row in created]), status_code=201)
