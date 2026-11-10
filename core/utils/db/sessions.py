"""Query and modify matching session tickets in caller-owned transactions."""


async def load_session(connection, user_id):
    """
    Return ticket and expiration time of a user's session.
    Lock the user's session for validation and mutation in one transaction.
    """
    cursor = await connection.execute(
        """
        SELECT ticket, end_time
        FROM sessions
        WHERE user_id = %s
        FOR UPDATE
        """,
        (user_id,),
    )
    return await cursor.fetchone()


async def upsert_session(connection, user_id, ticket, start_time, end_time):
    """Add a session."""
    await connection.execute(
        """
        INSERT INTO sessions (user_id, ticket, start_time, end_time)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id)
        DO UPDATE SET ticket = EXCLUDED.ticket, start_time = EXCLUDED.start_time,
            end_time = EXCLUDED.end_time
        """,
        (user_id, ticket, start_time, end_time),
    )


async def refresh_session(connection, user_id, requested_end_time):
    """Update the expiration time of a session."""
    await connection.execute(
        """
        UPDATE sessions
        SET end_time = GREATEST(end_time, %s)
        WHERE user_id = %s
        """,
        (requested_end_time, user_id),
    )


async def delete_session(connection, user_id):
    """Delete a session."""
    cursor = await connection.execute(
        """
        DELETE FROM sessions
        WHERE user_id = %s
        """,
        (user_id,),
    )
    return cursor.rowcount
