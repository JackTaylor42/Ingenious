import asyncio
import json
import secrets
from types import SimpleNamespace
from uuid import UUID
from unittest.mock import AsyncMock

import pytest

from support import Database,asgi_call,bind,built,events_from_wire,native_graph

pytestmark=pytest.mark.integration


async def authenticated_call(*args, **kwargs):
    return await asgi_call(*args, headers={'Authorization':'Bearer '+secrets.token_urlsafe(32)}, **kwargs)



@pytest.fixture
def backend(modules,messages,candidate,monkeypatch):
    main=modules('main');chat=modules('chat')
    trace=[];rows=[];pool=Database()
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
    async def validate(pool,user,ticket,logout=False):
        from fastapi import HTTPException
        if not await exists(pool,user):raise HTTPException(401,detail='Invalid session ticket.')
    bind(monkeypatch,modules('verify'),'validate_session',validate)
    async def save(pool,user,values):
        generated=not values or values[0]['message_type']!='human'
        if generated:
            controls.saving.set()
            if controls.save_gate:await controls.save_gate.wait()
            if controls.save_error:raise controls.save_error
        trace.append('final' if generated else 'human')
        ids=[]
        for value in values:
            row=dict(value,user_id=user,message_id=len(rows)+1)
            rows.append(row);ids.append(row['message_id'])
        return ids
    async def history(connection,user):
        trace.append('history')
        return [r for r in rows if r['user_id']==user]
    for name,value in [('check_user',exists),('save_messages',save),('load_user_messages',history)]:
        module=chat
        bind(monkeypatch,module,name,value)
    async def build(*args):
        trace.append('build');controls.builds+=1;controls.entered.set()
        if controls.build_gate and controls.builds==1:await controls.build_gate.wait()
        if controls.build_error:raise controls.build_error
        graph,model=native_graph([[messages.AIMessageChunk(content='hello\n'),messages.AIMessageChunk(content='世界')]])
        controls.models.append(model)
        client=SimpleNamespace(aclose=AsyncMock(side_effect=lambda:trace.append('close')))
        return built(graph,[client])
    bind(monkeypatch,chat,'build_agent',build)
    monkeypatch.setattr(chat,'load_users',AsyncMock(side_effect=lambda connection,ids:[dict(user_id=ids[0],user_name='example',first_name='Example',last_name='User')]),raising=False)
    return SimpleNamespace(app=main.app,trace=trace,rows=rows,controls=controls,pool=pool)


async def test_whole_lifetime_chat_and_guard_reuse(backend):
    b=backend
    async def send(frame):
        if frame['type']=='http.response.start':b.trace.append('sse')
        if b'event: done' in frame.get('body',b''):b.trace.append('done')
    async with b.app.router.lifespan_context(b.app):
        for _ in range(2):
            frames=await authenticated_call(b.app,{'user_id':7,'args':{'prompt':'prompt','timezone':'UTC'}},send_hook=send)
            assert frames[0]['status']==200
            events=events_from_wire(frames)
            assert ''.join(x for name,x in events if name=='message')=='hello\n世界'
            assert events[-1][0]=='done' and json.loads(events[-1][1])=={'error':False}
            assert b.app.state.chat_guards=={}
        assert [r['message_type'] for r in b.rows]==['human','ai','human','ai']
        assert [m.text for m in b.controls.models[1].inputs[0]]==['prompt','hello\n世界','prompt']
        # Middleware may forward headers after the response-owned producer starts.
        assert [event for event in b.trace if event!='sse'][:8]==[
            'startup','human','history','build','close','final','done','human']
    assert b.trace[-1]=='shutdown'


@pytest.mark.parametrize('body,status',[({},422),({'user_id':True,'args':{'prompt':'x','timezone':'UTC'}},422),
    ({'user_id':99,'args':{'prompt':'x','timezone':'UTC'}},401),
    # The common parser treats non-object JSON as a malformed body.
    (None,400),([],400),(7,400),('prompt',400),
    (b'{',400),(b'',400),(b'{"user_id":',400),(b'\xff',400)])
async def test_preparation_errors_are_http_without_persistence(backend,body,status):
    async with backend.app.router.lifespan_context(backend.app):
        frames=await authenticated_call(backend.app,body)
        assert frames[0]['status']==status and not backend.rows
        reply=json.loads(b''.join(frame.get('body',b'') for frame in frames))
        # Malformed JSON must use a fixed explanation without parser input or detail.
        if status==400:assert reply=={'detail':'Malformed JSON body.'}
        else:assert reply['detail'] in ('Request body must be a JSON object.',
                                       'user_id must be a supported integer.','args must be a JSON object.','Invalid session ticket.')
        assert backend.controls.builds==0 and backend.app.state.chat_guards=={}


@pytest.mark.parametrize('recorded',[False,True])
async def test_unexpected_http_failure_logs_once_without_reraising(backend,modules,monkeypatch,caplog,canary,recorded):
    main=modules('main');chat=modules('chat');verify=modules('verify')
    target,name=(chat,'load_user_messages') if recorded else (verify,'validate_session')
    monkeypatch.setattr(target,name,AsyncMock(side_effect=RuntimeError(canary)))
    async with backend.app.router.lifespan_context(backend.app):
        with caplog.at_level('ERROR'):
            frames=await authenticated_call(backend.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}})
    assert frames[0]['status']==500
    reply=json.loads(b''.join(frame.get('body',b'') for frame in frames))
    assert reply=={'detail':'Internal server error.'} and canary not in str(reply)
    records=[record for record in caplog.records if record.name==main.logger.name]
    assert len(records)==1
    record=records[0]
    assert record.status_code==500 and record.exc_info[0] is RuntimeError
    assert record.exc_info[2] is not None and canary in caplog.text
    UUID(record.request_id)
    assert backend.app.state.chat_guards=={}


