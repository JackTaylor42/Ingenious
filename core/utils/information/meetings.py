"""Read stored summary fields and visibility-skipped tasks without refreshing saved names."""

import json
import os
from asyncio import to_thread
from pathlib import Path
from datetime import date


# DEPRECATED: Boolean sort keys place missing names and IDs after available values.


async def load_meeting_summary(meeting_id):
    """Read optional summary fields, retaining valid siblings of malformed fields."""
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
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            summary[field] = value
    names = ('user_name', 'first_name', 'last_name')
    person_keys = ('user_id', *names)
    task_keys = ('task_id', 'task_history_id', 'task_name', 'status', 'due_date', 'assignees')
    for field in ('people_mentioned', 'not_applied'):
        entries = content.get(field)
        if not isinstance(entries, list):
            continue
        valid = True
        if field == 'not_applied':
            for entry in entries:
                if (not isinstance(entry, dict) or not set(task_keys) <= entry.keys()
                        or entry['task_id'] is not None or entry['task_history_id'] is not None
                        or not isinstance(entry['task_name'], str) or not entry['task_name'].strip()
                        or entry['status'] != 'incomplete' or not isinstance(entry['assignees'], list)):
                    valid = False
                    break
                due_date = entry['due_date']
                if due_date is not None:
                    try:
                        valid = isinstance(due_date, str) and len(due_date) == 10 and date.fromisoformat(due_date).isoformat() == due_date
                    except ValueError:
                        valid = False
                    if not valid:
                        break
            people = [person for entry in entries for person in entry['assignees']] if valid else []
        else:
            people = entries
        if not valid or any(not isinstance(person, dict) or not set(person_keys) <= person.keys()
                            or type(person['user_id']) is not int
                            or any(person[name] is not None and not isinstance(person[name], str) for name in names)
                            for person in people):
            continue
        summary[field] = ([{key: person[key] for key in person_keys} for person in entries] if field == 'people_mentioned'
                          else [{key: entry[key] for key in task_keys} for entry in sorted(entries, key=lambda entry: entry['task_name'])])
    return summary
