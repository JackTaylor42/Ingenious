# User existence is separate from authentication in this prototype.
async def check_user(connection, user_id):
    # Parameter binding keeps caller input out of SQL syntax.
    cursor = await connection.execute(
        'SELECT EXISTS (SELECT 1 FROM users WHERE user_id = %s) AS exists',
        (user_id,),
    )
    # The caller owns the read connection and its transaction.
    return (await cursor.fetchone())['exists']
