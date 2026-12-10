"""Store chunk ranges and recover selected passages from the original sources."""

import json

from utils.db.tasks import load_task_histories
from utils.information.meetings import load_meeting_markdown
from utils.search.chunking import render_task_snapshot


# Reuse eligibility for both rankings and keyword-hit revalidation.
_ELIGIBLE_CHUNKS = """
WITH scope AS (
    SELECT org_id, role_id FROM belongs WHERE user_id = %s
), filters AS (
    SELECT %s::integer AS org_id, %s::text AS zone,
           %s::date AS creation_start, %s::date AS creation_end,
           %s::date AS due_start, %s::date AS due_end, %s::integer[] AS assignees
), eligible AS (
    SELECT 'meeting' AS source_type, chunk.meeting_id AS parent_id, chunk.chunk_id,
           chunk.start_index, chunk.end_index, chunk.heading, chunk.subheading,
           chunk.embedding, NULL::integer AS task_id, NULL::integer AS task_history_id
    FROM meeting_chunks AS chunk
    JOIN meetings AS source USING (meeting_id)
    JOIN scope ON scope.org_id = source.org_id
        AND (scope.role_id = 1 OR source.meeting_visibility IS NULL
             OR scope.role_id = ANY(source.meeting_visibility))
    CROSS JOIN filters AS filter
    WHERE source.transcript_status = 'ready'
      AND (filter.org_id IS NULL OR source.org_id = filter.org_id)
      AND (filter.creation_start IS NULL OR (source.meeting_registered_time AT TIME ZONE filter.zone)::date >= filter.creation_start)
      AND (filter.creation_end IS NULL OR (source.meeting_registered_time AT TIME ZONE filter.zone)::date <= filter.creation_end)
      AND filter.due_start IS NULL AND filter.due_end IS NULL AND cardinality(filter.assignees) = 0
    UNION ALL
    SELECT 'task', chunk.task_history_id, chunk.chunk_id, chunk.start_index, chunk.end_index,
           NULL::text, NULL::text, chunk.embedding, tasks.task_id, history.task_history_id
    FROM task_chunks AS chunk
    JOIN tasks_history AS history USING (task_history_id)
    JOIN tasks USING (task_id)
    JOIN LATERAL (
        SELECT task_visibility
        FROM tasks_history
        WHERE task_id = tasks.task_id
        ORDER BY task_history_id DESC
        LIMIT 1
    ) AS current ON true
    JOIN scope ON scope.org_id = tasks.org_id
        AND (scope.role_id = 1 OR current.task_visibility IS NULL
             OR scope.role_id = ANY(current.task_visibility))
    CROSS JOIN filters AS filter
    WHERE (filter.org_id IS NULL OR tasks.org_id = filter.org_id)
      AND (filter.creation_start IS NULL OR (history.task_history_ts AT TIME ZONE filter.zone)::date >= filter.creation_start)
      AND (filter.creation_end IS NULL OR (history.task_history_ts AT TIME ZONE filter.zone)::date <= filter.creation_end)
      AND (filter.due_start IS NULL OR history.due_date >= filter.due_start)
      AND (filter.due_end IS NULL OR history.due_date <= filter.due_end)
      AND (cardinality(filter.assignees) = 0 OR history.assignees && filter.assignees)
)
"""


def _eligibility_parameters(user_id, *, org_id=None, creation_start_date=None, creation_end_date=None,
                            due_start_date=None, due_end_date=None, assignee_ids=None, caller_timezone='UTC'):
    return (user_id, org_id, str(caller_timezone), creation_start_date, creation_end_date,
            due_start_date, due_end_date, assignee_ids or [])


async def save_meeting_chunks(connection, meeting_id, chunks):
    """Persist one complete meeting chunk batch and return its generated identities."""
    saved = []
    for chunk in chunks:
        cursor = await connection.execute(
            """
            INSERT INTO meeting_chunks (meeting_id, heading, subheading, start_index, end_index, embedding)
            VALUES (%s, %s, %s, %s, %s, %s::vector)
            RETURNING chunk_id, heading, subheading, start_index, end_index
            """,
            (meeting_id, chunk.get('heading'), chunk.get('subheading'), chunk['start_index'],
             chunk['end_index'], json.dumps(chunk['embedding'])), # Serialize json embedding to a srting, then a postgres vector.
        )
        saved.append(await cursor.fetchone())
    return saved


