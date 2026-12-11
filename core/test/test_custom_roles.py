"""Custom-role and proposal behavior through the registered API and native PostgreSQL."""
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from psycopg.errors import ForeignKeyViolation

from information_support import response
from session_support import load, session_headers
from summary_support import SOURCE, START, isolate, proposed, submission
from support import asgi_call
from test_information_postgres import add_meeting
from test_postgres import postgres, second_user


@pytest.fixture
def app(monkeypatch):
    app = load('main').app
    for key in ('search', 'chat_guards', 'meeting_guards'):
        monkeypatch.setattr(app.state, key, {}, raising=False)
    return app


def test_custom_role_routes_replace_leadership_transfer(app):
    routes = [(route.path, route.status_code) for route in app.routes
              if 'POST' in (getattr(route, 'methods', None) or ())]
    expected = [
        ('/organizations/roles/list', 200),
        ('/organizations/roles/create', 201),
        ('/organizations/roles/update', 204),
        ('/organizations/roles/set-default', 204),
        ('/organizations/roles/delete', 204),
        ('/meetings/proposed-task', 200),
        ('/meetings/apply-tasks', 201),
    ]
    assert [contract for contract in expected if routes.count(contract) != 1] == []
    assert all(path != '/organizations/transfer-leadership' for path, _ in routes)


@pytest.fixture
async def org_api(postgres, app, monkeypatch):
    p = postgres
    monkeypatch.setattr(app.state, 'pool', p.pool, raising=False)

    async def call(route, args=None, *, user=None):
        user = p.user if user is None else user
        headers = await session_headers(p.pool, user)
        return response(await asgi_call(app, {'user_id': user, 'args': args or {}},
                                        path='/' + route, headers=headers))

    async def register():
        status, result = await call('organizations/register', {'org_name': uuid4().hex})
        assert status == 201
        org = result['org_id']
        p.orgs.append(org)
        return org

    async def join(org):
        user = await second_user(p)
        assert await call('organizations/add-member', {'org_id': org}, user=user) == (204, None)
        return user

    async def role(org, name, *, meeting=False, task=False):
        status, result = await call('organizations/roles/create', dict(
            org_id=org, role_name=name, can_edit_meeting=meeting, can_edit_task=task))
        assert status == 201
        return result['role_id']

    async def assign(org, user, role_id, *, actor=None):
        return await call('organizations/member-role', dict(
            org_id=org, member_user_id=user, role_id=role_id), user=actor)

    return SimpleNamespace(call=call, register=register, join=join, role=role, assign=assign)


@pytest.mark.database
async def test_role_administration_and_last_president(org_api, postgres):
    api = org_api
    org = await api.register()
    guest = await api.join(org)
    outsider = await second_user(postgres)
    status, body = await api.call('organizations/roles/list', {'org_id': org}, user=guest)
    assert status == 200
    assert body['default_role_id'] == 2
    assert [(r['role_id'], r['can_edit_meeting'], r['can_edit_task']) for r in body['roles']] == [
        (1, True, True), (2, False, False)]
    assert (await api.call('organizations/roles/list', {'org_id': org}, user=outsider))[0] == 422
    args = dict(org_id=org, role_name='  ReviewER ', can_edit_meeting=True, can_edit_task=False)
    assert (await api.call('organizations/roles/create', args, user=guest))[0] == 422
    assert (await api.call('organizations/roles/create', args | {'role_name': 'x' * 21}))[0] == 422
    reviewer = await api.role(org, '  ReviewER ', meeting=True)
    assert (await api.call('organizations/roles/create', args | {'role_name': 'reviewer'}))[0] == 409
    _, body = await api.call('organizations/roles/list', {'org_id': org})
    assert next(r for r in body['roles'] if r['role_id'] == reviewer)['role_name'] == 'reviewer'
    assert (await api.call('organizations/roles/update',
                           dict(org_id=org, role_id=1, can_edit_task=False)))[0] == 422
    assert await api.call('organizations/roles/update',
                          dict(org_id=org, role_id=2, can_edit_task=True)) == (204, None)
    assert (await api.call('organizations/roles/delete',
                           dict(org_id=org, role_id=1, replacement_role_id=reviewer)))[0] == 422
    assert (await api.assign(org, postgres.user, 2))[0] == 409
    assert (await api.call('organizations/leave', {'org_id': org}))[0] == 409
    assert (await api.call('users/delete'))[0] == 409
    assert (await api.assign(org, outsider, 1))[0] == 422
    assert (await api.assign(org, postgres.user, 1))[0] == 409
    assert await api.assign(org, guest, 1) == (204, None)
    assert (await api.assign(org, guest, 2))[0] == 422
    assert await api.call('users/delete') == (204, None)
    assert (await api.call('organizations/leave', {'org_id': org}, user=guest))[0] == 409


