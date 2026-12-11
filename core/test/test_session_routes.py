from pathlib import Path

import pytest

from session_support import load
from support import Database, asgi_call


@pytest.mark.parametrize('path', [
    '/chat', '/users/delete', '/users/logout', '/organizations/read', '/organizations/list',
    '/organizations/search', '/organizations/register', '/organizations/delete', '/organizations/add-member',
    '/organizations/member-role-preview', '/organizations/member-role',
    '/organizations/roles/list', '/organizations/roles/create', '/organizations/roles/update', '/organizations/roles/set-default',
    '/organizations/roles/delete', '/organizations/remove-member', '/organizations/leave', '/tasks/list', '/tasks/create', '/tasks/read',
    '/tasks/history', '/tasks/overview', '/tasks/to-dos', '/tasks/due-date', '/tasks/status', '/tasks/visibility',
    '/tasks/assignees', '/tasks/delete', '/meetings/list', '/meetings/read', '/meetings/summary',
    '/meetings/proposed-task', '/meetings/apply-tasks', '/meetings/visibility-preview', '/meetings/visibility', '/meetings/delete', '/zoom/connect',
    '/zoom/meeting/check', '/zoom/meeting/add', '/zoom/meeting/sessions', '/zoom/meeting/transcript',
])
async def test_every_protected_frontend_route_rejects_missing_bearer_before_action(path, monkeypatch):
    main = load('main')
    pool = Database()
    monkeypatch.setattr(main.app.state, 'pool', pool, raising=False)
    monkeypatch.setattr(main.app.state, 'chat_guards', {}, raising=False)
    frames = await asgi_call(main.app, {'user_id':7, 'args':{}}, path=path)
    assert frames[0]['status'] == 401
    assert not pool.events and main.app.state.chat_guards == {}


@pytest.mark.parametrize('route', ['create', 'login', 'logout'])
@pytest.mark.parametrize('method', ['GET', 'PUT'])
async def test_account_routes_keep_framework_method_rejection(route, method):
    frames = await asgi_call(load('main').app, {}, path='/users/'+route, method=method)
    assert frames[0]['status'] == 405


def test_session_catalog_requires_all_planned_functions():
    import ast
    root = Path(__file__).resolve().parents[1]
    expected = {
        'utils/common/credential.py': {'hash_password', 'verify_password', 'validate_api_request', 'validate_session'},
        'utils/db/users.py': {'insert_user', 'load_user_password', 'check_user'},
        'utils/db/sessions.py': {'load_session', 'upsert_session', 'refresh_session', 'delete_session'},
        'handlers/users.py': {'handle_create_user', 'handle_login_user', 'handle_logout_user', 'handle_delete_user'},
    }
    for filename, names in expected.items():
        path = root/filename
        assert path.is_file(), f'Session implementation pending: {filename}; see test/session.md'
        tree = ast.parse(path.read_text())
        definitions = {node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert names <= definitions
        if filename.startswith('utils/db/'):
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    assert not (node.module or '').startswith(('handlers', 'utils.', 'main'))
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    assert node.func.attr not in {'connection', 'commit', 'rollback', 'close'}


def test_fresh_schema_declares_password_and_session_contract():
    source = (Path(__file__).resolve().parents[1]/'db/create.sql').read_text().lower()
    assert 'password_hash text not null' in source
    assert 'create table sessions' in source
    table = source.split('create table sessions', 1)[1].split(');', 1)[0]
    assert all(field in table for field in ('session_id', 'user_id', 'ticket', 'start_time', 'end_time'))
    assert 'unique' in table and 'on delete cascade' in table
    for table_name in ('users', 'organizations', 'roles', 'belongs'):
        assert f'insert into {table_name}' not in source
