"""Read and write canonical user-owned messages on caller-owned connections."""

from psycopg.types.json import Jsonb


async def load_user_messages(connection, user_id):
    """Return the user's canonical message rows ordered solely by message_id."""
    cursor = await connection.execute(
        """
        SELECT messages.*
        FROM messages
        WHERE messages.user_id = %s
        ORDER BY messages.message_id ASC
        """,
        (user_id,),
    )


    rows = await cursor.fetchall()
    return rows


async def save_messages(connection, user_id, rows):
    """Insert prepared message rows in order and return IDs without committing.

    rows contains message_type, native message_data, message_ts, error, and err_msg.
    The caller owns conversion, user-guard admission, and atomic batch completion.
    """
    message_ids = []

    for row in rows:
        cursor = await connection.execute(
            """
            INSERT INTO messages (user_id, message_type, message_data, message_ts, error, err_msg)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING message_id
            """,
            (
                user_id,
                row['message_type'],
                Jsonb(row['message_data']),
                row['message_ts'],
                row['error'],
                row['err_msg'],
            ),
        )
        message_ids.append((await cursor.fetchone())['message_id'])


    return message_ids
