"""Read optional summary artifacts and filter diagnostics using authorized task IDs."""

import json
import os
from asyncio import to_thread
from pathlib import Path


def filter_not_applied(entries, accessible_task_ids):
    """Order diagnostics and omit task entries absent from the caller-authorized ID set."""
    if entries is None:
        return None
    accessible_task_ids = set(accessible_task_ids)
    # Boolean sort keys place missing names and IDs after available values.
    return sorted(
        (entry for entry in entries if entry['task_id'] is None or entry['task_id'] in accessible_task_ids),
        key=lambda entry: (entry['task_name'] is None, entry['task_name'] or '', entry['message'],
                           entry['task_id'] is None, entry['task_id'] or 0),
    )


async def load_meeting_summary(meeting_id):
    """Read optional summary fields, retaining valid siblings of malformed fields."""
    summary = dict.fromkeys(('topics', 'decisions', 'people_mentioned', 'error_reason', 'not_applied'))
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
    for field in ('topics', 'decisions', 'people_mentioned'):
        value = content.get(field)
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            summary[field] = value
    error_reason = content.get('error_reason')
    if isinstance(error_reason, str):
        summary['error_reason'] = error_reason
    entries = content.get('not_applied')
    if isinstance(entries, list) and all(
        isinstance(entry, dict) and {'task_id', 'task_name', 'message'} <= entry.keys()
        and (entry['task_id'] is None or type(entry['task_id']) is int)
        and (entry['task_name'] is None or isinstance(entry['task_name'], str))
        and isinstance(entry['message'], str) for entry in entries
    ):
        summary['not_applied'] = [{key: entry[key] for key in ('task_id', 'task_name', 'message')} for entry in entries]
    return summary
