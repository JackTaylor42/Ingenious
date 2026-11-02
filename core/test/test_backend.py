import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from support import Database,asgi_call,bind,built,events_from_wire,native_graph

pytestmark=pytest.mark.integration


@pytest.fixture
def backend(modules,messages,candidate,monkeypatch):
    main=modules('main');chat=modules('chat');db=modules('db')
    trace=[];requests=[];rows=[];pool=Database()
    controls=SimpleNamespace(build_error=None,save_error=None,build_gate=None,save_gate=None,
                             entered=asyncio.Event(),saving=asyncio.Event(),builds=0,models=[])
    class Pool:
        def __init__(self,*args,**kwargs):pass
        async def __aenter__(self):trace.append('startup');return pool
        async def __aexit__(self,*args):trace.append('shutdown')
    bind(monkeypatch,main,'AsyncConnectionPool',Pool)
    bind(monkeypatch,main,'load_runners',lambda *args:(candidate,))
    monkeypatch.setenv('DATABASE_DSN','dbname=ingenious_test_not_connected')
    async def exists(connection,user):return user in {7,8}
    async def record(pool,user,api,args,ts):
        rid=len(requests)+1;requests.append(dict(request_id=rid,user_id=user,args=args,api=api));trace.append('request');return rid
    async def save(pool,rid,values):
        values=values if isinstance(values,list) else [values]
        generated=not values or not isinstance(values[0],messages.HumanMessage)
        if generated:
            controls.saving.set()
            if controls.save_gate:await controls.save_gate.wait()
            if controls.save_error:raise controls.save_error
        trace.append('final' if generated else 'human')
        ids=[]
        from datetime import UTC,datetime
        for value in values:
            row=db.db_message(value,datetime.now(UTC));row.update(request_id=rid,message_id=len(rows)+1)
            rows.append(row);ids.append(row['message_id'])
        return ids
    async def history(connection,user):
        trace.append('history');ids={r['request_id'] for r in requests if r['user_id']==user}
        return [r for r in rows if r['request_id'] in ids]
    for name,value in [('check_user',exists),('save_request',record),('save_messages',save),('load_user_messages',history)]:
        bind(monkeypatch,chat,name,value)
    async def build(*args):
        trace.append('build');controls.builds+=1;controls.entered.set()
        if controls.build_gate and controls.builds==1:await controls.build_gate.wait()
        if controls.build_error:raise controls.build_error
        graph,model=native_graph([[messages.AIMessageChunk(content='hello\n'),messages.AIMessageChunk(content='世界')]])
        controls.models.append(model)
        client=SimpleNamespace(aclose=AsyncMock(side_effect=lambda:trace.append('close')))
        return built(graph,[client])
    bind(monkeypatch,chat,'build_agent',build)
    return SimpleNamespace(app=main.app,trace=trace,requests=requests,rows=rows,controls=controls,pool=pool)


async def test_whole_lifetime_chat_and_guard_reuse(backend):
    b=backend
    async def send(frame):
        if frame['type']=='http.response.start':b.trace.append('sse')
        if b'event: done' in frame.get('body',b''):b.trace.append('done')
    async with b.app.router.lifespan_context(b.app):
        for _ in range(2):
            frames=await asgi_call(b.app,{'user_id':7,'args':{'prompt':'prompt'}},send_hook=send)
            assert frames[0]['status']==200
            events=events_from_wire(frames)
            assert ''.join(x for name,x in events if name=='message')=='hello\n世界'
            assert events[-1][0]=='done' and json.loads(events[-1][1])=={'error':False}
            assert b.app.state.guards=={}
        assert [r['message_type'] for r in b.rows]==['human','ai','human','ai']
        assert [m.text for m in b.controls.models[1].inputs[0]]==['prompt','hello\n世界','prompt']
        assert b.trace[:10]==['startup','request','human','history','sse','build','close','final','done','request']
    assert b.trace[-1]=='shutdown'


