import asyncio
import os
import secrets
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from psycopg.rows import dict_row

from session_support import password_hash

from zoom_support import function, load, tokens

pytestmark = [pytest.mark.database, pytest.mark.integration]


@pytest.fixture
async def zoom_database():
    dsn=os.environ.get('TEST_DATABASE_DSN')
    if not dsn:pytest.skip('Requires dedicated TEST_DATABASE_DSN')
    try:
        connection=await psycopg.AsyncConnection.connect(dsn,row_factory=dict_row,connect_timeout=3)
    except psycopg.Error as error:
        pytest.fail('Dedicated test database unavailable: '+type(error).__name__,pytrace=False)
    users=[]
    try:
        schema=(await (await connection.execute('SELECT current_schema() AS name')).fetchone())['name']
        assert schema.startswith('integration_check_'), 'Use test/run_database.py; native Zoom tests require its disposable schema'
        for _ in range(3):
            name='zoom_'+secrets.token_hex(8)
            row=await (await connection.execute(
                'INSERT INTO users (user_name,first_name,last_name,password_hash,sign_up_ts) VALUES (%s,%s,%s,%s,%s) RETURNING user_id',
                (name,'zoom','test',password_hash(),datetime.now(UTC)))).fetchone()
            users.append(row['user_id'])
        await connection.commit()
        yield connection,dsn,users
    finally:
        if users and not connection.closed:
            await connection.rollback()
            await connection.execute('DELETE FROM users WHERE user_id = ANY(%s)',(users,))
            await connection.commit()
        await connection.close()