@pytest.mark.database
async def test_default_role_changes_only_future_memberships(org_api):
    api = org_api
    org = await api.register()
    guest = await api.join(org)
    editor = await api.role(org, 'editor', meeting=True, task=True)
    foreign = await api.role(await api.register(), 'foreign')
    route = 'organizations/roles/set-default'
    args = dict(org_id=org, role_id=editor)
    assert (await api.call(route, args, user=guest))[0] == 422
    assert (await api.call(route, args | {'role_id': foreign}))[0] == 422
    assert await api.call(route, args) == (204, None)
    assert (await api.call(route, args))[0] == 409
    assert (await api.call('organizations/add-member', {'org_id': org}, user=guest))[0] == 409

    newcomer = await api.join(org)
    _, catalog = await api.call('organizations/roles/list', {'org_id': org}, user=newcomer)
    assert catalog['default_role_id'] == editor
    _, roster = await api.call('organizations/read', {'org_id': org}, user=newcomer)
    by_user = {person['user_id']: person for person in roster['people']}
    assert by_user[guest]['role_id'] == 2
    assert by_user[newcomer]['role_id'] == editor
    assert by_user[newcomer]['can_edit_meeting'] and by_user[newcomer]['can_edit_task']

    assert await api.call(route, args | {'role_id': 1}) == (204, None)
    assert await api.call('organizations/leave', {'org_id': org}, user=guest) == (204, None)
    assert await api.call('organizations/add-member', {'org_id': org}, user=guest) == (204, None)
    _, roster = await api.call('organizations/read', {'org_id': org}, user=guest)
    by_user = {person['user_id']: person['role_id'] for person in roster['people']}
    assert by_user[guest] == 1
    assert by_user[newcomer] == editor


@pytest.mark.database
async def test_deleting_guest_replaces_the_default_and_current_references(org_api, postgres, app):
    api = org_api
    org = await api.register()
    guest = await api.join(org)
    replacement = await api.role(org, 'reader')
    meeting = await add_meeting(postgres, org, meeting_visibility=[2])
    status, task = await api.call('tasks/create', dict(
        org_id=org, task_name='Deliverable', task_visibility=[1, 2], assignee_ids=[guest]))
    assert status == 201
    args = dict(org_id=org, role_id=2, replacement_role_id=replacement)

    app.state.meeting_guards[meeting] = 'pending-summary'
    assert (await api.call('organizations/roles/delete', args))[0] == 409
    assert app.state.meeting_guards.pop(meeting) == 'pending-summary'
    _, catalog = await api.call('organizations/roles/list', {'org_id': org}, user=guest)
    assert catalog['default_role_id'] == 2

    assert await api.call('organizations/roles/delete', args) == (204, None)
    newcomer = await api.join(org)
    _, catalog = await api.call('organizations/roles/list', {'org_id': org}, user=newcomer)
    assert catalog['default_role_id'] == replacement
    assert {row['role_id'] for row in catalog['roles']} == {1, replacement}
    _, roster = await api.call('organizations/read', {'org_id': org}, user=newcomer)
    by_user = {person['user_id']: person['role_id'] for person in roster['people']}
    assert by_user[guest] == by_user[newcomer] == replacement
    _, detail = await api.call('meetings/read', {'meeting_id': meeting}, user=newcomer)
    assert detail['meeting_visibility'] == [replacement]
    _, history = await api.call('tasks/history', {'task_id': task['task_id']}, user=newcomer)
    assert [entry['task_visibility'] for entry in history['history']] == [[1, replacement], [1]]
    assert [assignee['user_id'] for assignee in history['history'][0]['assignees']] == [guest]


