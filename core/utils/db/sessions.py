"""Query and modify matching session tickets in caller-owned transactions."""


async def load_session(connection, user_id, ticket):
    cursor = await connection.execute(
        'SELECT end_time FROM sessions WHERE user_id = %s AND ticket = %s FOR UPDATE',
        (user_id, ticket),
    )
    return await cursor.fetchone()


async def check_session(connection, user_id):
    cursor = await connection.execute(
        'SELECT EXISTS (SELECT 1 FROM sessions WHERE user_id = %s) AS exists',
        (user_id,),
    )
    return (await cursor.fetchone())['exists']


async def upsert_session(connection, user_id, ticket, start_time, end_time):
    await connection.execute(
        'INSERT INTO sessions (user_id, ticket, start_time, end_time) VALUES (%s, %s, %s, %s) '
        'ON CONFLICT (user_id) DO UPDATE SET ticket = EXCLUDED.ticket, '
        'start_time = EXCLUDED.start_time, end_time = EXCLUDED.end_time',
        (user_id, ticket, start_time, end_time),
    )


async def refresh_session(connection, user_id, ticket, requested_end_time):
    await connection.execute(
        'UPDATE sessions SET end_time = GREATEST(end_time, %s) WHERE user_id = %s AND ticket = %s',
        (requested_end_time, user_id, ticket),
    )


async def delete_session(connection, user_id, ticket):
    cursor = await connection.execute(
        'DELETE FROM sessions WHERE user_id = %s AND ticket = %s',
        (user_id, ticket),
    )
    return cursor.rowcount
