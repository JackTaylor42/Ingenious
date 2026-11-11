import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock,Mock

import pytest

from support import Database,bind,built,error_notice,native_graph,assert_controlled


@pytest.mark.parametrize('ending',['completed','error'])
async def test_sender_fifo_and_terminal_events(chat,request_state,monkeypatch,ending):
    queue=asyncio.Queue();queue.put_nowait(('text','hello\n世界'))
    queue.put_nowait((ending,None if ending=='completed' else error_notice(429)))
    cleanup=AsyncMock();bind(monkeypatch,chat,'cleanup_request',cleanup)
    save=AsyncMock(side_effect=AssertionError('Sender must not save'))
    bind(monkeypatch,chat,'save_model_response',save)
    result=[x async for x in chat.sse_frontend(queue,request_state,{7:41})]
    assert result[0]=={'data':'hello\n世界'}
    assert result[-1]['event']=='done' and json.loads(result[-1]['data'])=={'error':ending=='error'}
    if ending=='error':assert result[1]['event']=='error' and '429' in result[1]['data']
    else:assert len(result)==2
    cleanup.assert_awaited_once();save.assert_not_called()


async def test_sender_own_queue_error_is_controlled(chat,request_state,monkeypatch,canary,caplog):
    queue=SimpleNamespace(get=AsyncMock(side_effect=RuntimeError(canary)))
    cleanup=AsyncMock();bind(monkeypatch,chat,'cleanup_request',cleanup)
    result=[x async for x in chat.sse_frontend(queue,request_state,{7:41})]
    assert [x['event'] for x in result]==['error','done']
    assert json.loads(result[-1]['data'])=={'error':True}
    assert_controlled(result,canary);assert_controlled(caplog.text,canary)
    assert len([record for record in caplog.records if getattr(record,'operation',None)=='sse_delivery'])==1
    cleanup.assert_awaited_once()


async def test_sender_cancellation_has_no_terminal_events(chat,request_state,monkeypatch):
    queue=asyncio.Queue();events=[];started=asyncio.Event()
    cleanup=AsyncMock();bind(monkeypatch,chat,'cleanup_request',cleanup)
    async def consume():
        started.set()
        async for event in chat.sse_frontend(queue,request_state,{7:41}):events.append(event)
    task=asyncio.create_task(consume())
    await started.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert events==[];cleanup.assert_awaited_once()


@pytest.mark.parametrize('mode',['absent','finished','running','close_error','other_owner'])
async def test_cleanup_stops_producer_before_release(chat,request_state,mode):
    guards={7:42 if mode=='other_owner' else 41}
    exited=asyncio.Event();started=asyncio.Event()
    async def producer():
        started.set()
        try:await asyncio.Event().wait()
        finally:
            assert 7 in guards
            exited.set()
            if mode=='close_error':raise RuntimeError('producer cleanup failed')
    task=None
    if mode!='absent':
        task=asyncio.create_task(asyncio.sleep(0) if mode=='finished' else producer())
        if mode=='finished':await task
        else:await started.wait()
    request_state['producer_task']=task
    if mode=='close_error':
        with pytest.raises(RuntimeError):await chat.cleanup_request(request_state,guards)
    else:await chat.cleanup_request(request_state,guards)
    assert guards==({7:42} if mode=='other_owner' else {})
    if mode not in {'absent','finished'}:assert task.done() and exited.is_set()


@pytest.fixture
def run_setup(chat,monkeypatch,request_state):
    queue=asyncio.Queue();saved=[];order=[]
    async def save(final,state,pool):
        order.append('save');saved.append(final)
    bind(monkeypatch,chat,'save_model_response',save)
    return SimpleNamespace(queue=queue,state=request_state,saved=saved,order=order,pool=object())


@pytest.mark.integration
async def test_producer_uses_native_v3_final_state_and_saves_once(chat,messages,candidate,run_setup,monkeypatch):
    r=run_setup
    graph,model=native_graph([[messages.AIMessageChunk(content='a'),messages.AIMessageChunk(content='b')]])
    stream_calls=Mock(wraps=graph.astream_events)
    # The runnable proxy preserves the SDK's real v3 context and output object.
    agent=SimpleNamespace(astream_events=stream_calls)
    client=SimpleNamespace(aclose=AsyncMock(side_effect=lambda:r.order.append('close')))
    async def build(*args):
        assert r.state['producer_task'] is asyncio.current_task()
        return built(agent,[client])
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([candidate],[messages.HumanMessage(content='prompt',id='41')],r.queue,r.state,r.pool)
    items=[]
    while not r.queue.empty():items.append(r.queue.get_nowait())
    assert ''.join(v for k,v in items if k=='text')=='ab'
    assert items[-1]==('completed',None) and len(r.saved)==1
    assert r.saved[0][-1].text=='ab' and r.order==['close','save']
    assert stream_calls.call_count==1 and stream_calls.call_args.kwargs['version']=='v3'
    assert model.calls==1


