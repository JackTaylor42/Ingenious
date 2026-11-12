"""Query membership roles and mutate memberships on caller-owned connections."""


async def list_organization_members(connection, org_id, user_ids=None):
    """
    Return ordered member identities and effective roles.
    user_ids = None selects the roster; an empty list selects nobody.
    Absent members
    are omitted.
    """
    cursor = await connection.execute(
        """
        SELECT belongs.user_id, users.user_name, users.first_name, users.last_name,
               CASE
                   WHEN belongs.user_id = organizations.leader_id THEN 'Leader'
                   ELSE belongs.position::text
               END AS position
        FROM belongs
        JOIN users ON users.user_id = belongs.user_id
        JOIN organizations ON organizations.org_id = belongs.org_id
        WHERE belongs.org_id = %s
          AND (%s::integer[] IS NULL OR belongs.user_id = ANY(%s::integer[]))
        ORDER BY CASE
                     WHEN belongs.user_id = organizations.leader_id THEN 1
                     WHEN belongs.position = 'Executive' THEN 2
                     ELSE 3
                 END,
                 users.first_name, users.last_name, users.user_name, belongs.user_id
        """,
        (org_id, user_ids, user_ids),
    )
    return await cursor.fetchall()


async def insert_membership(connection, org_id, user_id):
    """Insert membership without overwriting a conflict and return the affected row count."""
    cursor = await connection.execute(
        """
        INSERT INTO belongs (org_id, user_id, position)
        VALUES (%s, %s, 'Member')
        ON CONFLICT DO NOTHING
        """,
        (org_id, user_id),
    )
    return cursor.rowcount


async def update_member_role(connection, org_id, user_id, position):
    """Update a role and return the affected row count."""
    cursor = await connection.execute(
        """
        UPDATE belongs
        SET position = %s
        WHERE org_id = %s AND user_id = %s
        """,
        (position, org_id, user_id),
    )
    return cursor.rowcount


async def delete_membership(connection, org_id, user_id):
    """Delete an approved membership and return the affected row count."""
    cursor = await connection.execute(
        """
        DELETE FROM belongs
        WHERE org_id = %s AND user_id = %s
        """,
        (org_id, user_id),
    )
    return cursor.rowcount
