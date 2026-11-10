import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from session_support import digest, freeze, function, load
from support import asgi_call, built, events_from_wire, native_graph
from test_postgres import postgres, second_user

pytestmark = [pytest.mark.database, pytest.mark.integration]


@pytest.fixture
async def sessions(postgres):
    p = postgres
    module = load('utils.db.sessions')
    for name in ('load_session', 'check_session', 'upsert_session', 'refresh_session', 'delete_session'):
        function(module, name)
    async with p.pool.connection() as connection:
        schema = (await (await connection.execute('SELECT current_schema() AS name')).fetchone())['name']
        assert schema.startswith('integration_check_'), 'Use test/run_database.py for disposable schema isolation'
    return SimpleNamespace(p=p, sql=module)


async def test_native_session_upsert_refresh_matching_and_cascade(sessions):
    p, sql = sessions.p, sessions.sql
    other = await second_user(p)
    first, replacement, unrelated = (digest(secrets.token_urlsafe(32)) for _ in range(3))
    start = datetime.now(UTC)
    async with p.pool.connection() as c:
        assert await sql.check_session(c, p.user) is False
        await sql.upsert_session(c, p.user, first, start, start + timedelta(hours=1))
        await sql.upsert_session(c, other, unrelated, start, start + timedelta(hours=1))
        original = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (p.user,))).fetchone()
    later = start + timedelta(seconds=1)
    async with p.pool.connection() as c:
        await sql.upsert_session(c, p.user, replacement, later, later + timedelta(hours=1))
        current = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (p.user,))).fetchone()
        assert current == original | dict(ticket=replacement, start_time=later, end_time=later+timedelta(hours=1))
        assert await sql.load_session(c, p.user, first) is None
        assert await sql.load_session(c, other, replacement) is None
        assert (await sql.load_session(c, p.user, replacement))['end_time'] == current['end_time']
        await sql.refresh_session(c, p.user, replacement, start + timedelta(hours=2))
        await sql.refresh_session(c, p.user, replacement, start + timedelta(hours=1))
        await sql.refresh_session(c, p.user, first, start + timedelta(hours=3))
        assert await sql.delete_session(c, p.user, first) == 0
        unchanged = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (p.user,))).fetchone()
        assert unchanged == current | dict(end_time=start+timedelta(hours=2))
        assert await sql.check_session(c, p.user) is True
        await c.execute('DELETE FROM users WHERE user_id=%s', (p.user,))
        assert await sql.check_session(c, p.user) is False
        assert (await sql.load_session(c, other, unrelated))['end_time'] == start + timedelta(hours=1)
        assert await sql.delete_session(c, other, unrelated) == 1
        assert await sql.check_session(c, other) is False


async def test_native_schema_required_password_session_unique_owner_and_foreign_key(sessions):
    import psycopg
    p, sql = sessions.p, sessions.sql
    now, ticket = datetime.now(UTC), digest(secrets.token_urlsafe(32))
    async with p.pool.connection() as c:
        with pytest.raises(psycopg.errors.NotNullViolation):
            async with c.transaction():
                await c.execute('INSERT INTO users (user_name,first_name,last_name,sign_up_ts) VALUES (%s,%s,%s,%s)',
                                (secrets.token_hex(8), '', '', now))
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            async with c.transaction():
                await sql.upsert_session(c, -1, ticket, now, now+timedelta(hours=1))
        await sql.upsert_session(c, p.user, ticket, now, now+timedelta(hours=1))
        with pytest.raises(psycopg.errors.UniqueViolation):
            async with c.transaction():
                await c.execute('INSERT INTO sessions (user_id,ticket,start_time,end_time) VALUES (%s,%s,%s,%s)',
                                (p.user, ticket, now, now+timedelta(hours=1)))
        for field in ('user_id', 'ticket', 'start_time', 'end_time'):
            with pytest.raises(psycopg.errors.NotNullViolation):
                async with c.transaction():
                    await c.execute(f'UPDATE sessions SET {field}=NULL WHERE user_id=%s', (p.user,))


