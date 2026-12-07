"""Steps 16/17: real parser, ASGI, model graph/tool, PostgreSQL and files; model boundary only is replaced."""
import json
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

from information_support import patch_dependency, response
from summary_support import SOURCE, START, SUMMARY_KEYS, TIMEZONE, function, isolate, load, proposed, scripted_agent, submission
from support import asgi_call
from session_support import session_headers
from test_postgres import postgres, create_organization, second_user
from test_information_postgres import add_meeting

pytestmark = [pytest.mark.database, pytest.mark.integration]


async def workflow(p, monkeypatch, tmp_path, candidate, messages, *, visibility='all', status='pending',
                   timezone=TIMEZONE, start_time=START):
    handler = load('handlers.meetings')
    function(handler, 'handle_generate_meeting_summary')
    model_module = load('utils.harness.summary')
    function(model_module, 'run_summary_agent')
    paths = isolate(monkeypatch, tmp_path, handler, model_module)
    org = await create_organization(p)
    executive, member = await second_user(p), await second_user(p)
    async with p.pool.connection() as connection:
        await connection.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s),(%s,%s,%s)',
                                 (executive, org, 'Executive', member, org, 'Member'))
    meeting = await add_meeting(p, org, actual_time=start_time, meeting_zoom_uuid='selected',
                                transcript_status='ready', summary_status=status, meeting_visibility=visibility)
    (paths.transcript / f'{meeting}.md').write_text(SOURCE, encoding='utf-8')
    payload = submission(meeting_id=meeting, people_mentioned=[member], tasks=[
        proposed(assignees=[executive]), proposed(task_name='Member deliverable', assignees=[member], due_date=None)])
    controls = SimpleNamespace(payload=payload, models=[], hook=None, builds=0)
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        controls.builds += 1
        if controls.hook:
            await controls.hook()
        tool_call = messages.AIMessageChunk(content='', tool_calls=[
            dict(name='summary_submission', args=controls.payload, id='submit', type='tool_call')])
        graph, model = scripted_agent([tool_call, messages.AIMessageChunk(content='Done')], options['tools'])
        controls.models.append(model)
        return graph, []
    patch_dependency(monkeypatch, model_module, 'build_agent', build)
    patch_dependency(monkeypatch, model_module, 'order_runners', lambda values: values)
    main = load('main')
    monkeypatch.setattr(main.app.state, 'pool', p.pool, raising=False)
    monkeypatch.setattr(main.app.state, 'search', {}, raising=False)
    monkeypatch.setattr(main.app.state, 'runners', [candidate], raising=False)
    monkeypatch.setattr(main.app.state, 'chat_guards', {}, raising=False)
    monkeypatch.setattr(main.app.state, 'meeting_guards', {}, raising=False)
    async def call(route='meetings/summary', args=None, user=None):
        user_id = p.user if user is None else user
        headers = await session_headers(p.pool, user_id)
        return response(await asgi_call(main.app, dict(user_id=user_id,
                         args={'meeting_id': meeting, 'timezone': timezone} if args is None else args), path='/'+route,
                         headers=headers))
    return SimpleNamespace(org=org, meeting=meeting, executive=executive, member=member, paths=paths,
                           controls=controls, call=call, module=handler)


async def stored(p, meeting):
    async with p.pool.connection() as connection:
        row = await load('utils.db.meetings').load_meeting_row(connection, meeting)
        tasks = await (await connection.execute(
            'SELECT tasks.task_id,tasks.org_id,history.* FROM tasks JOIN tasks_history AS history '
            'ON history.task_id=tasks.task_id WHERE history.meeting_id=%s ORDER BY tasks.task_id',
            (meeting,))).fetchall()
        messages = await (await connection.execute('SELECT message_id FROM messages WHERE user_id=%s',
                                                  (p.user,))).fetchall()
    return row, tasks, messages


