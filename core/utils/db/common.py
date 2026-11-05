# Parsed API arguments use the native JSONB adapter.
from psycopg.types.json import Jsonb


# User existence is separate from authentication in this prototype.
async def check_user(connection, user_id):
    # Parameter binding keeps caller input out of SQL syntax.
    cursor = await connection.execute(
        'SELECT EXISTS (SELECT 1 FROM users WHERE user_id = %s) AS exists',
        (user_id,),
    )
    # The caller owns the read connection and its transaction.
    # Finish the read before returning its connection to the pool.
    exists = (await cursor.fetchone())['exists']
    return exists


# API recording commits before the chat guard or any conversation write.
async def save_request(connection, user_id, request_api_name, request_args, request_ts):
    # PostgreSQL owns identity allocation; routing metadata is excluded.
    cursor = await connection.execute(
        'INSERT INTO requests (user_id, request_api_name, request_args, request_ts) '
        'VALUES (%s, %s, %s, %s) RETURNING request_id',
        (user_id, request_api_name, Jsonb(request_args), request_ts),
    )  # A failed write propagates through normal transaction cleanup.
    request_id = (await cursor.fetchone())['request_id']
    return request_id  # The caller exits its transaction before reporting success.
    # DEPRECATED: Both transaction and connection exit before success.