@pytest.mark.parametrize('logout', [False, True])
async def test_native_expired_deletion_commits_despite_401(sessions, monkeypatch, logout):
    p, sql = sessions.p, sessions.sql
    verify = load('utils.verify.verify')
    operation = function(verify, 'validate_session')
    now, ticket = datetime.now(UTC), secrets.token_urlsafe(32)
    freeze(monkeypatch, verify, now)
    async with p.pool.connection() as c:
        await sql.upsert_session(c, p.user, digest(ticket), now-timedelta(hours=1), now)
    with pytest.raises(HTTPException) as raised:
        await operation(p.pool, p.user, ticket, logout=logout)
    assert raised.value.status_code == 401
    assert ('already logged out' in raised.value.detail.lower()) is logout
    async with p.pool.connection() as c:
        assert await sql.check_session(c, p.user) is False


async def test_native_replacement_login_waits_for_authenticated_row_then_invalidates_old_ticket(sessions, monkeypatch):
    p, sql = sessions.p, sessions.sql
    verify = load('utils.verify.verify')
    validate = function(verify, 'validate_session')
    now = datetime.now(UTC)
    old, new = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    async with p.pool.connection() as c:
        await sql.upsert_session(c, p.user, digest(old), now, now+timedelta(hours=1))
    locked, release = asyncio.Event(), asyncio.Event()
    original = sql.load_session
    async def held(connection, user_id, ticket):
        row = await original(connection, user_id, ticket)
        locked.set()
        await release.wait()
        return row
    monkeypatch.setattr(verify, 'load_session', held)
    async with p.pool.connection() as replacement_connection:
        pid = (await (await replacement_connection.execute('SELECT pg_backend_pid() AS pid')).fetchone())['pid']
        async def replace():
            await sql.upsert_session(replacement_connection, p.user, digest(new), now, now+timedelta(hours=1))
            await replacement_connection.commit()
        async with asyncio.TaskGroup() as group:
            authenticated = group.create_task(validate(p.pool, p.user, old))
            await asyncio.wait_for(locked.wait(), 2)
            replacing = group.create_task(replace())
            try:
                async with p.pool.connection() as observer, asyncio.timeout(2):
                    while not (await (await observer.execute(
                        'SELECT cardinality(pg_blocking_pids(%s)) > 0 AS waiting', (pid,))).fetchone())['waiting']:
                        await asyncio.sleep(0.01)
                assert not replacing.done()
            finally:
                release.set()
        assert authenticated.result() is None and replacing.result() is None
    monkeypatch.setattr(verify, 'load_session', original)
    with pytest.raises(HTTPException) as raised:
        await validate(p.pool, p.user, old)
    assert raised.value.status_code == 401
    async with p.pool.connection() as c:
        assert await sql.load_session(c, p.user, digest(new)) is not None


@pytest.fixture
async def account_app(postgres, monkeypatch):
    p = postgres
    main, users = load('main'), load('handlers.users')
    for name in ('handle_create_user', 'handle_login_user', 'handle_logout_user'):
        function(users, name)
    monkeypatch.setattr(main.app.state, 'pool', p.pool, raising=False)
    monkeypatch.setattr(main.app.state, 'guards', {}, raising=False)
    name, password = secrets.token_hex(10), secrets.token_hex(8)
    async def call(path, body, ticket=None):
        # Real scrypt work can exceed the stream harness's short deadline on the test host.
        timeout = 15 if path in {'/users/create', '/users/login'} else 3
        frames = await asgi_call(main.app, body, path=path,
                                 headers={'Authorization':'Bearer '+ticket} if ticket else None, timeout=timeout)
        import json
        raw = b''.join(frame.get('body', b'') for frame in frames)
        return frames[0]['status'], json.loads(raw) if raw else None
    status, created = await call('/users/create', {'args':dict(user_name=name, first_name='', last_name='', password=password)})
    assert status == 201 and set(created) == {'user_id'}
    p.users.append(created['user_id'])
    return SimpleNamespace(p=p, main=main, users=users, call=call, name=name, password=password, user_id=created['user_id'])