@pytest.mark.database
async def test_default_role_foreign_key_rejects_roles_from_other_organizations(org_api, postgres):
    org = await org_api.register()
    foreign = await org_api.role(await org_api.register(), 'foreign')

    with pytest.raises(ForeignKeyViolation) as error:
        async with postgres.pool.connection() as connection:
            await connection.execute('UPDATE organizations SET default_role_id = %s WHERE org_id = %s', (foreign, org))
    assert error.value.diag.constraint_name == 'organizations_default_role_fkey'
    _, catalog = await org_api.call('organizations/roles/list', {'org_id': org})
    assert catalog['default_role_id'] == 2


@pytest.mark.database
async def test_visibility_checks_and_role_replacement_share_meeting_guard(org_api, postgres, app):
    api = org_api
    org = await api.register()
    editor = await api.join(org)
    old = await api.role(org, 'editor', task=True)
    replacement = await api.role(org, 'replacement')
    foreign = await api.role(await api.register(), 'foreign')
    assert await api.assign(org, editor, old) == (204, None)
    fields = dict(org_id=org, task_name='Deliverable', assignee_ids=[editor])
    for failed in (fields, fields | {'task_visibility': []}, fields | {'task_visibility': [old, foreign]}):
        assert (await api.call('tasks/create', failed, user=editor))[0] == 422
    status, created = await api.call('tasks/create', fields | {'task_visibility': [old, old]}, user=editor)
    assert status == 201
    task = created['task_id']
    args = dict(org_id=org, task_id=task)
    assert (await api.call('tasks/visibility', args | {'task_visibility': [replacement]}, user=editor))[0] == 422
    assert (await api.call('tasks/create', dict(org_id=org, task_name='All', task_visibility=None)))[0] == 201
    meeting = await add_meeting(postgres, org, meeting_visibility=[old])
    delete = dict(org_id=org, role_id=old, replacement_role_id=replacement)
    app.state.meeting_guards[meeting] = 'pending-summary'
    assert (await api.call('organizations/roles/delete', delete))[0] == 409
    assert app.state.meeting_guards.pop(meeting) == 'pending-summary'
    _, original = await api.call('tasks/history', {'task_id': task}, user=editor)
    assert len(original['history']) == 1
    assert original['history'][0]['task_visibility'] == [old]
    assert await api.call('organizations/roles/delete', delete) == (204, None)
    _, catalog = await api.call('organizations/roles/list', {'org_id': org})
    assert catalog['default_role_id'] == 2
    _, detail = await api.call('meetings/read', {'meeting_id': meeting}, user=editor)
    assert detail['meeting_visibility'] == [replacement]
    _, history = await api.call('tasks/history', {'task_id': task}, user=editor)
    assert [row['task_visibility'] for row in history['history']] == [[replacement], []]
    assert [a['user_id'] for a in history['history'][0]['assignees']] == [editor]
    assert (await api.call('tasks/status', args | {'status': 'complete'}, user=editor))[0] == 422