@pytest.mark.zoom(16)
@pytest.mark.parametrize('visibility,count', [('all', 2), ('executives', 1)])
@pytest.mark.parametrize('actor', ['Leader', 'Executive'])
async def test_native_manual_extraction_stores_new_tasks_source_histories_and_final_summary(
        postgres, monkeypatch, tmp_path, candidate, messages, visibility, count, actor):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, visibility=visibility)
    assert await w.call(user=p.user if actor == 'Leader' else w.executive) == (204, None)
    row, tasks, saved_messages = await stored(p, w.meeting)
    assert row['summary_status'] == row['transcript_status'] == 'ready'
    assert row['meeting_zoom_uuid'] == 'selected' and row['actual_time'] == START and row['meeting_title'] == 'Meeting'
    assert len(tasks) == count and not saved_messages
    assert all(task['org_id'] == w.org and task['editor'] is None and task['status'] == 'incomplete'
               and task['task_visibility'] == visibility for task in tasks)
    assert tasks[0]['due_date'].isoformat() == '2026-11-09'
    assert tasks[0]['to_dos'] == ['Compare the stated proposals']
    final = json.loads((w.paths.summary / f'{w.meeting}.json').read_text())
    assert set(final) == set(SUMMARY_KEYS) and 'tasks' not in final and 'error_reason' not in final
    assert final['people_mentioned'][0]['user_id'] == w.member
    assert len(final['not_applied']) == 2-count
    assert not (w.paths.temporary / f'{w.meeting}.json').exists()
    assert (w.paths.transcript / f'{w.meeting}.md').read_text() == SOURCE
    assert (await w.call())[0] == 409 and w.controls.builds == 1
    assert len((await stored(p, w.meeting))[1]) == count


@pytest.mark.zoom(16)
@pytest.mark.parametrize('failure', ['second-history', 'ready-status', 'final-file'])
async def test_native_failure_rolls_back_all_tasks_then_retry_creates_once(
        postgres, monkeypatch, tmp_path, candidate, messages, failure):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages)
    task_module = load('utils.db.tasks')
    meeting_module = load('utils.db.meetings')
    original_history = function(task_module, 'insert_meeting_snapshot')
    original_status = function(meeting_module, 'set_meeting_summary_status')
    calls = []
    async def insert(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:
            raise RuntimeError('synthetic second history failure')
        return await original_history(*args, **kwargs)
    async def status(connection, meeting_id, value):
        if value == 'ready':
            raise RuntimeError('synthetic ready failure')
        return await original_status(connection, meeting_id, value)
    with monkeypatch.context() as patch:
        if failure == 'second-history':
            patch_dependency(patch, task_module, 'insert_meeting_snapshot', insert)
        elif failure == 'ready-status':
            patch_dependency(patch, w.module, 'set_meeting_summary_status', status)
        else:
            (w.paths.summary / f'{w.meeting}.json').mkdir()
        assert (await w.call())[0] >= 400
    row, tasks, _ = await stored(p, w.meeting)
    assert row['summary_status'] == 'error' and row['transcript_status'] == 'ready' and tasks == []
    async with p.pool.connection() as connection:
        assert (await (await connection.execute('SELECT count(*) AS count FROM tasks WHERE org_id=%s', (w.org,))).fetchone())['count'] == 0
    assert not (w.paths.temporary / f'{w.meeting}.json').exists()
    if failure == 'ready-status':
        assert (w.paths.summary / f'{w.meeting}.json').is_file()
    if failure == 'final-file':
        (w.paths.summary / f'{w.meeting}.json').rmdir()
    assert await w.call() == (204, None)
    assert len((await stored(p, w.meeting))[1]) == 2


@pytest.mark.zoom(16)
@pytest.mark.parametrize('role', ['Member', 'foreign'])
async def test_native_authority_comes_from_meeting_organization(postgres, monkeypatch, tmp_path, candidate, messages, role):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages)
    user = w.member if role == 'Member' else await second_user(p)
    assert (await w.call(user=user))[0] == 422
    assert w.controls.builds == 0
    row, tasks, _ = await stored(p, w.meeting)
    assert row['summary_status'] == 'pending' and tasks == []


@pytest.mark.zoom(16)
@pytest.mark.parametrize('initial_status', ['pending', 'error'])
async def test_native_missing_ready_source_changes_transcript_only(postgres, monkeypatch, tmp_path, candidate, messages, initial_status):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, status=initial_status)
    (w.paths.transcript / f'{w.meeting}.md').unlink()
    assert (await w.call())[0] >= 400 and w.controls.builds == 0
    row, tasks, _ = await stored(p, w.meeting)
    assert row['transcript_status'] == 'error' and row['summary_status'] == initial_status and tasks == []


