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


async def load_people(connection, user_ids):
    cursor = await connection.execute(
        'SELECT requested.user_id, users.user_name, users.first_name, users.last_name '
        'FROM (SELECT DISTINCT unnest(%s::integer[]) AS user_id) AS requested '
        'LEFT JOIN users ON users.user_id = requested.user_id '
        'ORDER BY users.user_id IS NULL, users.first_name, users.last_name, '
        'users.user_name, requested.user_id',
        (user_ids,),
    )
    return await cursor.fetchall()


async def delete_user(connection, user_id):
    cursor = await connection.execute('DELETE FROM users WHERE user_id = %s', (user_id,))
    return cursor.rowcount