@pytest.mark.database
async def test_summary_proposals_remain_after_repeated_application(org_api, postgres, monkeypatch, tmp_path):
    api = org_api
    org = await api.register()
    extractor, editor, guest = [await api.join(org) for _ in range(3)]
    meeting_role = await api.role(org, 'extractor', meeting=True)
    task_role = await api.role(org, 'task editor', task=True)
    assert await api.assign(org, extractor, meeting_role) == (204, None)
    assert await api.assign(org, editor, task_role) == (204, None)
    handler = load('handlers.meetings')
    paths = isolate(monkeypatch, tmp_path)
    meeting = await add_meeting(postgres, org, actual_time=START, transcript_status='ready',
                                meeting_visibility=[meeting_role, task_role])
    (paths.transcript / f'{meeting}.md').write_text(SOURCE, encoding='utf-8')

    async def model(*args):
        paths.temporary.mkdir(parents=True, exist_ok=True)
        payload = submission(meeting, people_mentioned=[guest], tasks=[proposed(assignees=[editor, guest])])
        (paths.temporary / f'{meeting}.json').write_text(json.dumps(payload), encoding='utf-8')

    monkeypatch.setattr(handler, 'run_summary_agent', model)
    monkeypatch.setattr(load('main').app.state, 'summary_runner', object(), raising=False)
    args = {'meeting_id': meeting}
    assert (await api.call('meetings/summary', args | {'timezone': 'UTC'}, user=editor))[0] == 422
    assert await api.call('meetings/summary', args | {'timezone': 'UTC'}, user=extractor) == (204, None)
    _, detail = await api.call('meetings/read', args, user=editor)
    assert detail['applied_tasks'] == []
    proposal, = detail['proposed_tasks']
    assert {a['user_id'] for a in proposal['assignees']} == {editor, guest}
    proposal_id = proposal['proposed_task_id']
    selected = args | {'proposed_task_ids': [proposal_id, proposal_id], 'task_visibility': [task_role, 2]}
    assert (await api.call('meetings/proposed-task', args | {'proposed_task_id': proposal_id},
                           user=guest))[0] == 422
    status, content = await api.call('meetings/proposed-task', args | {'proposed_task_id': proposal_id}, user=editor)
    assert status == 200 and content['to_dos'] == proposed()['to_dos']
    assert (await api.call('meetings/apply-tasks', selected, user=extractor))[0] == 422
    assert (await api.call('meetings/apply-tasks', selected | {'proposed_task_ids': [proposal_id, 999999]},
                           user=editor))[0] == 422
    artifact = paths.summary / f'{meeting}.json'
    original = artifact.read_bytes()
    for _ in range(2):
        assert (await api.call('meetings/apply-tasks', selected, user=editor))[0] == 201
    assert artifact.read_bytes() == original
    _, after = await api.call('meetings/read', args, user=editor)
    assert after['proposed_tasks'] == detail['proposed_tasks']
    created = [task['task_id'] for task in after['applied_tasks']]
    assert len(set(created)) == len(created) == 2
    assert (await api.call('meetings/read', args, user=guest))[0] == 422
    assert (await api.call('tasks/read', {'task_id': created[0]}, user=guest))[0] == 200
    assert await api.call('tasks/delete', {'org_id': org, 'task_id': created[0]}, user=editor) == (204, None)
    assert (await api.call('meetings/apply-tasks', selected | {'task_visibility': [task_role]}, user=editor))[0] == 201
    _, after_delete = await api.call('meetings/read', args, user=editor)
    assert len(after_delete['applied_tasks']) == 2
    assert any({a['user_id'] for a in task['assignees']} == {editor} for task in after_delete['applied_tasks'])
    assert artifact.read_bytes() == original


@pytest.mark.database
async def test_linked_visibility_checks_both_flags_and_updates_only_readable_tasks(org_api, postgres):
    from test_information_postgres import add_task

    api = org_api
    org = await api.register()
    editor = await api.join(org)
    guest = await api.join(org)
    role_id = await api.role(org, 'meeting editor', meeting=True)
    assert await api.assign(org, editor, role_id) == (204, None)
    meeting = await add_meeting(postgres, org, meeting_visibility=None)
    visible, _ = await add_task(postgres, org, [dict(
        meeting_id=meeting, task_visibility=None, assignees=[guest], status='complete')])
    hidden, _ = await add_task(postgres, org, [dict(
        meeting_id=meeting, task_visibility=[2], assignees=[guest])])
    args = dict(org_id=org, meeting_id=meeting, meeting_visibility=[role_id], apply_to_linked_tasks=True)
    assert (await api.call('meetings/visibility', args, user=editor))[0] == 422
    assert (await api.call('meetings/visibility-preview', args, user=editor))[0] == 422
    assert await api.call('organizations/roles/update',
                          dict(org_id=org, role_id=role_id, can_edit_task=True)) == (204, None)
    assert (await api.call('tasks/status', dict(org_id=org, task_id=hidden, status='complete'), user=editor))[0] == 422
    status, preview = await api.call('meetings/visibility-preview', args, user=editor)
    assert status == 200
    affected, = preview['modified_tasks']
    assert affected['task_id'] == visible
    assert [a['user_id'] for a in affected['removed_assignees']] == [guest]
    assert await api.call('meetings/visibility', args, user=editor) == (204, None)
    _, changed = await api.call('tasks/history', {'task_id': visible})
    _, untouched = await api.call('tasks/history', {'task_id': hidden})
    assert [entry['task_visibility'] for entry in changed['history']] == [[role_id], None]
    assert changed['history'][0]['assignees'] == []
    assert len(untouched['history']) == 1 and untouched['history'][0]['task_visibility'] == [2]