@pytest.mark.zoom(16)
async def test_native_member_removed_during_model_is_invalid_not_a_visibility_skip(
        postgres, monkeypatch, tmp_path, candidate, messages):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, visibility='executives')
    async def remove():
        async with p.pool.connection() as connection:
            await connection.execute('DELETE FROM belongs WHERE org_id=%s AND user_id=%s', (w.org, w.member))
    w.controls.hook = remove
    assert (await w.call())[0] >= 400
    row, tasks, _ = await stored(p, w.meeting)
    assert row['summary_status'] == 'error' and tasks == []
    assert not (w.paths.summary / f'{w.meeting}.json').exists()


@pytest.mark.zoom(17)
async def test_native_read_keeps_stored_names_but_returns_latest_task_assignments_without_name_queries(
        postgres, monkeypatch, tmp_path, candidate, messages):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, visibility='executives')
    assert await w.call() == (204, None)
    final = json.loads((w.paths.summary / f'{w.meeting}.json').read_text())
    row, tasks, _ = await stored(p, w.meeting)
    task = tasks[0]
    async with p.pool.connection() as connection:
        await connection.execute("UPDATE users SET first_name='renamed' WHERE user_id=ANY(%s)", ([w.member, p.user],))
        value = {key: task[key] for key in ('task_name', 'status', 'task_visibility', 'overview', 'due_date', 'to_dos', 'assignees')}
        value.update(task_name='Latest task', assignees=[p.user], status='complete')
        await load('utils.db.tasks').insert_manual_snapshot(connection, task['task_id'], p.user, value)
    async def forbidden(*args, **kwargs):
        raise AssertionError('Meeting read performed a separate person lookup')
    patch_dependency(monkeypatch, w.module, 'load_users', forbidden, required=False)
    status, detail = await w.call('meetings/read', {'org_id': w.org, 'meeting_id': w.meeting})
    assert status == 200
    assert detail['people_mentioned'] == final['people_mentioned']
    assert detail['not_applied'] == final['not_applied'] and 'error_reason' not in detail
    assert detail['tasks'][0]['task_name'] == 'Latest task' and detail['tasks'][0]['status'] == 'complete'
    assert detail['tasks'][0]['assignees'][0]['user_id'] == p.user
    assert detail['tasks'][0]['assignees'][0]['first_name'] == 'renamed'
    assert detail['tasks_created_count'] == 1 and detail['tasks_updated_count'] == 0


@pytest.mark.zoom(16)
async def test_native_existing_task_with_same_name_is_preserved_and_new_tasks_are_added(
        postgres, monkeypatch, tmp_path, candidate, messages):
    from test_information_postgres import add_task
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages)
    original, history = await add_task(p, w.org, [dict(task_name=w.controls.payload['tasks'][0]['task_name'],
                                                     overview='Existing task', assignees=[])])
    assert await w.call() == (204, None)
    row, generated, _ = await stored(p, w.meeting)
    assert len(generated) == 2 and original not in [task['task_id'] for task in generated]
    async with p.pool.connection() as connection:
        existing = await load('utils.db.tasks').load_one_task_full_history(connection, original)
        assert len(existing) == 1 and existing[0]['overview'] == 'Existing task'
        assert existing[0]['task_history_id'] == history[0]


@pytest.mark.zoom(16)
async def test_native_generation_updates_only_selected_internal_meeting(postgres, monkeypatch, tmp_path, candidate, messages):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages)
    other_org = await create_organization(p)
    other = await add_meeting(p, other_org, actual_time=START, meeting_zoom_uuid='selected',
                              transcript_status='ready', summary_status='pending')
    assert await w.call() == (204, None)
    untouched, tasks, _ = await stored(p, other)
    assert untouched['summary_status'] == 'pending' and tasks == []
    assert not (w.paths.summary / f'{other}.json').exists()