@pytest.mark.parametrize('phase',['build','invocation'])
async def test_startup_fallback_uses_each_candidate_once(chat,messages,candidate,run_setup,monkeypatch,phase):
    r=run_setup;attempts=[]
    graph,_=native_graph([[messages.AIMessageChunk(content='ok')]])
    failure=SimpleNamespace(astream_events=AsyncMock(side_effect=RuntimeError('startup')))
    async def build(value,*args):
        attempts.append(value['model'])
        if value['model']=='bad' and phase=='build':raise RuntimeError('build')
        return built(failure if value['model']=='bad' else graph)
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([dict(candidate,model='bad'),dict(candidate,model='good')],
                         [messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    assert attempts==['bad','good'] and len(r.saved)==1
    assert list(r.queue._queue)[-1]==('completed',None)


async def test_producer_failure_is_logged_once_when_delivered(chat,messages,candidate,run_setup,monkeypatch,caplog):
    r=run_setup
    graph,_=native_graph([[messages.AIMessageChunk(content='visible'),RuntimeError('synthetic failure')]])
    bind(monkeypatch,chat,'build_agent',AsyncMock(return_value=built(graph)))
    await chat.run_agent([candidate],[messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    bind(monkeypatch,chat,'cleanup_request',AsyncMock())
    events=[event async for event in chat.sse_frontend(r.queue,r.state,{7:41})]
    assert events[-2]['event']=='error'
    assert json.loads(events[-1]['data'])=={'error':True}
    errors=[record for record in caplog.records if record.levelname=='ERROR']
    assert len(errors)==1 and errors[0].getMessage()=='Provider request failed'
    assert getattr(errors[0],'operation',None)!='sse_delivery'


@pytest.mark.parametrize('progress',['none','text','reasoning','tool','empty'])
async def test_output_boundary_controls_fallback(chat,messages,candidate,run_setup,monkeypatch,progress,canary,caplog):
    r=run_setup;attempts=[]
    chunk={'none':[], 'text':[messages.AIMessageChunk(content='visible')],
           'reasoning':[messages.AIMessageChunk(content=[{'type':'reasoning','reasoning':'internal'}])],
           'tool':[messages.AIMessageChunk(content='',tool_call_chunks=[{'name':'getWeather','args':'{','id':'c','index':0,'type':'tool_call_chunk'}])],
           'empty':[messages.AIMessageChunk(content='')] }[progress]
    if progress=='empty':
        graph,_=native_graph([chunk])
        async def failed_save(*args):raise RuntimeError(canary)
        bind(monkeypatch,chat,'save_model_response',failed_save)
    else:graph,_=native_graph([[*chunk,RuntimeError(canary)]])
    good,_=native_graph([[messages.AIMessageChunk(content='fallback')]])
    async def build(value,*args):
        attempts.append(value['model']);return built(graph if len(attempts)==1 else good)
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([dict(candidate,model='first'),dict(candidate,model='second')],
                        [messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    items=list(r.queue._queue)
    assert len(attempts)==(2 if progress=='none' else 1)
    assert items[-1][0]==('completed' if progress=='none' else 'error')
    if progress!='none':assert not r.saved
    assert_controlled(items,canary);assert_controlled(caplog.text,canary)
    assert 'internal' not in str(items)


async def test_all_candidates_fail_one_error(chat,candidate,run_setup,monkeypatch):
    r=run_setup;build=AsyncMock(side_effect=RuntimeError('startup'))
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([candidate,dict(candidate,model='other')],[],r.queue,r.state,r.pool)
    assert build.await_count==2 and not r.saved
    assert [k for k,v in list(r.queue._queue)]==['error']


@pytest.mark.parametrize('failure',['output','close','save'])
async def test_post_generation_failure_never_falls_back(chat,messages,candidate,run_setup,monkeypatch,failure):
    r=run_setup
    graph,_=native_graph([[messages.AIMessageChunk(content='' if failure=='output' else 'answer')]])
    original=graph.astream_events
    async def events(*args,**kwargs):
        stream=await original(*args,**kwargs)
        if failure!='output':return stream
        class OutputFailure:
            async def __aenter__(self):
                self.value=await stream.__aenter__();self.messages=self.value.messages;return self
            async def __aexit__(self,*exc):return await stream.__aexit__(*exc)
            async def output(self):raise RuntimeError('output failed')
        return OutputFailure()
    client=SimpleNamespace(aclose=AsyncMock(side_effect=RuntimeError('close failed') if failure=='close' else None))
    build=AsyncMock(return_value=built(SimpleNamespace(astream_events=events),[client]))
    bind(monkeypatch,chat,'build_agent',build)
    if failure=='save':bind(monkeypatch,chat,'save_model_response',AsyncMock(side_effect=RuntimeError('save failed')))
    await chat.run_agent([candidate,candidate],[messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    assert build.await_count==1 and list(r.queue._queue)[-1][0]=='error'
    client.aclose.assert_awaited_once()


@pytest.mark.parametrize('started',[False,True])
async def test_timeout_scopes_are_per_invocation_not_build_or_save(chat,messages,candidate,run_setup,monkeypatch,started):
    r=run_setup;scopes=[];inside=False;active=None
    real=asyncio.timeout
    @asynccontextmanager
    async def deadline(seconds):
        nonlocal inside,active
        if seconds!=120:
            async with real(seconds):yield
            return
        scopes.append(seconds);inside=True
        try:
            async with real(0 if not started and len(scopes)==1 else None) as active:yield
        finally:inside=False
    monkeypatch.setattr(chat.asyncio,'timeout',deadline)
    enqueue=r.queue.put_nowait
    def observed(item):
        enqueue(item)
        if started and item[0]=='text' and len(scopes)==1:
            active.reschedule(asyncio.get_running_loop().time())
    monkeypatch.setattr(r.queue,'put_nowait',observed)
    stuck,_=native_graph([([messages.AIMessageChunk(content='started')] if started else [])+[asyncio.Event()]])
    good,_=native_graph([[messages.AIMessageChunk(content='ok')]])
    calls=[]
    async def build(*args):
        assert not inside;calls.append(1);return built(stuck if len(calls)==1 else good)
    async def save(*args):assert not inside;r.saved.append(args[0])
    bind(monkeypatch,chat,'build_agent',build);bind(monkeypatch,chat,'save_model_response',save)
    async with real(2):
        await chat.run_agent([candidate,candidate],[messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    assert scopes==([120] if started else [120,120])
    assert len(r.saved)==(0 if started else 1)


async def test_cancellation_propagates_and_closes_without_save(chat,messages,candidate,run_setup,monkeypatch):
    r=run_setup;started=asyncio.Event();client=SimpleNamespace(aclose=AsyncMock())
    async def invocation(*args,**kwargs):started.set();await asyncio.Event().wait()
    bind(monkeypatch,chat,'build_agent',AsyncMock(return_value=built(SimpleNamespace(astream_events=invocation),[client])))
    task=asyncio.create_task(chat.run_agent([candidate],[],r.queue,r.state,r.pool))
    await started.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    client.aclose.assert_awaited_once()
    assert r.queue.empty() and not r.saved


@pytest.mark.parametrize('failure',[None,'repair','select','convert','save','cancel'])
async def test_save_model_response_owns_one_generated_batch(chat,modules,messages,request_state,monkeypatch,failure):
    agent=modules('agent');save=AsyncMock(return_value=[1])
    bind(monkeypatch,chat,'save_messages',save)
    if failure in {'repair','select'}:
        name='repair_terminal_invalid_calls' if failure=='repair' else 'select_current_messages'
        bind(monkeypatch,chat,name,Mock(side_effect=ValueError('preparation')))
    pool=Database()
    if failure=='convert':bind(monkeypatch,chat,'db_message',Mock(side_effect=TypeError('conversion')))
    if failure in {'save','cancel'}:save.side_effect=asyncio.CancelledError() if failure=='cancel' else RuntimeError('save')
    final=[messages.HumanMessage(content='old',id='1'),messages.AIMessage(content='old'),
           messages.HumanMessage(content='new',id='41'),messages.AIMessage(content='new')]
    if failure:
        with pytest.raises(asyncio.CancelledError if failure=='cancel' else Exception):
            await chat.save_model_response(final,request_state,pool)
    else:
        await chat.save_model_response(final,request_state,pool)
        save.assert_awaited_once()
        connection,rid,rows=save.await_args.args
        assert connection is pool and rid==request_state['user_id'] and pool.committed and pool.released
        assert rows[0]['message_data']==messages.message_to_dict(final[-1])
    if failure in {'repair','select','convert'}:
        save.assert_not_called()
        assert not pool.events
    else:assert save.await_count==1


async def test_producer_attempts_remaining_cleanup_after_close_failure(chat,messages,candidate,run_setup,monkeypatch):
    r=run_setup;graph,_=native_graph([[messages.AIMessageChunk(content='answer')]])
    first=SimpleNamespace(aclose=AsyncMock(side_effect=RuntimeError('close failed')))
    second=SimpleNamespace(aclose=AsyncMock())
    build=AsyncMock(return_value=built(graph,[first,second]))
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([candidate,candidate],[messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    first.aclose.assert_awaited_once();second.aclose.assert_awaited_once()
    assert not r.saved and build.await_count==1 and list(r.queue._queue)[-1][0]=='error'


async def test_successful_empty_response_is_saved_without_fallback(chat,messages,candidate,run_setup,monkeypatch):
    r=run_setup;graph,_=native_graph([[messages.AIMessageChunk(content='')]])
    build=AsyncMock(return_value=built(graph))
    bind(monkeypatch,chat,'build_agent',build)
    await chat.run_agent([candidate,candidate],[messages.HumanMessage(content='x',id='41')],r.queue,r.state,r.pool)
    assert build.await_count==1 and len(r.saved)==1
    items=list(r.queue._queue)
    assert items[-1]==('completed',None) and all(k!='error' for k,v in items)