@pytest.mark.database
async def test_last_president_blocks_account_delete_before_any_membership_cleanup(org_api, postgres):
    api = org_api
    shared = await api.register()
    sole = await api.register()
    other = await api.join(shared)
    assert await api.assign(shared, other, 1) == (204, None)
    assert (await api.call('users/delete'))[0] == 409
    async with postgres.pool.connection() as connection:
        rows = await (await connection.execute(
            'SELECT org_id, role_id FROM belongs WHERE user_id = %s ORDER BY org_id',
            (postgres.user,))).fetchall()
    assert [(r['org_id'], r['role_id']) for r in rows] == [(shared, 1), (sole, 1)]


@pytest.mark.database
async def test_role_change_preview_and_apply_remove_only_lost_assignments(org_api):
    api = org_api
    org = await api.register()
    member = await api.join(org)
    role = await api.role(org, 'reviewer')
    assert await api.assign(org, member, role) == (204, None)
    fields = dict(org_id=org, task_name='Review', assignee_ids=[member])
    status, private = await api.call('tasks/create', fields | {'task_visibility': [1, role]})
    assert status == 201
    status, public = await api.call('tasks/create', fields | {'task_visibility': None})
    assert status == 201
    assert await api.call('tasks/status', dict(
        org_id=org, task_id=private['task_id'], status='complete')) == (204, None)
    move = dict(org_id=org, member_user_id=member, role_id=2)
    status, preview = await api.call('organizations/member-role-preview', move)
    assert status == 200
    assert [row['task_id'] for row in preview['removed_assignment']] == [private['task_id']]
    assert (await api.call('tasks/read', private, user=member))[0] == 200
    assert await api.call('organizations/member-role', move) == (204, None)
    assert (await api.call('tasks/read', private, user=member))[0] == 422
    _, history = await api.call('tasks/history', private)
    current, previous, _ = history['history']
    assert current['status'] == previous['status'] == 'complete'
    assert current['assignees'] == []
    assert [assignee['user_id'] for assignee in previous['assignees']] == [member]
    _, unchanged = await api.call('tasks/history', public)
    assert len(unchanged['history']) == 1
    assert [assignee['user_id'] for assignee in unchanged['history'][0]['assignees']] == [member]