@pytest.mark.zoom(16)
@pytest.mark.parametrize('timezone,start,meeting_date,due_date', [
    ('America/Detroit', START, date(2026, 11, 7), date(2026, 11, 8)),
    ('Asia/Tokyo', datetime(2026, 11, 8, 23, 30, tzinfo=UTC), date(2026, 11, 9), date(2026, 11, 10)),
    ('America/New_York', datetime(2026, 1, 1, 4, 30, tzinfo=UTC), date(2025, 12, 31), date(2026, 1, 1)),
    ('America/New_York', datetime(2026, 7, 1, 4, 30, tzinfo=UTC), date(2026, 7, 1), date(2026, 7, 2)),
])
async def test_native_requested_timezone_reaches_model_as_date_and_due_date_stays_date(
        postgres, monkeypatch, tmp_path, candidate, messages, timezone, start, meeting_date, due_date):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, timezone=timezone, start_time=start)
    # The scripted model supplies a known deadline; this checks date context and persistence, not LLM arithmetic.
    w.controls.payload['tasks'] = [proposed(assignees=[w.executive], due_date=due_date.isoformat())]
    assert await w.call() == (204, None)
    human = '\n'.join(str(message.content) for message in w.controls.models[0].inputs[0] if message.type == 'human')
    assert meeting_date.isoformat() in human
    assert start.isoformat() not in human and start.strftime('%H:%M:%S') not in human
    row, tasks, _ = await stored(p, w.meeting)
    assert row['actual_time'] == start
    assert len(tasks) == 1 and type(tasks[0]['due_date']) is date and tasks[0]['due_date'] == due_date


@pytest.mark.zoom(16)
@pytest.mark.parametrize('timezone_fields', [{}, {'timezone': None}, {'timezone': ''},
                                            {'timezone': 'Unknown/Timezone'}, {'timezone': '-05:00'}])
async def test_native_invalid_timezone_preserves_statuses_and_files(
        postgres, monkeypatch, tmp_path, candidate, messages, timezone_fields):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages)
    target = w.paths.summary / f'{w.meeting}.json'
    target.write_text('Existing artifact', encoding='utf-8')
    assert (await w.call(args={'meeting_id': w.meeting} | timezone_fields))[0] == 422
    assert w.controls.builds == 0
    row, tasks, _ = await stored(p, w.meeting)
    assert row['summary_status'] == 'pending' and row['transcript_status'] == 'ready' and tasks == []
    assert target.read_text() == 'Existing artifact'
    assert (w.paths.transcript / f'{w.meeting}.md').read_text() == SOURCE
    assert not (w.paths.temporary / f'{w.meeting}.json').exists()


@pytest.mark.zoom(16)
@pytest.mark.parametrize('visibility,count', [('all', 1), ('executives', 0)])
async def test_native_grouped_actions_remain_one_task_or_one_visibility_skip(
        postgres, monkeypatch, tmp_path, candidate, messages, visibility, count):
    p = postgres
    w = await workflow(p, monkeypatch, tmp_path, candidate, messages, visibility=visibility)
    actions = ['Add a testing account', 'Implement meeting registration', 'Implement task extraction']
    w.controls.payload = submission(meeting_id=w.meeting, topics=['Skeletal product'], people_mentioned=[],
                                    tasks=[proposed(task_name='Develop Zoom features', to_dos=actions,
                                                    assignees=[w.executive, w.member], due_date=None)])
    assert await w.call() == (204, None)
    row, tasks, _ = await stored(p, w.meeting)
    assert row['summary_status'] == 'ready' and len(tasks) == count
    final = json.loads((w.paths.summary / f'{w.meeting}.json').read_text())
    assert final['topics'] == ['Skeletal product'] and len(final['not_applied']) == 1-count
    if tasks:
        assert tasks[0]['task_name'] == 'Develop Zoom features' and tasks[0]['to_dos'] == actions
        assert set(tasks[0]['assignees']) == {w.executive, w.member} and tasks[0]['due_date'] is None
    else:
        skipped = final['not_applied'][0]
        assert skipped['task_name'] == 'Develop Zoom features'
        assert set(skipped) == {'task_name', 'overview', 'to_dos', 'due_date', 'assignees'}
        assert skipped['overview'] == w.controls.payload['tasks'][0]['overview'] and skipped['to_dos'] == actions
        assert {person['user_id'] for person in skipped['assignees']} == {w.executive, w.member}
