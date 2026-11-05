async def get_organization(connection, org_id):
    cursor = await connection.execute(
        'SELECT org_id, org_name, leader_id, register_ts FROM organizations WHERE org_id = %s',
        (org_id,),
    )
    return await cursor.fetchone()


async def lock_organization(connection, org_id):
    await connection.execute(
        'SELECT org_id FROM organizations WHERE org_id = %s FOR NO KEY UPDATE',
        (org_id,),
    )


async def list_user_organizations(connection, user_id):
    cursor = await connection.execute(
        'SELECT organizations.org_id, org_name, leader_id, position FROM organizations '
        'JOIN belongs ON belongs.org_id = organizations.org_id WHERE user_id = %s',
        (user_id,),
    )
    return await cursor.fetchall()


async def find_organization(connection, org_name):
    cursor = await connection.execute(
        'SELECT org_id, org_name FROM organizations WHERE org_name = %s', (org_name,),
    )
    return await cursor.fetchone()


async def list_all_organizations(connection):
    cursor = await connection.execute('SELECT org_id, org_name FROM organizations ORDER BY org_name')
    return await cursor.fetchall()


async def list_user_led_organizations(connection, user_id):
    cursor = await connection.execute(
        'SELECT org_id FROM organizations WHERE leader_id = %s ORDER BY org_id', (user_id,),
    )
    return await cursor.fetchall()


async def insert_organization(connection, org_name, leader_id, register_ts):
    await connection.execute('SET CONSTRAINTS organizations_leader_membership DEFERRED')
    cursor = await connection.execute(
        'INSERT INTO organizations (org_name, leader_id, register_ts) VALUES (%s, %s, %s) RETURNING org_id',
        (org_name, leader_id, register_ts),
    )
    return (await cursor.fetchone())['org_id']


async def update_organization_leader(connection, org_id, leader_id):
    cursor = await connection.execute(
        'UPDATE organizations SET leader_id = %s WHERE org_id = %s', (leader_id, org_id),
    )
    return cursor.rowcount


async def delete_organization(connection, org_id):
    cursor = await connection.execute('DELETE FROM organizations WHERE org_id = %s', (org_id,))
    return cursor.rowcount
