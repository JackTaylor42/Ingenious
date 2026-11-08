"""Query meeting metadata and mutate meeting records on caller-owned connections."""


async def load_organization_meetings(connection, org_id, meeting_id=None):
    """Return ordered meeting metadata with effective time and nested registrant identity."""
    cursor = await connection.execute(
        'SELECT meeting_id, org_id, meeting_title, meeting_zoom_uuid, meeting_zoom_number, meeting_zoom_link, '
        'scheduled_time, actual_time, COALESCE(actual_time, scheduled_time) AS meeting_time, '
        'actual_time IS NOT NULL AS has_happened, meeting_registered_time, meeting_visibility, '
        'transcript_status, summary_status, jsonb_build_object(\'user_id\', meetings.user_id, '
        '\'user_name\', users.user_name, \'first_name\', users.first_name, \'last_name\', users.last_name) AS registered_by '
        'FROM meetings LEFT JOIN users ON users.user_id = meetings.user_id '
        'WHERE org_id = %s AND (%s::integer IS NULL OR meeting_id = %s) '
        'ORDER BY meeting_time DESC, meeting_id DESC',
        (org_id, meeting_id, meeting_id),
    )
    return await cursor.fetchall()


async def set_meeting_visibility(connection, meeting_id, meeting_visibility):
    """Update only the meeting audience and return the affected row count."""
    cursor = await connection.execute(
        'UPDATE meetings SET meeting_visibility = %s WHERE meeting_id = %s', (meeting_visibility, meeting_id),
    )
    return cursor.rowcount


async def delete_meeting(connection, meeting_id):
    """Delete a meeting while retaining historical task source IDs."""
    cursor = await connection.execute('DELETE FROM meetings WHERE meeting_id = %s', (meeting_id,))
    return cursor.rowcount


async def load_zoom_meeting(connection, meeting_id):
    cursor = await connection.execute('SELECT * FROM meetings WHERE meeting_id = %s', (meeting_id,))
    return await cursor.fetchone()


async def insert_zoom_meeting(connection, org_id, user_id, title, meeting_visibility, zoom_number,
                              api_meeting_id, occurrence_id, scheduled_time, join_url):
    cursor = await connection.execute(
        'INSERT INTO meetings (org_id, user_id, meeting_title, meeting_visibility, meeting_zoom_number, '
        'api_meeting_id, zoom_occurrence_id, scheduled_time, meeting_zoom_link) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING meeting_id',
        (org_id, user_id, title, meeting_visibility, zoom_number, api_meeting_id, occurrence_id, scheduled_time, join_url),
    )
    return (await cursor.fetchone())['meeting_id']


async def associate_zoom_meeting_session(connection, org_id, meeting_id, uuid, start_time):
    cursor = await connection.execute(
        'SELECT meeting_id FROM meetings WHERE org_id = %s AND meeting_zoom_uuid = %s AND meeting_id <> %s LIMIT 1',
        (org_id, uuid, meeting_id),
    )
    if await cursor.fetchone() is not None:
        return None
    cursor = await connection.execute(
        "UPDATE meetings SET meeting_zoom_uuid = %s, actual_time = %s, transcript_status = 'pending' "
        'WHERE org_id = %s AND meeting_id = %s', (uuid, start_time, org_id, meeting_id),
    )
    return cursor.rowcount


async def set_zoom_transcript_status(connection, meeting_ids, status):
    cursor = await connection.execute(
        'UPDATE meetings SET transcript_status = %s WHERE meeting_id = ANY(%s::integer[])', (status, meeting_ids),
    )
    return cursor.rowcount


async def set_meeting_summary_status(connection, meeting_id, status):
    cursor = await connection.execute(
        'UPDATE meetings SET summary_status = %s WHERE meeting_id = %s', (status, meeting_id),
    )
    return cursor.rowcount