@pytest.mark.parametrize('body,status',[({},422),({'user_id':True,'args':{'prompt':'x'}},422),
    ({'user_id':7,'args':{'prompt':' '}},422),({'user_id':99,'args':{'prompt':'x'}},404),
    (b'{',422)])
async def test_preparation_errors_are_http_without_persistence(backend,body,status):
    async with backend.app.router.lifespan_context(backend.app):
        frames=await asgi_call(backend.app,body)
        assert frames[0]['status']==status and not backend.requests and not backend.rows
        assert backend.controls.builds==0 and backend.app.state.guards=={}


@pytest.mark.parametrize('phase',['build','save'])
async def test_failure_after_sse_is_error_done_and_keeps_input(backend,phase,canary):
    setattr(backend.controls,phase+'_error',RuntimeError(canary))
    async with backend.app.router.lifespan_context(backend.app):
        frames=await asgi_call(backend.app,{'user_id':7,'args':{'prompt':'x'}})
        assert frames[0]['status']==200
        events=events_from_wire(frames)
        assert [name for name,_ in events][-2:]==['error','done']
        assert json.loads(events[-1][1])=={'error':True} and canary not in str(events)
        assert len(backend.requests)==1 and [r['message_type'] for r in backend.rows]==['human']
        assert backend.app.state.guards=={}


async def test_done_waits_for_database_completion(backend):
    b=backend;b.controls.save_gate=asyncio.Event();seen=[]
    async def send(frame):seen.append(frame)
    async with b.app.router.lifespan_context(b.app):
        task=asyncio.create_task(asgi_call(b.app,{'user_id':7,'args':{'prompt':'x'}},send_hook=send))
        try:
            await asyncio.wait_for(b.controls.saving.wait(),1)
            assert all(name!='done' for name,_ in events_from_wire(seen))
            assert b.app.state.guards
        finally:b.controls.save_gate.set()
        await task
        assert events_from_wire(seen)[-1][0]=='done'


@pytest.mark.parametrize('phase',['build','save'])
async def test_disconnect_cancels_work_and_releases_guard(backend,phase):
    b=backend;gate=asyncio.Event();setattr(b.controls,phase+'_gate',gate)
    disconnect=asyncio.Event()
    async with b.app.router.lifespan_context(b.app):
        task=asyncio.create_task(asgi_call(b.app,{'user_id':7,'args':{'prompt':'x'}},disconnect=disconnect))
        await asyncio.wait_for((b.controls.entered if phase=='build' else b.controls.saving).wait(),1)
        disconnect.set()
        await asyncio.wait_for(task,1)
        assert b.app.state.guards=={} and len(b.rows)==1
        assert not gate.is_set()


async def test_transport_send_failure_stops_producer(backend):
    b=backend;b.controls.save_gate=asyncio.Event()
    async def send(frame):
        if frame.get('body'):raise OSError('transport closed')
    async with b.app.router.lifespan_context(b.app):
        try:
            await asgi_call(b.app,{'user_id':7,'args':{'prompt':'x'}},send_hook=send)
        except TimeoutError:
            raise
        except Exception:
            pass
        assert b.app.state.guards=={}
        assert all(row['message_type']=='human' for row in b.rows)


@pytest.mark.parametrize('second_user,second_status',[(7,409),(8,200)])
async def test_user_guard_concurrency(backend,second_user,second_status):
    b=backend;b.controls.build_gate=asyncio.Event()
    async with b.app.router.lifespan_context(b.app):
        first=asyncio.create_task(asgi_call(b.app,{'user_id':7,'args':{'prompt':'first'}}))
        try:
            await asyncio.wait_for(b.controls.entered.wait(),1)
            second=await asgi_call(b.app,{'user_id':second_user,'args':{'prompt':'second'}})
            assert second[0]['status']==second_status and len(b.requests)==2
            assert b.app.state.guards.get(7)==1
        finally:b.controls.build_gate.set()
        await first
        assert b.app.state.guards=={}
        assert len(b.rows)==(2 if second_user==7 else 4)
