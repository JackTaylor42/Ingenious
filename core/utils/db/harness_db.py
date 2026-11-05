from psycopg.types.json import Jsonb


# Database reads return stored messages without rewriting their native payloads.
async def load_user_messages(connection, user_id):
    # Message allocation under the user guard determines admitted chat order.
    cursor = await connection.execute(
        'SELECT messages.* FROM messages '
        'JOIN requests USING (request_id) '
        # Other APIs and request-only records cannot contribute chat history.
        'WHERE requests.user_id = %s AND requests.request_api_name = %s '
        'ORDER BY messages.message_id ASC', (user_id, 'chat'),
    )
    # The caller retains connection ownership.
    # Materialize history before the caller releases its connection.
    rows = await cursor.fetchall()
    return rows


# Initial input and finalized output use separate atomic calls to this writer.
async def save_messages(connection, request_id, rows):
    message_ids = []
    # Even an empty final batch follows the same transaction boundary.
    for row in rows:
        # Sequential allocation preserves canonical conversation order.
        cursor = await connection.execute(
            'INSERT INTO messages '
            '(request_id, message_type, message_data, message_ts, error, err_msg) '
            'VALUES (%s, %s, %s, %s, %s, %s) RETURNING message_id',
            # Native JSON is bound separately from SQL syntax.
            (request_id, row['message_type'], Jsonb(row['message_data']),
             row['message_ts'], row['error'], row['err_msg']),
        )
        message_ids.append((await cursor.fetchone())['message_id'])
    # DEPRECATED: Success includes commit and connection release, without retries or readback.
    # The caller commits the entire batch after all inserts succeed.
    return message_ids
