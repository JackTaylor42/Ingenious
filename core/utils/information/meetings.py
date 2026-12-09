"""Validate meeting access and read stored summary fields without refreshing saved names."""

import json
import os
from asyncio import to_thread
from pathlib import Path
from datetime import date
from fastapi import HTTPException
from utils.db.meetings import load_meeting_detail, load_meeting_row
from utils.db.organizations import lock_organization
from utils.information.members import validate_member, validate_executive, can_view


async def validate_read_meeting(connection, user_id, meeting_id):
    """Return meeting details and the caller's role."""
    meeting = await load_meeting_detail(connection, meeting_id)
    if meeting is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    role = await validate_member(connection, meeting['org_id'], user_id)
    if not can_view(role, meeting['meeting_visibility']):
        raise HTTPException(422, detail='Requested item is unavailable.')
    return meeting, role


async def validate_change_meeting(connection, user_id, org_id, meeting_id):
    """Lock the supplied organization and return its meeting after checking Executive authority."""
    # Match the item to the locked organization before authorizing any change.
    await lock_organization(connection, org_id)
    meeting = await load_meeting_row(connection, meeting_id)
    if meeting is None or meeting['org_id'] != org_id:
        raise HTTPException(422, detail='Requested item is unavailable.')
    await validate_executive(connection, org_id, user_id)
    return meeting


async def load_meeting_markdown(meeting_id, transcript_directory, start_index=None, end_index=None):
    """Read a saved meeting summary or an exact byte range without changing its text."""
    if not transcript_directory:
        raise FileNotFoundError('Meeting summary directory unavailable')
    # Resolve path.
    path = Path(__file__).resolve().parents[2] / transcript_directory / f'{meeting_id}.md'
    if start_index is None and end_index is None:
        # Put this blocking function to another thread.
        return (await to_thread(path.read_bytes)).decode('utf-8')
    if start_index is None or end_index is None or not 0 <= start_index < end_index:
        raise ValueError('Invalid meeting summary range')

    def read_range():
        """Read only the chosen passage even when the source file is large."""
        with path.open('rb') as source:
            # Go to the start index and read until the end index.
            source.seek(start_index)
            size = end_index - start_index
            data = source.read(size)
        if len(data) != size:
            raise ValueError('Incomplete meeting summary range')
        return data.decode('utf-8')

    return await to_thread(read_range)


def check_summary_people_format(people):
    """Check the fields of a people-related list in the summary."""
    names = ('user_name', 'first_name', 'last_name')
    person_keys = ('user_id', *names)
    return (
        isinstance(people, list) and all(
            isinstance(person, dict) and set(person_keys) == person.keys()
            and type(person['user_id']) is int
            and all(person[name] is None or isinstance(person[name], str) for name in names)
            for person in people
        )
    )


async def load_meeting_summary(meeting_id):
    """Read optional summary fields. Accept and return malformed summary."""
    summary = dict.fromkeys(('topics', 'decisions', 'people_mentioned', 'not_applied'))
    directory = os.environ.get('SUMMARY_DIRECTORY')
    if not directory or not directory.strip():
        return summary
    try:
        # Resolve relative settings against core/, independent of the launch directory.
        path = Path(__file__).resolve().parents[2] / directory / f'{meeting_id}.json'
        # File access blocks, so only the filesystem read leaves the event loop.
        content = json.loads(await to_thread(path.read_text, encoding='utf-8'))
    except (OSError, ValueError):
        return summary
    if not isinstance(content, dict):
        return summary

    for field in ('topics', 'decisions'):
        value = content.get(field)
        # topic and decisions are list of strings
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            summary[field] = value
    task_keys = ('task_name', 'overview', 'to_dos', 'due_date', 'assignees')
    people = content.get('people_mentioned')

    # people is a list of {'user_id': int, 'user_name': str | None, 'first_name: str | None', 'last_name: str| None'}.
    if check_summary_people_format(people):
        summary['people_mentioned'] = people

    # Check not applied tasks.
    entries = content.get('not_applied')
    if isinstance(entries, list):
        valid = True
        for entry in entries:
            if (not isinstance(entry, dict) or set(task_keys) != entry.keys()
                    or not isinstance(entry['task_name'], str) or not entry['task_name'].strip()
                    or not isinstance(entry['overview'], str)
                    or not isinstance(entry['to_dos'], list)
                    or not all(isinstance(step, str) for step in entry['to_dos'])
                    or not isinstance(entry['assignees'], list)):
                valid = False
                break
            # Check due date in valid date YYYY-MM-DD format.
            due_date = entry['due_date']
            if due_date is not None:
                try:
                    valid = (
                        isinstance(due_date, str) and len(due_date) == 10
                        and date.fromisoformat(due_date).isoformat() == due_date
                    )
                except ValueError:
                    valid = False
                if not valid:
                    break
            # Check assignees format.
            assignees = entry['assignees']
            if not check_summary_people_format(assignees):
                valid = False
                break
        if valid:
            summary['not_applied'] = entries
    return summary


