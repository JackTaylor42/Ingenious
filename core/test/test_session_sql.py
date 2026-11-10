import asyncio
import secrets
from datetime import timedelta

import pytest

from session_support import NOW, digest, function, load, password_hash
from support import Database


CASES = [
    ('users', 'insert_user'), ('users', 'load_user_login'),
    ('sessions', 'load_session'), ('sessions', 'check_session'),
    ('sessions', 'upsert_session'), ('sessions', 'refresh_session'), ('sessions', 'delete_session'),
]


def arguments(name):
    ticket = digest(secrets.token_urlsafe(32))
    return {
        'insert_user': ('account', '', '', password_hash(), NOW),
        'load_user_login': ('account',),
        'load_session': (7, ticket), 'check_session': (7,),
        'upsert_session': (7, ticket, NOW, NOW + timedelta(hours=1)),
        'refresh_session': (7, ticket, NOW + timedelta(hours=1)), 'delete_session': (7, ticket),
    }[name]


@pytest.mark.parametrize('module,name', CASES)
@pytest.mark.parametrize('found', [False, True])
async def test_sql_results_parameterization_and_caller_ownership(module, name, found):
    operation = function(load('utils.db.' + module), name)
    db = Database()
    args = arguments(name)
    row = {'user_id': 7} if name == 'insert_user' else {'end_time': NOW} if name == 'load_session' else {'user_id': 7, 'password_hash': password_hash()}
    db.row = {'exists': found} if name == 'check_session' else row if found else None
    db.rowcount = int(found)
    result = await operation(db, *args)
    expected = (7 if found else None) if name == 'insert_user' else found if name == 'check_session' else int(found) if name == 'delete_session' else None if name in {'upsert_session', 'refresh_session'} else db.row
    assert result == expected
    assert len(db.calls) == 1 and not db.committed and not db.released
    assert not any(event.startswith(('lease', 'transaction')) for event in db.events)
    query, params = db.calls[0]
    sql = ' '.join(query.lower().split())
    assert params is not None
    assert all(value in params for value in args)
    assert '%s' in query
    if name == 'insert_user':
        assert 'on conflict (user_name) do nothing' in sql and 'returning user_id' in sql
        assert args[3] not in query
    if name == 'load_user_login':
        assert 'password_hash' in sql and 'where user_name = %s' in sql and 'select *' not in sql
    if name == 'load_session':
        assert 'for update' in sql and 'user_id = %s' in sql and 'ticket = %s' in sql
    if name == 'upsert_session':
        assert 'on conflict (user_id) do update' in sql
        updates = sql.split('do update', 1)[1]
        assert all(field in updates for field in ('ticket', 'start_time', 'end_time'))
        assert 'session_id' not in updates and 'delete' not in sql
    if name == 'refresh_session':
        assert 'greatest(' in sql and 'user_id = %s' in sql and 'ticket = %s' in sql
        updates = sql.split('set', 1)[1].split('where', 1)[0]
        assert all(field not in updates for field in ('ticket', 'start_time', 'session_id'))
    if name == 'delete_session':
        assert 'where' in sql and 'user_id = %s' in sql and 'ticket = %s' in sql


@pytest.mark.parametrize('module,name', CASES)
@pytest.mark.parametrize('cancel', [False, True])
async def test_sql_failure_and_cancellation_propagate_without_owning_transaction(module, name, cancel):
    operation = function(load('utils.db.' + module), name)
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic database failure')
    db = Database(fail='execute', error=error)
    with pytest.raises(type(error)) as raised:
        await operation(db, *arguments(name))
    assert raised.value is error and not db.released and not db.committed


@pytest.mark.parametrize('module,name', [case for case in CASES if case[1] in
                                        {'insert_user', 'load_user_login', 'load_session', 'check_session'}])
@pytest.mark.parametrize('cancel', [False, True])
async def test_sql_fetch_failures_do_not_become_missing_rows(module, name, cancel):
    operation = function(load('utils.db.' + module), name)
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic fetch failure')
    db = Database(fail='fetch', error=error)
    with pytest.raises(type(error)) as raised:
        await operation(db, *arguments(name))
    assert raised.value is error and not db.committed and not db.released
