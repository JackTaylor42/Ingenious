"""Query user identities and apply account deletion using caller-owned transactions."""


async def insert_user(connection, user_name, first_name, last_name, password_hash, sign_up_ts):
    """Add a new user. If user already exists, return the user ID without changing existing user."""
    cursor = await connection.execute(
        """
        INSERT INTO users (user_name, first_name, last_name, password_hash, sign_up_ts)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (user_name) DO NOTHING
        RETURNING user_id
        """,
        (user_name, first_name, last_name, password_hash, sign_up_ts),
    )
    row = await cursor.fetchone()
    return row['user_id'] if row else None


async def load_user_password(connection, user_name):
    """Return the ID and password by user name used in login."""
    cursor = await connection.execute(
        """
        SELECT user_id, password_hash
        FROM users
        WHERE user_name = %s
        """,
        (user_name,),
    )
    return await cursor.fetchone()


async def check_user(connection, user_id):
    """Return whether the supplied user ID exists."""
    cursor = await connection.execute(
        """
        SELECT EXISTS (
               SELECT 1
               FROM users
               WHERE user_id = %s
        ) AS exists
        """,
        (user_id,),
    )
    exists = (await cursor.fetchone())['exists']
    return exists


async def load_users(connection, user_ids):
    """Return ordered distinct identities, retaining missing IDs with null display names."""
    # ::integer() casts Python list into PostgreSQL integer list.
    # Left join to maintain invalid user ID and return null fields for displaying assignees/meeting registrant whose accounts are deleted.
    cursor = await connection.execute(
        """
        SELECT requested.user_id, users.user_name, users.first_name, users.last_name
        FROM (
            SELECT DISTINCT unnest(%s::integer[]) AS user_id
        ) AS requested
        LEFT JOIN users ON users.user_id = requested.user_id
        ORDER BY users.user_id IS NULL, users.first_name, users.last_name,
                 users.user_name, requested.user_id
        """,
        (user_ids,),
    )
    return await cursor.fetchall()


async def delete_user(connection, user_id):
    """Delete an already-approved (non-leader) account and let direct foreign keys cascade its owned rows."""
    cursor = await connection.execute(
        """
        DELETE FROM users
        WHERE user_id = %s
        """,
        (user_id,),
    )
    return cursor.rowcount


async def lock_user_account(connection, user_id):
    """Serialize membership creation with account deletion."""
    cursor = await connection.execute(
        'SELECT user_id FROM users WHERE user_id = %s FOR NO KEY UPDATE',
        (user_id,),
    )
    return await cursor.fetchone() is not None