def validate_summary_submission(result):
    """Validate the structure and fields of a summary."""
    if (not isinstance(result, dict) or type(result.get('meeting_id')) is not int
            # Check topic and decicions to be list[str]
            or any(not isinstance(result.get(field), list) 
                   or not all(isinstance(item, str) for item in result[field])
                   for field in ('topics', 'decisions'))
            or not isinstance(result.get('people_mentioned'), list)
            or not all(type(user_id) is int for user_id in result['people_mentioned'])
            or not isinstance(result.get('tasks'), list)):
        raise ValueError('Invalid summary submission.')
    
    proposals = []
    # Check each task and append valid ones.
    for task in result['tasks']:
        if (not isinstance(task, dict) or not {'task_name', 'overview', 'to_dos', 'assignees', 'due_date'} == task.keys()
                or not isinstance(task['task_name'], str) or not task['task_name'].strip()
                or not isinstance(task['overview'], str)
                or not isinstance(task['to_dos'], list) or not all(isinstance(step, str) for step in task['to_dos'])
                or not isinstance(task['assignees'], list) or not all(type(assignee) is int for assignee in task['assignees'])):
            raise ValueError('Invalid summary task.')
        
        # Check due date to be string 'YYYY-MM-DD'.
        due_date = task['due_date']
        if due_date is not None:
            if not isinstance(due_date, str) or len(due_date) != 10 or date.fromisoformat(due_date).isoformat() != due_date:
                raise ValueError('Invalid summary task date.')
            due_date = date.fromisoformat(due_date)
        
        proposals.append(dict(task_name=task['task_name'], overview=task['overview'], to_dos=task['to_dos'],
                              assignees=list(dict.fromkeys(task['assignees'])), due_date=due_date,
                              status='incomplete'))

    # Overwite result tasks field to only valid tasks.
    return result | dict(tasks=proposals)


def prepare_summary_result(submission, members, visibility):
    """Prepare a summary file by naming users and checking assignee positions against task visibility."""
    # Add visibility to each task.
    proposals = [task | dict(task_visibility=visibility) for task in submission['tasks']]
    # Full roster keyed by user_id.
    people = {member['user_id']: {key: member[key] for key in ('user_id', 'user_name', 'first_name', 'last_name')}
              for member in members}
    
    mentioned = submission['people_mentioned']
    # Check for people_mentioned users who are not in the organization roster.
    if any(member not in people for member in mentioned) or any(
            assignee not in people for task in proposals for assignee in task['assignees']):
        raise ValueError('Summary references an unavailable organization member.')
    
    # Non-executive member ids.
    ordinary = {member['user_id'] for member in members if member['position'] == 'Member'}
    applicable, skipped = [], []
    for task in proposals:
        # Put to skipped if the meeting is executives-only and task contains non-executives.
        if visibility == 'executives' and ordinary.intersection(task['assignees']):
            assignees = sorted((people[assignee] for assignee in task['assignees']),
                               key=lambda person: (person['first_name'], person['last_name'], person['user_name'], person['user_id']))
            skipped.append(dict(task_name=task['task_name'],
                                overview=task['overview'], to_dos=task['to_dos'],
                                due_date=task['due_date'].isoformat() if task['due_date'] is not None else None,
                                assignees=assignees))
        else:
            applicable.append(task)
    # Only include unapplied tasks to the summary. Applied ones are recorded in task_history.
    summary = dict(topics=submission['topics'], decisions=submission['decisions'],
                   people_mentioned=[people[member] for member in mentioned],
                   not_applied=sorted(skipped, key=lambda task: task['task_name']))
    return applicable, summary