async def save_task_chunks(connection, task_history_id, chunks):
    """Persist one complete task snapshot's chunks and return their generated identities."""
    saved = []
    for chunk in chunks:
        cursor = await connection.execute(
            """
            INSERT INTO task_chunks (task_history_id, start_index, end_index, embedding)
            VALUES (%s, %s, %s, %s::vector)
            RETURNING chunk_id, start_index, end_index
            """,
            (task_history_id, chunk['start_index'], chunk['end_index'], json.dumps(chunk['embedding'])),
        )
        saved.append(await cursor.fetchone())
    return saved


async def delete_meeting_chunks(connection, meeting_id):
    """Remove a meeting's PostgreSQL chunks before replacing its summary."""
    cursor = await connection.execute('DELETE FROM meeting_chunks WHERE meeting_id = %s', (meeting_id,))
    return cursor.rowcount


async def load_visible_chunk_keys(connection, user_id, **filters):
    """Identify permitted and filter-matching chunks for keyword search."""
    cursor = await connection.execute(
        _ELIGIBLE_CHUNKS + 'SELECT source_type, parent_id, chunk_id FROM eligible',
        _eligibility_parameters(user_id, **filters),
    )
    return [(row['source_type'], row['parent_id'], row['chunk_id']) for row in await cursor.fetchall()]


async def load_chunks(connection, user_id, keys):
    """Resolve keyword-search identities to PostgreSQL candidate rows."""
    if not keys:
        return []
    # Unpack keys.
    source_types, parents, chunks = (list(column) for column in zip(*keys, strict=True))
    # Double-check to fetch only eligible ones by scope.
    cursor = await connection.execute(
        _ELIGIBLE_CHUNKS + """
        SELECT eligible.*
        FROM eligible
        JOIN unnest(%s::text[], %s::integer[], %s::integer[]) AS keys(source_type, parent_id, chunk_id)
            USING (source_type, parent_id, chunk_id)
        """,
        (*_eligibility_parameters(user_id), source_types, parents, chunks),
    )
    return await cursor.fetchall()


