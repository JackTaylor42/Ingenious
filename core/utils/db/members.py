async def list_organization_members(connection, org_id):
    cursor = await connection.execute(
        'SELECT users.user_id, user_name, first_name, last_name, position FROM belongs '
        'JOIN users ON users.user_id = belongs.user_id WHERE org_id = %s',
        (org_id,),
    )
    return await cursor.fetchall()


async def list_member_positions(connection, org_id, user_ids=None):
    cursor = await connection.execute(
        'SELECT belongs.user_id, CASE WHEN belongs.user_id = leader_id THEN \'Leader\' '
        'ELSE position::text END AS position FROM belongs '
        'JOIN organizations ON organizations.org_id = belongs.org_id '
        'WHERE belongs.org_id = %s AND (%s::integer[] IS NULL OR belongs.user_id = ANY(%s::integer[])) '
        'ORDER BY belongs.user_id',
        (org_id, user_ids, user_ids),
    )
    return await cursor.fetchall()


async def list_user_memberships(connection, user_id):
    cursor = await connection.execute(
        'SELECT org_id, user_id, position FROM belongs WHERE user_id = %s ORDER BY org_id',
        (user_id,),
    )
    return await cursor.fetchall()


async def insert_membership(connection, org_id, user_id, position):
    cursor = await connection.execute(
        'INSERT INTO belongs (org_id, user_id, position) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING',
        (org_id, user_id, position),
    )
    return cursor.rowcount


async def update_member_role(connection, org_id, user_id, position):
    cursor = await connection.execute(
        'UPDATE belongs SET position = %s WHERE org_id = %s AND user_id = %s',
        (position, org_id, user_id),
    )
    return cursor.rowcount


async def delete_membership(connection, org_id, user_id):
    cursor = await connection.execute(
        'DELETE FROM belongs WHERE org_id = %s AND user_id = %s', (org_id, user_id),
    )
    return cursor.rowcount
