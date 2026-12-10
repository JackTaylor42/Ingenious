"""Query current task snapshots and persist history on caller-owned connections."""


async def load_organization_tasks(connection, org_id, meeting_id=None, assignee_id=None, visible_role_id=None,
                                  replaced_role_id=None, moved_assignee_ids=None):
    """Return task summaries with filters applied."""
    # Current state must be selected before testing visibility or assignments.
    cursor = await connection.execute(
        """
        SELECT tasks.task_id, current.task_name, current.status,
               current.task_visibility, current.due_date, current.assignees
        FROM tasks
        JOIN LATERAL (
            SELECT task_name, status, task_visibility, due_date, assignees
            FROM tasks_history
            WHERE tasks_history.task_id = tasks.task_id
            ORDER BY task_history_id DESC
            LIMIT 1
        ) AS current ON true
        WHERE tasks.org_id = %s
          AND (%s::integer IS NULL OR EXISTS (
              SELECT 1 FROM tasks_history AS source
              WHERE source.task_id = tasks.task_id AND source.meeting_id = %s
          ))
          AND (%s::integer IS NULL OR %s = ANY(current.assignees))
          AND (%s::integer IS NULL OR %s = 1 OR current.task_visibility IS NULL
               OR %s = ANY(current.task_visibility))
          AND (%s::integer IS NULL OR %s = ANY(current.task_visibility)
               OR current.assignees && %s::integer[])
        ORDER BY tasks.task_id
        """,
        (
            org_id,
            meeting_id,
            meeting_id,
            assignee_id,
            assignee_id,
            visible_role_id,
            visible_role_id,
            visible_role_id,
            replaced_role_id,
            replaced_role_id,
            moved_assignee_ids,
        ),
    )
    return await cursor.fetchall()


async def load_task_row(connection, task_id):
    """Return the task's stored identity and organization, or None."""
    cursor = await connection.execute(
        """
        SELECT * FROM tasks WHERE task_id = %s
        """,
        (task_id,),
    )
    return await cursor.fetchone()


async def load_task_detail(connection, task_id):
    """Return the latest snapshot with its task ID and organization, or None."""
    cursor = await connection.execute(
        """
        SELECT tasks.task_id, tasks.org_id, history.task_history_id,
               history.task_name, history.status, history.task_visibility,
               history.overview, history.due_date, history.to_dos, history.assignees,
               history.meeting_id, history.editor, history.task_history_ts
        FROM tasks
        JOIN tasks_history AS history ON history.task_id = tasks.task_id
        WHERE tasks.task_id = %s
        ORDER BY history.task_history_id DESC
        LIMIT 1
        """,
        (task_id,),
    )
    return await cursor.fetchone()


async def load_one_task_full_history(connection, task_id):
    """Return descending snapshots and source metadata including meeting information if the snapshot is generated from a meeting."""
    cursor = await connection.execute(
        """
        SELECT tasks.task_id, tasks.org_id, history.task_history_id, history.task_name, history.status,
            history.task_visibility, history.overview, history.due_date, history.to_dos,
            history.assignees, history.meeting_id, history.editor, history.task_history_ts,
            meetings.meeting_visibility, meetings.meeting_id AS source_meeting_id,
            meetings.meeting_title
        FROM tasks_history AS history
        JOIN tasks ON tasks.task_id = history.task_id
        LEFT JOIN meetings ON meetings.meeting_id = history.meeting_id AND meetings.org_id = tasks.org_id
        WHERE history.task_id = %s
        ORDER BY history.task_history_id DESC
        """,
        (task_id,),
    )
    return await cursor.fetchall()


async def load_task_histories(connection, history_ids):
    """Load specific task snapshots for indexing or passage reconstruction."""
    if not history_ids:
        return []
    cursor = await connection.execute(
        """
        SELECT history.*, tasks.org_id
        FROM tasks_history AS history
        JOIN tasks USING (task_id)
        WHERE history.task_history_id = ANY(%s::integer[])
        """,
        (list(history_ids),),
    )
    return await cursor.fetchall()