async def load_chunk_passages(pool, selected, transcript_directory, caller_timezone, *, user_id):
    """Recover selected passages and locally dated metadata after ranking."""
    if not selected:
        return []
    history_ids = list({row['parent_id'] for row in selected if row['source_type'] == 'task'})
    meeting_ids = list({row['parent_id'] for row in selected if row['source_type'] == 'meeting'})

    async with pool.connection() as connection:
        # Reconstruct history.
        histories = {row['task_history_id']: row for row in await load_task_histories(connection, history_ids)}
        org_ids = list({row['org_id'] for row in histories.values()})
        task_ids = list({row['task_id'] for row in histories.values()})
        meeting_ids.extend({row['meeting_id'] for row in histories.values() if row['meeting_id'] is not None})
        organizations = current = meetings = {}

        if histories:
            # Get the names of orgs mentioned in histories.
            cursor = await connection.execute(
                """
                SELECT org_id, org_name,
                       ARRAY(SELECT role_id FROM roles WHERE roles.org_id = organizations.org_id) AS roles
                FROM organizations WHERE org_id = ANY(%s::integer[])
                """,
                (org_ids,),
            )
            organizations = {row['org_id']: row for row in await cursor.fetchall()}
            # Get the most recent snapshot of each selected history to know if the selected chunk is old or current.
            cursor = await connection.execute(
                """
                SELECT tasks.task_id, current.task_history_id
                FROM tasks
                JOIN belongs ON belongs.org_id = tasks.org_id AND belongs.user_id = %s
                JOIN LATERAL (
                    SELECT task_history_id, task_visibility
                    FROM tasks_history WHERE tasks_history.task_id = tasks.task_id
                    ORDER BY task_history_id DESC LIMIT 1
                ) AS current ON true
                WHERE tasks.task_id = ANY(%s::integer[])
                  AND (belongs.role_id = 1 OR current.task_visibility IS NULL
                       OR belongs.role_id = ANY(current.task_visibility))
                """,
                (user_id, task_ids),
            )
            current = {row['task_id']: row['task_history_id'] for row in await cursor.fetchall()}

        # Get meeting metadata.
        if meeting_ids:
            cursor = await connection.execute(
                """
                SELECT meeting_id, meeting_title, meeting_visibility, scheduled_time, actual_time,
                       meeting_registered_time, meetings.user_id, meeting_zoom_uuid, meeting_zoom_number,
                       zoom_occurrence_id, meeting_zoom_link, transcript_status, summary_status,
                       org_id, org_name
                FROM meetings JOIN organizations USING (org_id)
                JOIN belongs USING (org_id)
                WHERE meeting_id = ANY(%s::integer[]) AND belongs.user_id = %s
                  AND (belongs.role_id = 1 OR meeting_visibility IS NULL
                       OR belongs.role_id = ANY(meeting_visibility))
                """,
                (meeting_ids, user_id),
            )
            meetings = {row['meeting_id']: row for row in await cursor.fetchall()}

    # Render the chunks.
    passages = []
    rendered = {}
    for row in selected:
        source_type, parent_id, start, end = (row[key] for key in ('source_type', 'parent_id', 'start_index', 'end_index'))
        if not 0 <= start < end:
            continue
        if source_type == 'meeting':
            meeting = meetings.get(parent_id)
            if meeting is None or meeting['transcript_status'] != 'ready':
                continue
            try:
                # Get the text of the chunk with start and end indices.
                text = await load_meeting_markdown(parent_id, transcript_directory, start, end)
            except (OSError, ValueError):
                continue
            metadata = {
                'Meeting ID': parent_id,
                'Meeting title': meeting['meeting_title'],
                'Meeting visibility': meeting['meeting_visibility'],
                'Scheduled meeting time': meeting['scheduled_time'].astimezone(caller_timezone).isoformat(),
                'Actual meeting time': meeting['actual_time'].astimezone(caller_timezone).isoformat()
                    if meeting['actual_time'] is not None else None,
                'Meeting registered at': meeting['meeting_registered_time'].astimezone(caller_timezone).isoformat(),
                'Registered by user ID': meeting['user_id'],
                'Zoom meeting UUID': meeting['meeting_zoom_uuid'],
                'Zoom meeting number': meeting['meeting_zoom_number'],
                'Zoom occurrence ID': meeting['zoom_occurrence_id'],
                'Zoom meeting link': meeting['meeting_zoom_link'],
                'Zoom summary processing status': meeting['transcript_status'],
                'Summary/task extraction processing status': meeting['summary_status'],
                'Organization ID': meeting['org_id'],
                'Organization name': meeting['org_name'],
                'Section heading': row.get('heading'),
                'Subsection heading': row.get('subheading'),
            }
        else:
            if parent_id not in histories:
                continue
            history = histories[parent_id]
            task_id, org_id = history['task_id'], history['org_id']
            if task_id not in current or org_id not in organizations:
                continue
            # rendered are history rendering of the entire unchunked task history.
            if parent_id not in rendered:
                rendered[parent_id] = render_task_snapshot(history)
            if end > len(rendered[parent_id]):
                continue
            # See if the history is old or current for the task.
            status = 'current' if current[task_id] == parent_id else 'historical'
            text = f'Snapshot status: {status}\n{rendered[parent_id][start:end]}'
            organization = organizations[org_id]
            visibility = history['task_visibility']
            if visibility is not None:
                active_roles = set(organization['roles'])
                visibility = [role_id for role_id in visibility if role_id in active_roles]
            source = meetings.get(history['meeting_id'])
            metadata = {
                'Task ID': task_id,
                'Task history/snapshot ID': parent_id,
                'Task name': history['task_name'],
                'Task completion status': history['status'],
                'Task due date': history['due_date'].isoformat() if history['due_date'] is not None else None,
                'Snapshot status': status,
                'Snapshot recorded at': history['task_history_ts'].astimezone(caller_timezone).isoformat(),
                'Assignee user IDs': history['assignees'],
                'Task visibility': visibility,
                # Indetify the source of that history to be meeting-generated or manual.
                'Produced by': 'meeting' if history['meeting_id'] is not None else 'manual edition',
                'Source meeting ID': source['meeting_id'] if source is not None and source['org_id'] == org_id else None,
                'Editor user ID': history['editor'],
                'Organization ID': org_id,
                'Organization name': organization['org_name'],
                'Source start index': start,
                'Source end index': end,
            }
        passages.append(metadata | {'Source type': source_type, 'Passage text': text})
    return passages