# Routing errors must reach the shared formatter before any API/database work.
@pytest.mark.parametrize('path,method,status,detail',[
    ('/unknown-api','POST',404,'Not Found'),('/chat','GET',405,'Method Not Allowed')])
async def test_framework_routing_errors_preserve_details(backend,path,method,status,detail):
    async with backend.app.router.lifespan_context(backend.app):
        frames=await authenticated_call(backend.app,{},path=path,method=method)
        assert frames[0]['status']==status
        reply=json.loads(b''.join(frame.get('body',b'') for frame in frames))
        assert reply=={'detail':detail}
        # Framework headers survive JSON response formatting too.
        if status==405:assert dict(frames[0]['headers'])[b'allow']==b'POST'
        assert not backend.rows and backend.controls.builds==0


# A valid envelope is recorded before chat rejects API-specific arguments.
@pytest.mark.parametrize('args',[{}, *[{'prompt':value} for value in [None,1,False,[],{},'', ' \n\t']]])
async def test_invalid_prompt_keeps_request_without_messages(backend,args,caplog):
    async with backend.app.router.lifespan_context(backend.app):
        frames=await authenticated_call(backend.app,{'user_id':7,'args':args})
        assert frames[0]['status']==422
        reply=json.loads(b''.join(frame.get('body',b'') for frame in frames))
        # The shared request ID is available to logging even when chat parsing fails.
        assert reply=={'detail':'args.prompt must be a nonblank string.'}
        assert any(getattr(record,'request_id',None) for record in caplog.records)
        assert not backend.rows
        assert not backend.app.state.chat_guards and backend.controls.builds==0


@pytest.mark.parametrize('phase',['build','save'])
async def test_failure_after_sse_is_error_done_and_keeps_input(backend,phase,canary):
    setattr(backend.controls,phase+'_error',RuntimeError(canary))
    async with backend.app.router.lifespan_context(backend.app):
        frames=await authenticated_call(backend.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}})
        assert frames[0]['status']==200
        events=events_from_wire(frames)
        assert [name for name,_ in events][-2:]==['error','done']
        assert json.loads(events[-1][1])=={'error':True} and canary not in str(events)
        assert [r['message_type'] for r in backend.rows]==['human']
        assert backend.app.state.chat_guards=={}


async def test_done_waits_for_database_completion(backend):
    b=backend;b.controls.save_gate=asyncio.Event();seen=[]
    async def send(frame):seen.append(frame)
    async with b.app.router.lifespan_context(b.app):
        task=asyncio.create_task(authenticated_call(b.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}},send_hook=send))
        try:
            await asyncio.wait_for(b.controls.saving.wait(),1)
            assert all(name!='done' for name,_ in events_from_wire(seen))
            assert b.app.state.chat_guards
        finally:b.controls.save_gate.set()
        await task
        assert events_from_wire(seen)[-1][0]=='done'


@pytest.mark.parametrize('phase',['build','save'])
async def test_disconnect_cancels_work_and_releases_guard(backend,phase):
    b=backend;gate=asyncio.Event();setattr(b.controls,phase+'_gate',gate)
    disconnect=asyncio.Event()
    async with b.app.router.lifespan_context(b.app):
        task=asyncio.create_task(authenticated_call(b.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}},disconnect=disconnect))
        await asyncio.wait_for((b.controls.entered if phase=='build' else b.controls.saving).wait(),1)
        disconnect.set()
        await asyncio.wait_for(task,1)
        assert b.app.state.chat_guards=={} and len(b.rows)==1
        assert not gate.is_set()


async def test_transport_send_failure_stops_producer(backend):
    b=backend;b.controls.save_gate=asyncio.Event()
    async def send(frame):
        if frame.get('body'):raise OSError('transport closed')
    async with b.app.router.lifespan_context(b.app):
        try:
            await authenticated_call(b.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}},send_hook=send)
        except TimeoutError:
            raise
        except Exception:
            pass
        assert b.app.state.chat_guards=={}
        assert all(row['message_type']=='human' for row in b.rows)


@pytest.mark.parametrize('second_user,second_status',[(7,409),(8,200)])
async def test_user_guard_concurrency(backend,second_user,second_status):
    b=backend;b.controls.build_gate=asyncio.Event()
    async with b.app.router.lifespan_context(b.app):
        first=asyncio.create_task(authenticated_call(b.app,{'user_id':7,'args':{'prompt':'first','timezone':'UTC'}}))
        try:
            await asyncio.wait_for(b.controls.entered.wait(),1)
            second=await authenticated_call(b.app,{'user_id':second_user,'args':{'prompt':'second','timezone':'UTC'}})
            assert second[0]['status']==second_status
            UUID(b.app.state.chat_guards[7])
        finally:b.controls.build_gate.set()
        await first
        assert b.app.state.chat_guards=={}
        assert len(b.rows)==(2 if second_user==7 else 4)
