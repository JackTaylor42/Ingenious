"""Query roles and mutate organization memberships with caller-owned transactions."""


async def list_organization_members(connection, org_id, user_ids=None):
    """Return current members and their role data, with Presidents first."""
    cursor = await connection.execute(
        """
        SELECT belongs.user_id, users.user_name, users.first_name, users.last_name,
               roles.role_id, roles.role_name, roles.can_edit_meeting, roles.can_edit_task
        FROM belongs
        JOIN users USING (user_id)
        JOIN roles USING (org_id, role_id)
        WHERE belongs.org_id = %s
          AND (%s::integer[] IS NULL OR belongs.user_id = ANY(%s::integer[]))
        ORDER BY (roles.role_id = 1) DESC, users.first_name, users.last_name, users.user_name, belongs.user_id
        """,
        (org_id, user_ids, user_ids),
    )
    return await cursor.fetchall()


async def list_organization_roles(connection, org_id):
    cursor = await connection.execute(
        """
        SELECT role_id, role_name, can_edit_meeting, can_edit_task
        FROM roles WHERE org_id = %s ORDER BY role_id
        """,
        (org_id,),
    )
    return await cursor.fetchall()


async def insert_role(connection, org_id, role_name, can_edit_meeting, can_edit_task):
    cursor = await connection.execute(
        """
        INSERT INTO roles (org_id, role_name, can_edit_meeting, can_edit_task)
        VALUES (%s, %s, %s, %s) RETURNING role_id
        """,
        (org_id, role_name, can_edit_meeting, can_edit_task),
    )
    return (await cursor.fetchone())['role_id']


async def update_role(connection, org_id, role_id, role_name, can_edit_meeting, can_edit_task):
    await connection.execute(
        """
        UPDATE roles SET role_name = %s, can_edit_meeting = %s, can_edit_task = %s
        WHERE org_id = %s AND role_id = %s
        """,
        (role_name, can_edit_meeting, can_edit_task, org_id, role_id),
    )


async def replace_member_roles(connection, org_id, role_id, replacement_role_id):
    cursor = await connection.execute(
        """
        UPDATE belongs SET role_id = %s WHERE org_id = %s AND role_id = %s RETURNING user_id
        """,
        (replacement_role_id, org_id, role_id),
    )
    return [row['user_id'] for row in await cursor.fetchall()]


async def delete_role(connection, org_id, role_id):
    await connection.execute('DELETE FROM roles WHERE org_id = %s AND role_id = %s', (org_id, role_id))


async def has_other_president(connection, org_id, user_id):
    cursor = await connection.execute(
        'SELECT 1 FROM belongs WHERE org_id = %s AND role_id = 1 AND user_id <> %s LIMIT 1',
        (org_id, user_id),
    )
    return await cursor.fetchone() is not None


async def insert_member(connection, org_id, user_id):
    """Insert a membership with the organization's current default role."""
    cursor = await connection.execute(
        """
        INSERT INTO belongs (org_id, user_id, role_id)
        SELECT org_id, %s, default_role_id FROM organizations WHERE org_id = %s
        ON CONFLICT DO NOTHING
        """,
        (user_id, org_id),
    )
    return cursor.rowcount


async def update_member_role(connection, org_id, user_id, role_id):
    cursor = await connection.execute(
        'UPDATE belongs SET role_id = %s WHERE org_id = %s AND user_id = %s',
        (role_id, org_id, user_id),
    )
    return cursor.rowcount


async def delete_member(connection, org_id, user_id):
    cursor = await connection.execute(
        'DELETE FROM belongs WHERE org_id = %s AND user_id = %s',
        (org_id, user_id),
    )
    return cursor.rowcount
