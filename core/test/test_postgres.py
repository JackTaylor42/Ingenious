import os
import uuid
from datetime import UTC,datetime
from contextlib import nullcontext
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
            # Each fixture needs a distinct lowercase username within varchar(30).
            row=await (await connection.execute('INSERT INTO users (user_name,first_name,last_name,sign_up_ts) VALUES (%s,%s,%s,%s) RETURNING user_id',
                (uuid.uuid4().hex[:30],'contract-test',uuid.uuid4().hex,datetime.now(UTC)))).fetchone()
            users.append(row['user_id'])
        try:yield SimpleNamespace(pool=pool,user=users[0],users=users,orgs=orgs,dsn=dsn)
        finally:
            async with pool.connection() as connection:
                for org in orgs:await connection.execute('DELETE FROM organizations WHERE org_id=%s',(org,))
                for user in users:await connection.execute('DELETE FROM users WHERE user_id=%s',(user,))


async def record(module,pool,user,api='chat'):
    async with pool.connection() as connection:
        request_id=await module.save_request(connection,user,api,{'prompt':'prompt'},datetime.now(UTC))
    return request_id


# Native tests prepare messages before acquiring the caller-owned batch transaction.
async def save(module,pool,request_id,messages):
    from utils.harness.agent import db_message
    messages=messages if isinstance(messages,list) else [messages]
    message_ts=datetime.now(UTC)
    rows=[db_message(message,message_ts) for message in messages]
    async with pool.connection() as connection:
        ids=await module.save_messages(connection,request_id,rows)
    return ids


async def test_real_roundtrip_and_request_allocation_inversion(postgres,modules,messages):
    db=modules('db');p=postgres
    a=await record(modules('common'),p.pool,p.user);b=await record(modules('common'),p.pool,p.user)
    other=await record(modules('common'),p.pool,p.user,'other')
    request_only=await record(modules('common'),p.pool,p.user)
    turn_b=[messages.HumanMessage(content='B',id=str(b)),messages.AIMessage(content='B answer')]
    turn_a=[messages.HumanMessage(content='A',id=str(a)),messages.AIMessage(content='A answer')]
    await save(db,p.pool,b,turn_b)
    await save(db,p.pool,other,messages.HumanMessage(content='excluded'))
    await save(db,p.pool,a,turn_a)
    async with p.pool.connection() as connection:
        assert await modules('users').check_user(connection,p.user)
        assert not await modules('users').check_user(connection,-1)
        rows=await db.load_user_messages(connection,p.user)
    restored=modules('agent').restore_history(rows)
    assert [x.content for x in restored]==['B','B answer','A','A answer']
    assert [r['message_id'] for r in rows]==sorted(r['message_id'] for r in rows)
    assert all(r['request_id']!=request_only for r in rows)
    assert [x.content for x in modules('agent').select_current_messages(restored,str(a))]==['A answer']


async def test_real_batch_failure_keeps_committed_input(postgres,modules,messages,monkeypatch):
    import psycopg
    db=modules('db');p=postgres;rid=await record(modules('common'),p.pool,p.user)
    await save(db,p.pool,rid,messages.HumanMessage(content='input',id=str(rid)))
    conversion=modules('agent');original=conversion.db_message
    def invalid_second(msg,ts):
        row=original(msg,ts)
        if msg.content=='second':row['error']=False;row['err_msg']='constraint violation'
        return row
    monkeypatch.setattr(conversion,'db_message',invalid_second)
    with pytest.raises(psycopg.IntegrityError):
        await save(db,p.pool,rid,[messages.AIMessage(content='first'),messages.AIMessage(content='second')])
    async with p.pool.connection() as connection:
        rows=await db.load_user_messages(connection,p.user)
    async with p.pool.connection() as connection:
        request=await (await connection.execute('SELECT request_id FROM requests WHERE request_id=%s',(rid,))).fetchone()
    assert request and len(rows)==1 and rows[0]['message_type']=='human'


async def create_organization(p,position='Executive'):
    async with p.pool.connection() as c:
        await c.execute('SET CONSTRAINTS organizations_leader_membership DEFERRED')
        row=await (await c.execute('INSERT INTO organizations (org_name,leader_id,register_ts) VALUES (%s,%s,%s) RETURNING org_id',
            # Unique names keep duplicate-name errors from masking leadership checks.
            ('contract-test-'+uuid.uuid4().hex,p.user,datetime.now(UTC)))).fetchone()
        org=row['org_id']
        await c.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s)',(p.user,org,position))
    p.orgs.append(org)
    return org


@pytest.mark.parametrize('position',['Executive','Member'])
async def test_creation_leaves_leader_position_to_api(postgres,position):
    assert await create_organization(postgres,position)


@pytest.mark.parametrize('operation',['delete_membership','delete_leader'])
async def test_leader_foreign_keys_immediate(postgres,operation):
    import psycopg
    p=postgres;org=await create_organization(p)
    sql,params={
        'delete_membership':('DELETE FROM belongs WHERE user_id=%s AND org_id=%s',(p.user,org)),
        'delete_leader':('DELETE FROM users WHERE user_id=%s',(p.user,))}[operation]
    with pytest.raises(psycopg.IntegrityError):
        async with p.pool.connection() as c:await c.execute(sql,params)


