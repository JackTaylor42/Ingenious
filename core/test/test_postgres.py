import asyncio
import os
import uuid
from datetime import UTC,datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio

from support import asgi_call,bind,built,events_from_wire,native_graph

pytestmark=[pytest.mark.database,pytest.mark.integration]


@pytest_asyncio.fixture
async def postgres():
    from psycopg_pool import AsyncConnectionPool
    from psycopg.rows import dict_row
    dsn=os.environ.get('TEST_DATABASE_DSN')
    if not dsn:pytest.fail('--database requires dedicated TEST_DATABASE_DSN; no deployment fallback')
    users=[];orgs=[]
    async with AsyncConnectionPool(dsn,open=False,kwargs={'row_factory':dict_row}) as pool:
        await pool.wait()
        async with pool.connection() as connection:
            row=await (await connection.execute('INSERT INTO users (first_name,last_name,sign_up_ts) VALUES (%s,%s,%s) RETURNING user_id',
                ('contract-test',uuid.uuid4().hex,datetime.now(UTC)))).fetchone()
            users.append(row['user_id'])
        try:yield SimpleNamespace(pool=pool,user=users[0],users=users,orgs=orgs,dsn=dsn)
        finally:
            async with pool.connection() as connection:
                for org in orgs:await connection.execute('DELETE FROM organizations WHERE org_id=%s',(org,))
                for user in users:await connection.execute('DELETE FROM users WHERE user_id=%s',(user,))


async def record(module,pool,user,api='chat'):
    return await module.save_request(pool,user,api,{'prompt':'prompt'},datetime.now(UTC))


async def test_real_roundtrip_and_request_allocation_inversion(postgres,modules,messages):
    db=modules('db');p=postgres
    a=await record(db,p.pool,p.user);b=await record(db,p.pool,p.user)
    other=await record(db,p.pool,p.user,'other')
    request_only=await record(db,p.pool,p.user)
    turn_b=[messages.HumanMessage(content='B',id=str(b)),messages.AIMessage(content='B answer')]
    turn_a=[messages.HumanMessage(content='A',id=str(a)),messages.AIMessage(content='A answer')]
    await db.save_messages(p.pool,b,turn_b)
    await db.save_messages(p.pool,other,messages.HumanMessage(content='excluded'))
    await db.save_messages(p.pool,a,turn_a)
    async with p.pool.connection() as connection:
        assert await modules('common').check_user(connection,p.user)
        assert not await modules('common').check_user(connection,-1)
        rows=await db.load_user_messages(connection,p.user)
    restored=modules('agent').restore_history(rows)
    assert [x.content for x in restored]==['B','B answer','A','A answer']
    assert [r['message_id'] for r in rows]==sorted(r['message_id'] for r in rows)
    assert all(r['request_id']!=request_only for r in rows)
    assert [x.content for x in modules('agent').select_current_messages(restored,str(a))]==['A answer']


async def test_real_batch_failure_keeps_committed_input(postgres,modules,messages,monkeypatch):
    import psycopg
    db=modules('db');p=postgres;rid=await record(db,p.pool,p.user)
    await db.save_messages(p.pool,rid,messages.HumanMessage(content='input',id=str(rid)))
    original=db.db_message
    def invalid_second(msg,ts):
        row=original(msg,ts)
        if msg.content=='second':row['error']=False;row['err_msg']='constraint violation'
        return row
    monkeypatch.setattr(db,'db_message',invalid_second)
    with pytest.raises(psycopg.IntegrityError):
        await db.save_messages(p.pool,rid,[messages.AIMessage(content='first'),messages.AIMessage(content='second')])
    async with p.pool.connection() as connection:
        rows=await db.load_user_messages(connection,p.user)
        request=await (await connection.execute('SELECT request_id FROM requests WHERE request_id=%s',(rid,))).fetchone()
    assert request and len(rows)==1 and rows[0]['message_type']=='human'


async def create_organization(p,position='Executive'):
    async with p.pool.connection() as c:
        await c.execute('SET CONSTRAINTS ALL DEFERRED')
        row=await (await c.execute('INSERT INTO organizations (org_name,leader_id,register_ts) VALUES (%s,%s,%s) RETURNING org_id',
            ('contract-test',p.user,datetime.now(UTC)))).fetchone()
        org=row['org_id']
        await c.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s)',(p.user,org,position))
    p.orgs.append(org)
    return org


async def test_deferred_creation_accepts_executive_and_rejects_member(postgres):
    import psycopg
    assert await create_organization(postgres)
    with pytest.raises(psycopg.IntegrityError):await create_organization(postgres,'Member')


@pytest.mark.parametrize('operation',['demote','delete_membership','delete_leader'])
async def test_leader_invariants_immediate(postgres,operation):
    import psycopg
    p=postgres;org=await create_organization(p)
    sql,params={
        'demote':('UPDATE belongs SET position=%s WHERE user_id=%s AND org_id=%s',('Member',p.user,org)),
        'delete_membership':('DELETE FROM belongs WHERE user_id=%s AND org_id=%s',(p.user,org)),
        'delete_leader':('DELETE FROM users WHERE user_id=%s',(p.user,))}[operation]
    with pytest.raises(psycopg.IntegrityError):
        async with p.pool.connection() as c:await c.execute(sql,params)