@pytest.mark.database
async def test_updated_api_routes_with_native_schema_and_mocked_providers(org_api, postgres, app, monkeypatch, tmp_path):
    from unittest.mock import AsyncMock

    api = org_api
    org = await api.register()
    guest = await api.join(org)
    role_id = await api.role(org, 'coordinator', meeting=True, task=True)
    assert await api.assign(org, guest, role_id) == (204, None)
    assert (await api.call('organizations/search', {'query': ''}, user=guest))[0] == 200
    _, memberships = await api.call('organizations/list', user=guest)
    assert any(row['org_id'] == org and row['role_id'] == role_id for row in memberships['organizations'])
    _, roster = await api.call('organizations/read', {'org_id': org}, user=guest)
    assert any(person['user_id'] == guest and person['role_id'] == role_id for person in roster['people'])

    zoom = load('handlers.zoom')
    paths = isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(app.state, 'zoom_client', object(), raising=False)
    number = 98765432101
    for name, result in {
        'check_zoom_access': dict(access_token='mock-zoom-access', issuer_user_id='mock-host'),
        'load_zoom_registration': dict(scheduled_time=START, join_url='https://example.invalid/mock'),
        'load_zoom_past_sessions': [dict(uuid='mock-session', start_time=START, end_time=START)],
        'load_zoom_past_session': dict(id=number, host_id='mock-host', start_time=START),
        'load_zoom_meeting_summary': dict(summary_content=SOURCE),
    }.items():
        monkeypatch.setattr(zoom, name, AsyncMock(return_value=result))
    status, item = await api.call('zoom/meeting/add', dict(org_id=org, title='Mock meeting',
        meeting_visibility=[role_id], zoom_number=number), user=guest)
    assert status == 201
    meeting = item['meeting_id']
    _, sessions = await api.call('zoom/meeting/sessions', {'meeting_id': meeting}, user=guest)
    assert sessions['sessions'][0]['uuid'] == 'mock-session'
    assert await api.call('zoom/meeting/transcript', dict(meeting_id=meeting, uuid='mock-session'), user=guest) == (204, None)
    assert (paths.transcript / f'{meeting}.md').read_text() == SOURCE
    _, meetings = await api.call('meetings/list', {'org_id': org}, user=guest)
    assert {row['meeting_id'] for row in meetings['meetings']} == {meeting}

    status, item = await api.call('tasks/create', dict(org_id=org, task_name='Mock task',
        task_visibility=None), user=guest)
    assert status == 201
    task = dict(org_id=org, task_id=item['task_id'])
    for route, fields in (
        ('tasks/overview', {'overview': 'Updated'}),
        ('tasks/to-dos', {'to_dos': ['Verify']}),
        ('tasks/due-date', {'due_date': '2026-12-31'}),
        ('tasks/assignees', {'add': [guest], 'remove': []}),
        ('tasks/status', {'status': 'complete'}),
        ('tasks/visibility', {'task_visibility': [role_id]}),
    ):
        assert await api.call(route, task | fields, user=guest) == (204, None), route
    _, current = await api.call('tasks/read', task, user=guest)
    assert current['status'] == 'complete'
    status, _ = await api.call('tasks/list', {'org_id': org, 'scope': 'mine'}, user=guest)
    assert status == 200
    _, history = await api.call('tasks/history', task, user=guest)
    assert len(history['history']) == 7
    assert await api.call('tasks/delete', task, user=guest) == (204, None)
    assert await api.call('meetings/delete', dict(org_id=org, meeting_id=meeting), user=guest) == (204, None)
    assert not (paths.transcript / f'{meeting}.md').exists()
    assert await api.call('organizations/remove-member', dict(org_id=org, member_user_id=guest)) == (204, None)
    assert await api.call('organizations/add-member', {'org_id': org}, user=guest) == (204, None)
    assert await api.call('organizations/leave', {'org_id': org}, user=guest) == (204, None)
    assert await api.call('organizations/delete', {'org_id': org}) == (204, None)


@pytest.mark.database
async def test_chat_sse_uses_updated_organization_roster(org_api, postgres, app, monkeypatch):
    from rag_support import invoke
    from support import events_from_wire
    from utils.harness.toolbox import build_tools

    api = org_api
    org = await api.register()
    guest = await api.join(org)
    reviewer = await api.role(org, 'chat reviewer')
    assert await api.assign(org, guest, reviewer) == (204, None)

    async def run_model(runner, history, queue, state, pool):
        roster = next(tool for tool in build_tools() if tool.name == 'get_organization_roster')
        result = await invoke(roster, {'org_id': org}, run_context=state)
        members = json.loads(result.content)['Members']
        member = next(item for item in members if item['User ID'] == guest)
        assert member['Role ID'] == reviewer
        await queue.put(('text', member['Role name']))
        await queue.put(('completed', None))

    monkeypatch.setattr(app.state, 'runner', object(), raising=False)
    monkeypatch.setattr(load('handlers.chat'), 'run_agent', run_model)
    headers = await session_headers(postgres.pool, guest)
    frames = await asgi_call(app, dict(user_id=guest, args=dict(prompt='Who can review?', timezone='UTC')),
                             path='/chat', headers=headers)
    assert frames[0]['status'] == 200
    assert events_from_wire(frames) == [('message', 'chat reviewer'), ('done', '{"error": false}')]