async def test_leader_demotion_leaves_position_check_to_api(postgres):
    p=postgres;org=await create_organization(p)
    async with p.pool.connection() as c:
        await c.execute('UPDATE belongs SET position=%s WHERE user_id=%s AND org_id=%s',('Member',p.user,org))
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT position FROM belongs WHERE user_id=%s AND org_id=%s',(p.user,org))).fetchone()
    assert row['position']=='Member'


async def test_request_cascade_removes_messages(postgres,modules,messages):
    db=modules('db');p=postgres;rid=await record(modules('common'),p.pool,p.user)
    ids=await save(db,p.pool,rid,messages.HumanMessage(content='x'))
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
        # Generic parsing commits input even when chat-specific prompt validation fails.
        invalid=await asgi_call(main.app,{'user_id':p.user,'args':{'prompt':' '}})
        assert invalid[0]['status']==422 and main.app.state.guards=={}
    async with p.pool.connection() as connection:
        rows=await db.load_user_messages(connection,p.user)
    restored=modules('agent').restore_history(rows)
    assert [m.text for m in restored]==['stored question','stored answer']
    # Request-only input must remain outside the conversation history.
    async with p.pool.connection() as c:
        records=await (await c.execute('SELECT request_args FROM requests WHERE user_id=%s ORDER BY request_id',
            (p.user,))).fetchall()
    assert records==[{'request_args':{'prompt':'stored question'}},{'request_args':{'prompt':' '}}]


async def second_user(p):
    async with p.pool.connection() as c:
        # Additional users follow the same required-name contract as the primary fixture.
        row=await (await c.execute('INSERT INTO users (user_name,first_name,last_name,sign_up_ts) VALUES (%s,%s,%s,%s) RETURNING user_id',
            (uuid.uuid4().hex[:30],'contract-test',uuid.uuid4().hex,datetime.now(UTC)))).fetchone()
    p.users.append(row['user_id'])
    return row['user_id']


# Membership remains a database constraint; position validation belongs to the API.
@pytest.mark.parametrize('position',['Executive','Member',None])
async def test_reassignment_checks_membership_without_position_trigger(postgres,position):
    import psycopg
    p=postgres;org=await create_organization(p);user=await second_user(p)
    if position is not None:
        async with p.pool.connection() as c:
            await c.execute('INSERT INTO belongs (user_id,org_id,position) VALUES (%s,%s,%s)',(user,org,position))
    # Either role is accepted by SQL; a user without membership still fails the FK.
    with nullcontext() if position is not None else pytest.raises(psycopg.errors.ForeignKeyViolation):
        async with p.pool.connection() as c:
            await c.execute('UPDATE organizations SET leader_id=%s WHERE org_id=%s',(user,org))
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT leader_id FROM organizations WHERE org_id=%s',(org,))).fetchone()
    # Rejected reassignment must leave the committed original leader unchanged.
    assert row['leader_id']==(user if position is not None else p.user)


async def test_user_filter_excludes_other_conversation(postgres,modules,messages):
    p=postgres;db=modules('db');other=await second_user(p)
    rid=await record(modules('common'),p.pool,other)
    await save(db,p.pool,rid,messages.HumanMessage(content='other user'))
    async with p.pool.connection() as connection:
        assert await db.load_user_messages(connection,p.user)==[]
        assert len(await db.load_user_messages(connection,other))==1


# DEPRECATED: An explicit database lock query distinguishes actual waiting from a slow task.
# Leadership role validation and serialization are API responsibilities, not trigger behavior.
# Titles must round-trip beyond the former limit without introducing a nonblank rule.
@pytest.mark.parametrize('title',['x'*31,'Meeting 世界 '*512,'',None])
async def test_meeting_title_accepts_long_text_but_requires_a_value(postgres,title):
    import psycopg
    p=postgres;org=await create_organization(p)
    # NULL remains invalid even though text no longer has an application length cap.
    with pytest.raises(psycopg.errors.NotNullViolation) if title is None else nullcontext():
        async with p.pool.connection() as c:
            row=await (await c.execute(
                'INSERT INTO meetings (meeting_title,meeting_zoom_uuid,meeting_zoom_number,meeting_zoom_link,'
                # Explicit ownership and visibility retain the normal meeting contract.
                'scheduled_time,meeting_visibility,org_id,user_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) '
                'RETURNING meeting_title,transcript_status,summary_status',
                (title,uuid.uuid4().hex,1,'https://example.invalid/meeting',datetime.now(UTC),'all',org,p.user))).fetchone()
            assert row['meeting_title']==title
            # Omitting artifact statuses must still preserve the agreed pending defaults.
            assert row['transcript_status']==row['summary_status']=='pending'