async def test_deferred_check_skips_deleted_organization(postgres):
    p=postgres;org=await create_organization(p)
    async with p.pool.connection() as c:
        await c.execute('SET CONSTRAINTS ALL DEFERRED')
        await c.execute('UPDATE belongs SET position=%s WHERE user_id=%s AND org_id=%s',('Member',p.user,org))
        await c.execute('DELETE FROM organizations WHERE org_id=%s',(org,))
    p.orgs.remove(org)


async def test_request_cascade_removes_messages(postgres,modules,messages):
    db=modules('db');p=postgres;rid=await record(db,p.pool,p.user)
    ids=await db.save_messages(p.pool,rid,messages.HumanMessage(content='x'))
    async with p.pool.connection() as c:
        await c.execute('DELETE FROM requests WHERE request_id=%s',(rid,))
        row=await (await c.execute('SELECT message_id FROM messages WHERE message_id=%s',(ids[0],))).fetchone()
        assert row is None


async def test_actual_chat_stores_history_in_postgres(postgres,modules,messages,candidate,monkeypatch):
    main=modules('main');chat=modules('chat');db=modules('db');p=postgres
    monkeypatch.setenv('DATABASE_DSN',p.dsn)
    bind(monkeypatch,main,'load_runners',lambda *args:(candidate,))
    graph,_=native_graph([[messages.AIMessageChunk(content='stored answer')]])
    bind(monkeypatch,chat,'build_agent',AsyncMock(return_value=built(graph)))
    async with main.app.router.lifespan_context(main.app):
        frames=await asgi_call(main.app,{'user_id':p.user,'args':{'prompt':'stored question'}})
        assert frames[0]['status']==200 and events_from_wire(frames)[-1][0]=='done'
        assert main.app.state.guards=={}
    async with p.pool.connection() as c:rows=await db.load_user_messages(c,p.user)
    restored=modules('agent').restore_history(rows)
    assert [m.text for m in restored]==['stored question','stored answer']


async def second_user(p):
    async with p.pool.connection() as c:
        row=await (await c.execute('INSERT INTO users (first_name,last_name,sign_up_ts) VALUES (%s,%s,%s) RETURNING user_id',
            ('contract-test',uuid.uuid4().hex,datetime.now(UTC)))).fetchone()
    p.users.append(row['user_id'])
    return row['user_id']


@pytest.mark.parametrize('position,accepted',[('Executive',True),('Member',False)])
async def test_reassignment_requires_executive_membership(postgres,position,accepted):
    import psycopg
    p=postgres;org=await create_organization(p);user=await second_user(p)
    async with p.pool.connection() as c:
        await c.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s)',(user,org,position))
    async def change():
        async with p.pool.connection() as c:
            await c.execute('UPDATE organizations SET leader_id=%s WHERE org_id=%s',(user,org))
    if accepted:await change()
    else:
        with pytest.raises(psycopg.IntegrityError):await change()


async def test_user_filter_excludes_other_conversation(postgres,modules,messages):
    p=postgres;db=modules('db');other=await second_user(p)
    rid=await record(db,p.pool,other)
    await db.save_messages(p.pool,rid,messages.HumanMessage(content='other user'))
    async with p.pool.connection() as c:
        assert await db.load_user_messages(c,p.user)==[]
        assert len(await db.load_user_messages(c,other))==1


async def test_leadership_serialization_waits_then_uses_current_role(postgres):
    import psycopg
    p=postgres;org=await create_organization(p);user=await second_user(p)
    async with p.pool.connection() as c:
        await c.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s)',(user,org,'Executive'))
    async with p.pool.connection() as demotion, p.pool.connection() as promotion:
        await demotion.execute('UPDATE belongs SET position=%s WHERE user_id=%s AND org_id=%s',('Member',user,org))
        entered=asyncio.Event()
        async def promote():
            entered.set()
            await promotion.execute('UPDATE organizations SET leader_id=%s WHERE org_id=%s',(user,org))
        task=asyncio.create_task(promote())
        try:
            await entered.wait()
            # An explicit database lock query distinguishes actual waiting from a slow task.
            pid=promotion.info.backend_pid
            async with p.pool.connection() as observer:
                async with asyncio.timeout(2):
                    while True:
                        row=await (await observer.execute('SELECT wait_event_type FROM pg_stat_activity WHERE pid=%s',(pid,))).fetchone()
                        if row and row['wait_event_type']=='Lock':break
                        await asyncio.sleep(0.01)
                assert not task.done()
                assert await (await observer.execute('SELECT leader_id FROM organizations WHERE org_id=%s',(org,))).fetchone()
            await demotion.commit()
            with pytest.raises(psycopg.IntegrityError):await task
            await promotion.rollback()
        finally:
            if not task.done():task.cancel()
            await asyncio.gather(task,return_exceptions=True)
