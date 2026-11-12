"""Query and mutate organization records within caller-owned transactions."""


async def get_organization(connection, org_id):
    """Return organization metadata or None."""
    cursor = await connection.execute(
        """
        SELECT org_id, org_name, leader_id, register_ts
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
    """Return the user's organizations ordered by effective role, then organization name."""
    cursor = await connection.execute(
        """
        SELECT organizations.org_id, organizations.org_name,
            CASE
                WHEN belongs.user_id = organizations.leader_id THEN 'Leader'
                ELSE belongs.position::text
            END AS position
        FROM organizations
        JOIN belongs
            ON belongs.org_id = organizations.org_id
        WHERE belongs.user_id = %s
        ORDER BY CASE
                     WHEN belongs.user_id = organizations.leader_id THEN 1
                     WHEN belongs.position = 'Executive' THEN 2
                     ELSE 3
                 END,
                 organizations.org_name, organizations.org_id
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


async def list_user_led_organizations(connection, user_id):
    """Return organization IDs that the user leads."""
    cursor = await connection.execute(
        """
        SELECT org_id
        FROM organizations
        WHERE leader_id = %s
        ORDER BY org_id
        """,
        (user_id,),
    )
    return await cursor.fetchall()


async def insert_organization(connection, org_name, leader_id, register_ts):
    """Defer the leader-membership constraint, add an org, and return the new organization ID."""
    await connection.execute(
        """
        SET CONSTRAINTS organizations_leader_membership DEFERRED
        """,
    )
    cursor = await connection.execute(
        """
        INSERT INTO organizations (org_name, leader_id, register_ts)
        VALUES (%s, %s, %s)
        RETURNING org_id
        """,
        (org_name, leader_id, register_ts),
    )
    # Insert the leader's belongs row.
    org_id = (await cursor.fetchone())['org_id']
    await connection.execute(
        """
        INSERT INTO belongs (user_id, org_id, position)
        VALUES (%s, %s, %s)
        """,
        (leader_id, org_id, 'Executive')
    )
    return org_id


async def update_organization_leader(connection, org_id, leader_id):
    """Update a leader ID and return the affected row count."""
    cursor = await connection.execute(
        """
        UPDATE organizations
        SET leader_id = %s
        WHERE org_id = %s
        """,
        (leader_id, org_id),
    )
    return cursor.rowcount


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