# DEPRECATED: Meeting evidence and manual authorship are alternative sources, not exclusive ones.
# Every snapshot now has exactly one source: meeting evidence or a manual editor.
@pytest.mark.parametrize('from_meeting,from_editor',[(True,False),(False,True),(True,True),(False,False)])
async def test_task_history_requires_exactly_one_source(postgres,from_meeting,from_editor):
    import psycopg
    p=postgres;org=await create_organization(p)
    # Task ownership remains required independently of snapshot provenance.
    async with p.pool.connection() as c:
        row=await (await c.execute('INSERT INTO tasks (org_id) VALUES (%s) RETURNING task_id',
            (org,))).fetchone()
    meeting=123 if from_meeting else None
    editor=p.user if from_editor else None
    # Source IDs may outlive their original rows, so a historical meeting ID is valid.
    with nullcontext() if from_meeting != from_editor else pytest.raises(psycopg.errors.CheckViolation):
        async with p.pool.connection() as c:
            saved=await (await c.execute(
                'INSERT INTO tasks_history (task_id,meeting_id,editor,task_name,status,overview,task_visibility) '
                # Complete snapshot fields accompany either provenance choice.
                'VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING meeting_id,editor',
                (row['task_id'],meeting,editor,'task','incomplete','','all'))).fetchone()
            assert saved==dict(meeting_id=meeting,editor=editor)


# Account removal must preserve attribution and allow repeated manual edits.
async def test_manual_task_history_keeps_editor_after_account_deletion(postgres):
    p=postgres;org=await create_organization(p);editor=await second_user(p)
    # The editor is not the organization leader, so account deletion is permitted.
    async with p.pool.connection() as c:
        row=await (await c.execute('INSERT INTO tasks (org_id) VALUES (%s) RETURNING task_id',
            (org,))).fetchone()
        # Multiple manual snapshots by the same editor must remain distinct history.
        for _ in range(2):
            await c.execute('INSERT INTO tasks_history (task_id,editor,task_name,status,overview,task_visibility) VALUES (%s,%s,%s,%s,%s,%s)',
                (row['task_id'],editor,'task','incomplete','','all'))
        await c.execute('DELETE FROM users WHERE user_id=%s',(editor,))
        # The historical editor value remains even after the referenced user is gone.
        snapshots=await (await c.execute('SELECT editor FROM tasks_history WHERE task_id=%s ORDER BY task_history_id',
            (row['task_id'],))).fetchall()
        assert snapshots==[dict(editor=editor),dict(editor=editor)]


# Each complete snapshot must explicitly record one of the agreed visibility values.
@pytest.mark.parametrize('visibility',['all','executives',None,'unknown'])
async def test_task_history_visibility_is_required(postgres,visibility):
    import psycopg
    p=postgres;org=await create_organization(p)
    # Stable task creation no longer supplies visibility.
    async with p.pool.connection() as c:
        row=await (await c.execute('INSERT INTO tasks (org_id) VALUES (%s) RETURNING task_id',
            (org,))).fetchone()
    error=psycopg.errors.NotNullViolation if visibility is None else psycopg.errors.InvalidTextRepresentation
    # Invalid snapshot visibility must fail rather than acquiring a permissive default.
    with nullcontext() if visibility in ('all','executives') else pytest.raises(error):
        async with p.pool.connection() as c:
            saved=await (await c.execute(
                'INSERT INTO tasks_history (task_id,editor,task_name,status,overview,task_visibility) '
                # The editor-only source remains valid for manual visibility changes.
                'VALUES (%s,%s,%s,%s,%s,%s) RETURNING task_visibility',
                (row['task_id'],p.user,'task','incomplete','',visibility))).fetchone()
            assert saved['task_visibility']==visibility


# Access uses the latest snapshot before filtering, never an older permissive version.
@pytest.mark.parametrize('before,after',[('all','executives'),('executives','all')])
async def test_latest_visibility_governs_all_task_history(postgres,before,after):
    p=postgres;org=await create_organization(p)
    async with p.pool.connection() as c:
        row=await (await c.execute('INSERT INTO tasks (org_id) VALUES (%s) RETURNING task_id',
            (org,))).fetchone()
        # A second task without any history must not acquire implicit public visibility.
        await c.execute('INSERT INTO tasks (org_id) VALUES (%s)',(org,))
        for age,visibility in enumerate((before,after)):
            await c.execute(
                'INSERT INTO tasks_history (task_id,editor,task_name,status,overview,task_visibility,task_history_ts) '
                # Reversed timestamps ensure history ID, rather than time, selects current state.
                "VALUES (%s,%s,%s,%s,%s,%s,CURRENT_TIMESTAMP - %s * INTERVAL '1 day')",
                (row['task_id'],p.user,'task','incomplete','',visibility,age))
        visible=await (await c.execute(
            'SELECT history.task_visibility FROM tasks '
            # Select the current rule independently of the visibility being requested.
            'JOIN LATERAL (SELECT task_visibility FROM tasks_history WHERE task_id=tasks.task_id '
            'ORDER BY task_history_id DESC LIMIT 1) latest ON true '
            'JOIN tasks_history history ON history.task_id=tasks.task_id '
            "WHERE tasks.org_id=%s AND latest.task_visibility='all' "
            # All historical versions become visible together under the latest public rule.
            'ORDER BY history.task_history_id',(org,))).fetchall()
        assert visible==([dict(task_visibility=before),dict(task_visibility=after)] if after=='all' else [])