async def count_task_history(connection, task_id):
    """Return the number of stored snapshots for a task."""
    cursor = await connection.execute(
        """
        SELECT count(*) AS count
        FROM tasks_history
        WHERE task_id = %s
        """,
        (task_id,),
    )
    return (await cursor.fetchone())['count']


async def load_meeting_related_tasks(connection, meeting_id):
    """Return latest related task summaries and whether this meeting created each task."""
    cursor = await connection.execute(
        """
        SELECT related.task_id, current.task_history_id, current.task_name,
            current.status, current.task_visibility, current.due_date,
            related.created_by_meeting,
            COALESCE((
                SELECT jsonb_agg(
                    jsonb_build_object(
                        'user_id', requested.user_id,
                        'user_name', users.user_name,
                        'first_name', users.first_name,
                        'last_name', users.last_name
                    )
                    ORDER BY users.user_id IS NULL, users.first_name,
                        users.last_name, users.user_name, requested.user_id
                )
                FROM (
                    SELECT DISTINCT unnest(current.assignees) AS user_id
                ) AS requested
                LEFT JOIN users ON users.user_id = requested.user_id
            ), '[]'::jsonb) AS assignees
        FROM (
            SELECT history.task_id,
                max(history.task_history_id) AS current_task_history_id,
                min(history.task_history_id)
                    = min(history.task_history_id) FILTER (WHERE history.meeting_id = %s)
                    AS created_by_meeting
            FROM tasks_history AS history
            GROUP BY history.task_id
            HAVING bool_or(history.meeting_id = %s)
        ) AS related
        JOIN tasks_history AS current
            ON current.task_history_id = related.current_task_history_id
        ORDER BY related.task_id
        """,
        (meeting_id, meeting_id),
    )
    return await cursor.fetchall()


async def insert_task(connection, org_id, by_meeting, source_id, snapshot):
    """Create a task and return both its task ID and first history ID for indexing."""
    cursor = await connection.execute(
        """
        INSERT INTO tasks (org_id)
        VALUES (%s)
        RETURNING task_id
        """,
        (org_id,),
    )
    task_id = (await cursor.fetchone())['task_id']
    insert_snapshot = insert_meeting_snapshot if by_meeting else insert_manual_snapshot
    task_history_id = await insert_snapshot(connection, task_id, source_id, snapshot)
    return dict(task_id=task_id, task_history_id=task_history_id)


async def insert_manual_snapshot(connection, task_id, editor, snapshot):
    """Insert complete manual state with the editor and generated history metadata."""
    cursor = await connection.execute(
        """
        INSERT INTO tasks_history (task_id, editor, meeting_id, task_name, status, task_visibility,
            overview, due_date, to_dos, assignees)
        VALUES (%s, %s, NULL, %s, %s, %s, %s, %s, %s, %s)
        RETURNING task_history_id
        """,
        (
            task_id,
            editor,
            snapshot['task_name'],
            snapshot['status'],
            snapshot['task_visibility'],
            snapshot['overview'],
            snapshot['due_date'],
            snapshot['to_dos'],
            snapshot['assignees'],
        ),
    )
    return (await cursor.fetchone())['task_history_id']


async def insert_meeting_snapshot(connection, task_id, meeting_id, snapshot):
    """Insert complete meeting-generated state with meeting ID and generated history metadata."""
    cursor = await connection.execute(
        """
        INSERT INTO tasks_history (task_id, meeting_id, editor, task_name, status, task_visibility,
            overview, due_date, to_dos, assignees)
        VALUES (%s, %s, NULL, %s, %s, %s, %s, %s, %s, %s)
        RETURNING task_history_id
        """,
        (
            task_id,
            meeting_id,
            snapshot['task_name'],
            snapshot['status'],
            snapshot['task_visibility'],
            snapshot['overview'],
            snapshot['due_date'],
            snapshot['to_dos'],
            snapshot['assignees'],
        ),
    )
    return (await cursor.fetchone())['task_history_id']


async def delete_task(connection, task_id):
    """Delete task and cascading history, returning the affected task count."""
    cursor = await connection.execute(
        """
        DELETE FROM tasks
        WHERE task_id = %s
        """,
        (task_id,),
    )
    return cursor.rowcount