async def test_native_account_http_lifecycle_and_failed_endpoint_still_refreshes(account_app, monkeypatch, caplog):
    a = account_app
    sql = load('utils.db.sessions')
    body = {'user_id':a.user_id, 'args':{}}
    async with a.p.pool.connection() as c:
        assert await sql.check_session(c, a.user_id) is False
    status, first = await a.call('/users/login', {'args':dict(user_name=a.name.upper(), password=a.password)})
    assert status == 200 and set(first) == {'user_id', 'ticket', 'end_time'}
    async with a.p.pool.connection() as c:
        stored = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (a.user_id,))).fetchone()
        assert stored['ticket'] == digest(first['ticket']) and first['ticket'] != stored['ticket']
        assert stored['end_time'] - stored['start_time'] == timedelta(hours=1)
        await c.execute('UPDATE sessions SET end_time=%s WHERE user_id=%s',
                        (datetime.now(UTC)+timedelta(seconds=30), a.user_id))
    before = datetime.now(UTC)
    status, rejected = await a.call('/tasks/read', body, first['ticket'])
    after = datetime.now(UTC)
    assert status == 422 and set(rejected) == {'detail'}
    async with a.p.pool.connection() as c:
        refreshed = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (a.user_id,))).fetchone()
        assert before+timedelta(hours=1) <= refreshed['end_time'] <= after+timedelta(hours=1)
        assert refreshed['start_time'] == stored['start_time'] and refreshed['ticket'] == stored['ticket']
    status, second = await a.call('/users/login', {'args':dict(user_name=a.name, password=a.password)})
    assert status == 200 and first['ticket'] != second['ticket']
    async with a.p.pool.connection() as c:
        current = await (await c.execute('SELECT * FROM sessions WHERE user_id=%s', (a.user_id,))).fetchone()
        assert current['session_id'] == stored['session_id']
    assert (await a.call('/users/logout', body, first['ticket']))[0] == 401
    assert (await a.call('/users/logout', body | {'args':{'unexpected':True}}, second['ticket']))[0] == 422
    async with a.p.pool.connection() as c:
        assert await sql.load_session(c, a.user_id, digest(second['ticket'])) is not None
    assert await a.call('/users/logout', body, second['ticket']) == (204, None)
    status, missing = await a.call('/users/logout', body, second['ticket'])
    assert status == 401 and 'already logged out' in missing['detail'].lower()
    assert all(secret not in caplog.text for secret in (a.password, first['ticket'], second['ticket']))


async def test_native_account_creation_and_login_failures_leave_current_session(account_app):
    a = account_app
    args = dict(user_name=a.name, first_name='', last_name='', password=a.password)
    assert (await a.call('/users/create', {'args':args}))[0] == 409
    status, logged_in = await a.call('/users/login', {'args':args})
    assert status == 200
    for name, password in [(a.name, secrets.token_hex(8)), (secrets.token_hex(10), a.password)]:
        assert (await a.call('/users/login', {'args':dict(user_name=name,password=password)}))[0] == 401
    assert (await a.call('/organizations/list', {'user_id':a.user_id,'args':{}}, logged_in['ticket']))[0] == 200


async def test_native_admitted_chat_finishes_after_logout(account_app, monkeypatch, candidate, messages):
    a = account_app
    chat = load('handlers.chat')
    entered, release = asyncio.Event(), asyncio.Event()
    async def build(*args):
        entered.set()
        await release.wait()
        graph, _ = native_graph([[messages.AIMessageChunk(content='completed')]])
        return built(graph)
    monkeypatch.setattr(chat, 'build_agent', build)
    monkeypatch.setattr(a.main.app.state, 'runners', [candidate], raising=False)
    status, login = await a.call('/users/login', {'args':dict(user_name=a.name,password=a.password)})
    assert status == 200
    streaming = asyncio.create_task(asgi_call(a.main.app, {'user_id':a.user_id,'args':{'prompt':'continue'}},
                                            headers={'Authorization':'Bearer '+login['ticket']}))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        assert await a.call('/users/logout', {'user_id':a.user_id,'args':{}}, login['ticket']) == (204, None)
        assert (await a.call('/organizations/list', {'user_id':a.user_id,'args':{}}, login['ticket']))[0] == 401
    finally:
        release.set()
        if not entered.is_set():
            streaming.cancel()
        result = await asyncio.gather(streaming, return_exceptions=True)
    frames = result[0]
    if isinstance(frames, BaseException):
        raise frames
    assert frames[0]['status'] == 200 and events_from_wire(frames)[-1] == ('done', '{"error": false}')
    assert a.main.app.state.guards == {}