@pytest.mark.zoom(1)
async def test_native_schema_allows_shared_identity_preserves_tokens_and_cascades(zoom_database):
    connection,dsn,users=zoom_database;issued=tokens()
    columns=await (await connection.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name='credentials'")).fetchall()
    assert {row['column_name'] for row in columns}=={'user_id','issuer','issuer_user_id','access_token','refresh_token','access_token_expires_at','created_at'}
    for user_id in users[:2]:
        await connection.execute(
            'INSERT INTO credentials (user_id,issuer,issuer_user_id,access_token,refresh_token,access_token_expires_at) VALUES (%s,%s,%s,%s,%s,%s)',
            (user_id,'zoom','shared',issued['access_token'],issued['refresh_token'],issued['access_token_expires_at']))
    await connection.execute('DELETE FROM users WHERE user_id=%s',(users[0],))
    rows=await (await connection.execute('SELECT * FROM credentials WHERE user_id = ANY(%s)',(users,))).fetchall()
    assert len(rows)==1 and rows[0]['user_id']==users[1]


@pytest.mark.zoom(2)
async def test_native_shared_update_reconnect_created_at_and_deletion(zoom_database):
    connection,dsn,users=zoom_database;module=load('utils.db.credentials')
    upsert=function(module,'upsert_credential');update=function(module,'update_issuer_credentials')
    delete=function(module,'delete_issuer_credentials');read=function(module,'load_credential')
    old=tokens();new=tokens()
    for user_id,subject in zip(users,['shared','shared','other']):
        await upsert(connection,user_id,'zoom',subject,old)
    created=(await read(connection,users[0],'zoom'))['created_at']
    shared_created=(await read(connection,users[1],'zoom'))['created_at']
    await upsert(connection,users[0],'zoom','shared',new)
    assert (await read(connection,users[0],'zoom'))['created_at']>created
    assert await update(connection,'zoom','shared',new)==2
    first=await read(connection,users[0],'zoom');second=await read(connection,users[1],'zoom')
    assert first['access_token']==second['access_token']==new['access_token']
    assert second['created_at']==shared_created
    assert (await read(connection,users[2],'zoom'))['access_token']==old['access_token']
    assert await delete(connection,'zoom','shared')==2
    assert await read(connection,users[0],'zoom') is None
    assert await read(connection,users[1],'zoom') is None
    assert await read(connection,users[2],'zoom') is not None


@pytest.mark.zoom(6)
async def test_native_group_locks_wait_and_return_committed_replacement(zoom_database):
    observer,dsn,users=zoom_database;module=load('utils.db.credentials')
    upsert=function(module,'upsert_credential');lock=function(module,'lock_issuer_credentials')
    update=function(module,'update_issuer_credentials');old=tokens();new=tokens()
    for user_id,subject in zip(users,['shared','shared','other']):
        await upsert(observer,user_id,'zoom',subject,old)
    await observer.commit()
    async with await psycopg.AsyncConnection.connect(dsn,row_factory=dict_row) as owner:
        async with await psycopg.AsyncConnection.connect(dsn,row_factory=dict_row) as waiter:
            async with await psycopg.AsyncConnection.connect(dsn,row_factory=dict_row) as independent:
                assert [row['user_id'] for row in await lock(owner,'zoom','shared')]==sorted(users[:2])
                async with asyncio.TaskGroup() as group:
                    pending=group.create_task(lock(waiter,'zoom','shared'))
                    try:
                        async with asyncio.timeout(3):
                            while True:
                                row=await (await observer.execute('SELECT pg_blocking_pids(%s) AS blockers',(waiter.info.backend_pid,))).fetchone()
                                if owner.info.backend_pid in row['blockers']:break
                                await asyncio.sleep(.01)
                        assert not pending.done()
                        async with asyncio.timeout(1):
                            assert len(await lock(independent,'zoom','other'))==1
                            # FOR KEY SHARE compatibility distinguishes the agreed lock mode.
                            await independent.execute('SELECT user_id FROM credentials WHERE user_id=%s AND issuer=%s FOR KEY SHARE',(users[0],'zoom'))
                            await independent.rollback()
                        await update(owner,'zoom','shared',new)
                        await owner.commit()
                    finally:
                        await owner.rollback()
                assert all(row['access_token']==new['access_token'] for row in pending.result())
                await waiter.rollback()


@pytest.mark.zoom(6)
@pytest.mark.parametrize('outcome', ['success', 'rejected', 'temporary'])
@pytest.mark.parametrize('operation', ['check_zoom_access', 'refresh_zoom_tokens'])
async def test_native_access_holds_group_locks_and_commits_before_return(zoom_database, monkeypatch, outcome, operation):
    from fastapi import HTTPException
    from psycopg_pool import AsyncConnectionPool
    from zoom_support import freeze
    observer, dsn, users = zoom_database
    module = load('utils.zoom.zoom'); sql = load('utils.db.credentials'); freeze(monkeypatch, module)
    old, new, latest = tokens(0 if operation == 'check_zoom_access' else 3600), tokens(), tokens()
    for user_id, identity in zip(users, ['shared', 'shared', 'other']):
        await sql.upsert_credential(observer, user_id, 'zoom', identity, old)
    await observer.commit()
    entered, release = asyncio.Event(), asyncio.Event()
    calls = []
    async def refresh(client, refresh_token):
        assert refresh_token == (new['refresh_token'] if calls and outcome == 'success' else old['refresh_token'])
        calls.append(refresh_token); entered.set()
        await release.wait()
        if outcome == 'temporary':
            raise HTTPException(502, 'Unable to communicate with Zoom.')
        return None if outcome == 'rejected' else new if len(calls) == 1 else latest
    monkeypatch.setattr(module, '_exchange_zoom_refresh_token', refresh)
    async with AsyncConnectionPool(dsn, open=False, kwargs={'row_factory': dict_row}) as pool:
        async def access(user_id):
            try:
                return await getattr(module, operation)(pool, object(), user_id)
            except HTTPException as error:
                return error.status_code
        async with asyncio.timeout(8), asyncio.TaskGroup() as group:
            first = group.create_task(access(users[0]))
            await entered.wait()
            second = group.create_task(access(users[1]))
            try:
                async with asyncio.timeout(3):
                    while True:
                        # PostgreSQL otherwise caches activity within this observer transaction.
                        await observer.execute("SELECT pg_stat_clear_snapshot()")
                        blocked = (await (await observer.execute(
                            "SELECT EXISTS (SELECT 1 FROM pg_stat_activity WHERE datname=current_database() "
                            "AND wait_event_type='Lock' AND cardinality(pg_blocking_pids(pid)) > 0) AS waiting"
                        )).fetchone())['waiting']
                        if blocked:
                            break
                        await asyncio.sleep(.01)
                assert not first.done() and not second.done() and len(calls) == 1
                async with asyncio.timeout(1):
                    assert len(await sql.lock_issuer_credentials(observer, 'zoom', 'other')) == 1
                    await observer.execute('SELECT user_id FROM credentials WHERE user_id=%s FOR KEY SHARE', (users[0],))
                    await observer.rollback()
            finally:
                release.set()
        expected = dict(access_token=new['access_token'],issuer_user_id='shared') if outcome == 'success' else 403 if outcome == 'rejected' else 502
        assert first.result() == expected
        assert second.result() == (dict(access_token=latest['access_token'],issuer_user_id='shared') if outcome == 'success' else expected)
        assert len(calls) == (1 if outcome == 'rejected' else 2)
    rows = await (await observer.execute("SELECT * FROM credentials WHERE issuer='zoom' AND issuer_user_id='shared' ORDER BY user_id")).fetchall()
    if outcome == 'rejected':
        assert rows == []
    else:
        pair = latest if outcome == 'success' else old
        assert len(rows) == 2 and all(all(row[key] == value for key, value in pair.items()) for row in rows)
    assert (await sql.load_credential(observer, users[2], 'zoom'))['access_token'] == old['access_token']


@pytest.mark.zoom(5)
async def test_native_connect_rollback_and_deleted_actor(zoom_database, monkeypatch):
    from types import SimpleNamespace
    from fastapi import HTTPException
    from psycopg_pool import AsyncConnectionPool
    from zoom_support import request
    observer, dsn, users = zoom_database
    handler, sql = load('handlers.zoom'), load('utils.db.credentials')
    protocol = load('utils.zoom.zoom')
    old, new = tokens(), tokens()
    for user_id in users[:2]:
        await sql.upsert_credential(observer, user_id, 'zoom', 'shared', old)
    await observer.commit()
    async def parse(*args):
        return dict(user_id=users[0], args={'code': secrets.token_urlsafe(24)})
    async def exchange(*args):
        return new
    async def identity(*args):
        return 'shared'
    async def fail(*args):
        raise RuntimeError('Synthetic shared update failure')
    for name, value in [('parse_api_request', parse), ('exchange_zoom_code', exchange),
                        ('load_zoom_user_id', identity), ('update_issuer_credentials', fail)]:
        monkeypatch.setattr(handler if name == 'parse_api_request' else protocol, name, value)
    async with AsyncConnectionPool(dsn, open=False, kwargs={'row_factory': dict_row}) as pool:
        incoming = request(app=SimpleNamespace(state=SimpleNamespace(pool=pool, zoom_client=object())))
        with pytest.raises(RuntimeError):
            await handler.handle_connect_zoom(incoming)
        for user_id in users[:2]:
            assert (await sql.load_credential(observer, user_id, 'zoom'))['access_token'] == old['access_token']
        await observer.rollback()
        await observer.execute('DELETE FROM users WHERE user_id=%s', (users[0],))
        await observer.commit()
        monkeypatch.setattr(protocol, 'update_issuer_credentials', sql.update_issuer_credentials)
        with pytest.raises(HTTPException) as error:
            await handler.handle_connect_zoom(incoming)
        assert error.value.status_code == 422 and error.value.detail == 'User not found.'
        assert (await sql.load_credential(observer, users[1], 'zoom'))['access_token'] == old['access_token']


@pytest.mark.zoom(5)
async def test_native_code_only_callback_commits_shared_tokens(monkeypatch, zoom_database):
    from urllib.parse import urlencode
    import httpx
    from psycopg_pool import AsyncConnectionPool
    from support import asgi_call
    observer, dsn, users = zoom_database
    handler, sql = load('handlers.zoom'), load('utils.db.credentials')
    old, new = tokens(), tokens()
    for user_id, identity in zip(users, ['shared', 'shared', 'previous']):
        await sql.upsert_credential(observer, user_id, 'zoom', identity, old)
    created_at = (await sql.load_credential(observer, users[2], 'zoom'))['created_at']
    await observer.commit()
    code = secrets.token_urlsafe(24)
    monkeypatch.setenv('ZOOM_TEST_USER_ID', str(users[2]))
    monkeypatch.setenv('ZOOM_CLIENT_ID', secrets.token_urlsafe(24))
    monkeypatch.setenv('ZOOM_CLIENT_SECRET', secrets.token_urlsafe(24))
    monkeypatch.setenv('ZOOM_REDIRECT_URL', 'https://callback.example.test/oauth/zoom/callback')
    calls = []
    def respond(incoming):
        calls.append(incoming)
        return httpx.Response(200, json=dict(access_token=new['access_token'], refresh_token=new['refresh_token'], expires_in=3600)) if incoming.url.host == 'zoom.us' else httpx.Response(200, json={'id': 'shared'})
    async with AsyncConnectionPool(dsn, open=False, kwargs={'row_factory': dict_row}) as pool:
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            app = load('main').app
            monkeypatch.setattr(app.state, 'pool', pool, raising=False)
            monkeypatch.setattr(app.state, 'zoom_client', client, raising=False)
            frames = await asgi_call(app, {}, path='/oauth/zoom/callback', method='GET', query=urlencode({'code': code}).encode())
    assert frames[0]['status'] == 204 and b''.join(frame.get('body', b'') for frame in frames) == b'' and len(calls) == 2
    rows = await (await observer.execute('SELECT * FROM credentials WHERE user_id=ANY(%s) ORDER BY user_id', (users,))).fetchall()
    assert len(rows) == 3 and all(row['issuer_user_id'] == 'shared' for row in rows)
    assert all(row['access_token'] == new['access_token'] and row['refresh_token'] == new['refresh_token'] for row in rows)
    assert len({row['access_token_expires_at'] for row in rows}) == 1
    assert next(row for row in rows if row['user_id'] == users[2])['created_at'] == created_at
