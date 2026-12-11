"""Query and mutate organization records within caller-owned transactions."""


async def get_organization(connection, org_id):
    """Return organization metadata or None."""
    cursor = await connection.execute(
        """
        SELECT org_id, org_name, register_ts, default_role_id
        FROM organizations
        WHERE org_id = %s
        """,
        (org_id,),
    )
    return await cursor.fetchone()


async def lock_organization(connection, org_id):
    """Lock a row in organization used on every database modification API calls related to that organization."""
    await connection.execute(
        """
        SELECT org_id
        FROM organizations
        WHERE org_id = %s
        FOR NO KEY UPDATE
        """,
        (org_id,),
    )


async def list_user_organizations(connection, user_id):
    """Return current memberships, with President organizations first."""
    cursor = await connection.execute(
        """
        SELECT organizations.org_id, organizations.org_name, belongs.role_id, roles.role_name
        FROM organizations
        JOIN belongs USING (org_id)
        JOIN roles USING (org_id, role_id)
        WHERE belongs.user_id = %s
        ORDER BY (belongs.role_id = 1) DESC, organizations.org_name, organizations.org_id
        """,
        (user_id,),
    )
    return await cursor.fetchall()


async def find_organization(connection, org_name):
    """Return the exact normalized organization-name match or None."""
    cursor = await connection.execute(
        """
        SELECT org_id, org_name
        FROM organizations
        WHERE org_name = %s
        """,
        (org_name,),
    )
    return await cursor.fetchone()


async def list_all_organizations(connection):
    """Return organization IDs and names in ascending name order."""
    cursor = await connection.execute(
        """
        SELECT org_id, org_name
        FROM organizations
        ORDER BY org_name
        """,
    )
    return await cursor.fetchall()


async def insert_organization(connection, org_name, user_id, register_ts):
    """Create an organization with Guest as the default role and the caller as President."""
    cursor = await connection.execute(
        """
        INSERT INTO organizations (org_name, register_ts, default_role_id)
        VALUES (%s, %s, 2)
        RETURNING org_id
        """,
        (org_name, register_ts),
    )
    org_id = (await cursor.fetchone())['org_id']
    await connection.execute(
        """
        INSERT INTO roles (org_id, role_id, role_name, can_edit_meeting, can_edit_task)
        VALUES (%s, 1, 'president', true, true), (%s, 2, 'guest', false, false)
        """,
        (org_id, org_id),
    )
    await connection.execute(
        'INSERT INTO belongs (org_id, user_id, role_id) VALUES (%s, %s, 1)',
        (org_id, user_id),
    )
    return org_id


async def update_default_role(connection, org_id, role_id):
    """Set the role for future members and return whether the default changed."""
    cursor = await connection.execute(
        'UPDATE organizations SET default_role_id = %s WHERE org_id = %s AND default_role_id <> %s',
        (role_id, org_id, role_id),
    )
    return cursor.rowcount > 0


async def delete_organization(connection, org_id):
    """Delete organization-owned records through cascades and return the organization count."""
    cursor = await connection.execute(
        """
        DELETE FROM organizations
        WHERE org_id = %s
        """,
        (org_id,),
    )
    return cursor.rowcount
