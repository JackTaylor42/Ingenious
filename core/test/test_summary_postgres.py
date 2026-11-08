"""Steps 15/17: native source-history, status, rollback, and current-person query contracts."""
from datetime import date

import pytest

from information_support import changing, load, snapshot
from summary_support import function
from test_postgres import postgres, create_organization, second_user
from test_information_postgres import add_meeting

pytestmark = [pytest.mark.database, pytest.mark.integration]


@pytest.mark.zoom(15)
async def test_native_generated_history_uses_meeting_source_complete_state_and_date_array_types(postgres):
    p = postgres
    org = await create_organization(p)
    meeting = await add_meeting(p, org, transcript_status='ready')
    tasks = load('utils.db.tasks')
    insert = function(tasks, 'insert_meeting_snapshot')
    value = changing(snapshot(due_date=date(2026, 11, 9), to_dos=['Second', 'First'], assignees=[p.user]))
    async with p.pool.connection() as connection:
        task = await tasks.insert_task(connection, org)
        history_id = await insert(connection, task, meeting, value)
        stored = await (await connection.execute('SELECT * FROM tasks_history WHERE task_history_id=%s',
                                                (history_id,))).fetchone()
        assert stored['meeting_id'] == meeting and stored['editor'] is None
        assert changing(stored) == value
        assert type(stored['due_date']) is date and stored['to_dos'] == ['Second', 'First']
        assert stored['task_history_ts'] is not None
        types = await (await connection.execute('SELECT pg_typeof(due_date)::text AS due, pg_typeof(to_dos)::text AS steps '
                                               'FROM tasks_history WHERE task_history_id=%s',
                                               (history_id,))).fetchone()
        assert types == {'due': 'date', 'steps': 'text[]'}


@pytest.mark.zoom(15)
async def test_native_status_updates_only_selected_row_and_rolls_back_with_task_batch(postgres):
    p = postgres
    org = await create_organization(p)
    first = await add_meeting(p, org)
    other = await add_meeting(p, org)
    meetings = load('utils.db.meetings')
    status = function(meetings, 'set_meeting_summary_status')
    insert = function(load('utils.db.tasks'), 'insert_meeting_snapshot')
    class Rollback(Exception):
        pass
    task = None
    with pytest.raises(Rollback):
        async with p.pool.connection() as connection:
            task = await load('utils.db.tasks').insert_task(connection, org)
            await insert(connection, task, first, changing(snapshot()))
            assert await status(connection, first, 'ready') == 1
            raise Rollback()
    async with p.pool.connection() as connection:
        assert (await meetings.load_zoom_meeting(connection, first))['summary_status'] == 'pending'
        assert await (await connection.execute('SELECT task_id FROM tasks WHERE task_id=%s', (task,))).fetchone() is None
        assert await status(connection, first, 'error') == 1
        assert await status(connection, -1, 'ready') == 0
    async with p.pool.connection() as connection:
        assert (await meetings.load_zoom_meeting(connection, first))['summary_status'] == 'error'
        assert (await meetings.load_zoom_meeting(connection, other))['summary_status'] == 'pending'


@pytest.mark.zoom(17)
async def test_native_current_assignee_projection_keeps_ids_order_names_and_deleted_people(postgres):
    p = postgres
    org = await create_organization(p)
    other = await second_user(p)
    deleted = await second_user(p)
    tasks = load('utils.db.tasks')
    async with p.pool.connection() as connection:
        await connection.execute("UPDATE users SET first_name='z' WHERE user_id=%s", (p.user,))
        await connection.execute("UPDATE users SET first_name='a' WHERE user_id=%s", (other,))
        task = await tasks.insert_task(connection, org)
        await tasks.insert_snapshot(connection, task, p.user,
                                    changing(snapshot(assignees=[p.user, deleted, other, other])))
        await connection.execute('DELETE FROM users WHERE user_id=%s', (deleted,))
        current = (await tasks.load_organization_tasks(connection, org, task_ids=[task]))[0]
        assert current['assignees'] == [p.user, deleted, other, other]
        assert [person['user_id'] for person in current['assignee_people']] == [other, p.user, deleted]
        assert current['assignee_people'][-1] == dict(user_id=deleted, user_name=None, first_name=None, last_name=None)
        await connection.execute("UPDATE users SET first_name='renamed' WHERE user_id=%s", (other,))
        await tasks.insert_snapshot(connection, task, p.user, changing(snapshot(assignees=[])))
        assert (await tasks.load_organization_tasks(connection, org, task_ids=[task]))[0]['assignee_people'] == []
