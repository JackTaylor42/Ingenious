"""Query meeting metadata and mutate meeting records on caller-owned connections."""


async def load_organization_meetings(connection, org_id, role_id=None):
    """Return ordered meeting metadata with effective time and nested registrant identity."""
    cursor = await connection.execute(
        """
        SELECT meeting_id, org_id, meeting_title, meeting_zoom_number, meeting_zoom_link,
            COALESCE(actual_time, scheduled_time) AS meeting_time,
            actual_time IS NOT NULL AS has_happened,
            meeting_visibility, transcript_status, summary_status,
            jsonb_build_object(
                'user_id', meetings.user_id,
                'user_name', users.user_name,
                'first_name', users.first_name,
                'last_name', users.last_name
            ) AS registered_by
        FROM meetings
        LEFT JOIN users
            ON users.user_id = meetings.user_id
        WHERE org_id = %s AND (%s::integer IS NULL OR %s = ANY(meeting_visibility))
        ORDER BY meeting_time DESC, meeting_id DESC
        """,
        (org_id, role_id, role_id),
    )
    return await cursor.fetchall()


async def load_meeting_detail(connection, meeting_id):
    """Return display details and the stored organization for a meeting, or None."""
    cursor = await connection.execute(
        """
        SELECT meeting_id, org_id, meeting_title, meeting_zoom_number, meeting_zoom_link,
            COALESCE(actual_time, scheduled_time) AS meeting_time,
            actual_time IS NOT NULL AS has_happened,
            meeting_visibility, transcript_status, summary_status,
            jsonb_build_object(
                'user_id', meetings.user_id,
                'user_name', users.user_name,
                'first_name', users.first_name,
                'last_name', users.last_name
            ) AS registered_by
        FROM meetings
        LEFT JOIN users
            ON users.user_id = meetings.user_id
        WHERE meeting_id = %s
        """,
        (meeting_id,),
    )
    return await cursor.fetchone()


async def set_meeting_visibility(connection, meeting_id, meeting_visibility):
    """Update only the meeting visibility and return the affected row count."""
    cursor = await connection.execute(
        """
        UPDATE meetings
        SET meeting_visibility = %s
        WHERE meeting_id = %s
        """,
        (meeting_visibility, meeting_id),
    )
    return cursor.rowcount


async def delete_meeting(connection, meeting_id):
    """Delete a meeting."""
    cursor = await connection.execute(
        """
        DELETE FROM meetings
        WHERE meeting_id = %s
        """,
        (meeting_id,),
    )
    return cursor.rowcount


async def load_meeting_row(connection, meeting_id):
    """Return the stored meeting row and its organization, or None."""
    cursor = await connection.execute(
        """
        SELECT *
        FROM meetings
        WHERE meeting_id = %s
        """,
        (meeting_id,),
    )
    return await cursor.fetchone()


async def insert_zoom_meeting(connection, org_id, user_id, title, meeting_visibility, zoom_number,
                              occurrence_id, scheduled_time, join_url):
    """Register a new scheduled Zoom meeting."""
    cursor = await connection.execute(
        """
        INSERT INTO meetings (org_id, user_id, meeting_title, meeting_visibility, meeting_zoom_number,
            zoom_occurrence_id, scheduled_time, meeting_zoom_link)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING meeting_id
        """,
        (
            org_id,
            user_id,
            title,
            meeting_visibility,
            zoom_number,
            occurrence_id,
            scheduled_time,
            join_url,
        ),
    )
    return (await cursor.fetchone())['meeting_id']


async def associate_zoom_meeting_session(connection, org_id, meeting_id, uuid, start_time):
    """Update the meeting's UUID and actual time after a meeting."""
    # Find another meeting in the same organization that uses the same UUID.
    cursor = await connection.execute(
        """
        SELECT meeting_id
        FROM meetings
        WHERE org_id = %s AND meeting_zoom_uuid = %s AND meeting_id <> %s
        LIMIT 1
        """,
        (org_id, uuid, meeting_id),
    )
    # Prohibits two meetings in the same organization using the same actual Zoom meeting UUID.
    if await cursor.fetchone() is not None:
        return None
    
    # Update the meeting with actual meeting information.
    cursor = await connection.execute(
        """
        UPDATE meetings
        SET meeting_zoom_uuid = %s, actual_time = %s, transcript_status = 'pending'
        WHERE org_id = %s AND meeting_id = %s
        """,
        (uuid, start_time, org_id, meeting_id),
    )
    return cursor.rowcount


async def set_zoom_transcript_status(connection, meeting_id, status):
    """Update the status of a meeting's transcript."""
    cursor = await connection.execute(
        """
        UPDATE meetings
        SET transcript_status = %s
        WHERE meeting_id = %s
        """,
        (status, meeting_id),
    )
    return cursor.rowcount


async def set_meeting_summary_status(connection, meeting_id, status):
    """Update the status of a meeting's summary."""
    cursor = await connection.execute(
        """
        UPDATE meetings
        SET summary_status = %s
        WHERE meeting_id = %s
        """,
        (status, meeting_id),
    )
    return cursor.rowcount
