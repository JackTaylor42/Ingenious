async def load_credential(connection, user_id, issuer):
    cursor = await connection.execute(
        'SELECT user_id, issuer, issuer_user_id, access_token, refresh_token, '
        'access_token_expires_at, created_at FROM credentials WHERE user_id = %s AND issuer = %s',
        (user_id, issuer),
    )
    return await cursor.fetchone()


async def lock_issuer_credentials(connection, issuer, issuer_user_id):
    cursor = await connection.execute(
        'SELECT user_id, issuer, issuer_user_id, access_token, refresh_token, '
        'access_token_expires_at, created_at FROM credentials '
        'WHERE issuer = %s AND issuer_user_id = %s ORDER BY user_id FOR NO KEY UPDATE',
        (issuer, issuer_user_id),
    )
    return await cursor.fetchall()


async def upsert_credential(connection, user_id, issuer, issuer_user_id, tokens):
    await connection.execute(
        'INSERT INTO credentials (user_id, issuer, issuer_user_id, access_token, refresh_token, '
        'access_token_expires_at) VALUES (%s, %s, %s, %s, %s, %s) '
        'ON CONFLICT (user_id, issuer) DO UPDATE SET issuer_user_id = EXCLUDED.issuer_user_id, '
        'access_token = EXCLUDED.access_token, refresh_token = EXCLUDED.refresh_token, '
        'access_token_expires_at = EXCLUDED.access_token_expires_at',
        (user_id, issuer, issuer_user_id, tokens['access_token'], tokens['refresh_token'],
         tokens['access_token_expires_at']),
    )


async def update_issuer_credentials(connection, issuer, issuer_user_id, tokens):
    cursor = await connection.execute(
        'UPDATE credentials SET access_token = %s, refresh_token = %s, access_token_expires_at = %s '
        'WHERE issuer = %s AND issuer_user_id = %s',
        (tokens['access_token'], tokens['refresh_token'], tokens['access_token_expires_at'], issuer, issuer_user_id),
    )
    return cursor.rowcount


async def delete_issuer_credentials(connection, issuer, issuer_user_id):
    cursor = await connection.execute(
        'DELETE FROM credentials WHERE issuer = %s AND issuer_user_id = %s', (issuer, issuer_user_id),
    )
    return cursor.rowcount
