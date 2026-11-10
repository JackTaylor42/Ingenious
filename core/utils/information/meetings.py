"""Read stored summary fields and visibility-skipped tasks without refreshing saved names."""

import json
import os
from asyncio import to_thread
from pathlib import Path
from datetime import date
from fastapi import HTTPException
from utils.db.meetings import load_meeting


async def require_meeting(connection, org_id, meeting_id):
    """Return the meeting in the requested organization or raise the generic unavailable error."""
    meeting = await load_meeting(connection, org_id, meeting_id)
    if meeting is None:
        raise HTTPException(422, detail='Requested item is unavailable.')
    return meeting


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
    task_keys = ('task_name', 'due_date', 'assignees')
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
