"""Server and Chat branch cases added while reviewing the Information test dependency surface."""
import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from support import bind, built, native_graph


@pytest.mark.parametrize('notice',[{}, {'status_code':True,'error_type':''}])
async def test_sse_notice_without_numeric_status_or_error_class(chat,request_state,notice):
    queue=asyncio.Queue();queue.put_nowait(('error',{'message':'Controlled failure'}|notice))
    result=[entry async for entry in chat.sse_frontend(queue,request_state,{7:41})]
    assert result[0]=={'event':'error','data':'Controlled failure'}
    assert result[-1]['event']=='done'


async def test_sse_rejects_unknown_internal_item(chat,request_state):
    queue=asyncio.Queue();queue.put_nowait(('unknown',None));guards={7:41}
    events=[entry async for entry in chat.sse_frontend(queue,request_state,guards)]
    assert events[0]=={'event':'error','data':'Stream delivery failed.'} and events[-1]['event']=='done'
    assert guards=={}


async def test_preparation_cleanup_failure_preserves_original_http_error(chat,monkeypatch):
    original=HTTPException(422,'Invalid input.')
    bind(monkeypatch,chat,'parse_chat_input',AsyncMock(side_effect=original))
    bind(monkeypatch,chat,'cleanup_request',AsyncMock(side_effect=RuntimeError('cleanup failed')))
    request=SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(pool=object(),chat_guards={})))
    with pytest.raises(HTTPException) as caught:await chat.handle_chat(request)
    assert caught.value is original


@pytest.mark.parametrize('message_kind',['system','chunk'])
def test_db_message_rejects_nonfinal_conversation_types(modules,messages,message_kind):
    message=messages.SystemMessage(content='system') if message_kind=='system' else messages.AIMessageChunk(content='partial')
    with pytest.raises(ValueError):modules('agent').db_message(message,datetime.now(UTC))


@pytest.mark.parametrize('status,response_status,expected',[(429,None,429),(None,503,503),(True,'503',None)])
async def test_producer_numeric_error_status_and_sync_transport_cleanup(chat,messages,candidate,request_state,monkeypatch,status,response_status,expected):
    error=RuntimeError('synthetic provider failure');error.status_code=status;error.response=SimpleNamespace(status_code=response_status)
    graph,_=native_graph([[messages.AIMessageChunk(content='started'),error]])
    client=SimpleNamespace(close=Mock());build=AsyncMock(return_value=built(graph,[client]))
    save=AsyncMock();bind(monkeypatch,chat,'build_agent',build);bind(monkeypatch,chat,'save_model_response',save)
    queue=asyncio.Queue()
    await chat.run_agent([candidate,candidate],[messages.HumanMessage(content='input',id='41')],queue,request_state,object())
    assert list(queue._queue)[-1][1]['status_code']==expected
    assert build.await_count==1;client.close.assert_called_once();save.assert_not_called()


@pytest.mark.parametrize('replay',['empty','local-start','content','failure','cancel'])
async def test_text_projection_failure_replays_progress_before_fallback(chat,candidate,request_state,monkeypatch,replay):
    ready=asyncio.Event()
    class Message:
        @property
        def text(self):
            async def failed():
                raise RuntimeError('projection failed')
                yield
            return failed()
        def __aiter__(self):
            async def events():
                if replay=='failure':raise RuntimeError('replay failed')
                if replay=='cancel':ready.set();await asyncio.Event().wait()
                if replay=='local-start':yield {'event':'message-start'}
                if replay=='content':yield {'event':'content-block-delta'}
            return events()
    @asynccontextmanager
    async def stream():
        async def messages():yield Message()
        yield SimpleNamespace(messages=messages())
    build=AsyncMock(return_value=built(SimpleNamespace(astream_events=AsyncMock(side_effect=lambda *a,**kw:stream()))))
    bind(monkeypatch,chat,'build_agent',build);save=AsyncMock();bind(monkeypatch,chat,'save_model_response',save)
    queue=asyncio.Queue()
    if replay=='cancel':
        async with asyncio.TaskGroup() as group:
            task=group.create_task(chat.run_agent([candidate,candidate],[],queue,request_state,object()))
            try:
                async with asyncio.timeout(2):await ready.wait()
                task.cancel()
                with pytest.raises(asyncio.CancelledError):await task
            finally:task.cancel()
        assert queue.empty() and build.await_count==1
    else:
        await chat.run_agent([candidate,candidate],[],queue,request_state,object())
        assert build.await_count==(1 if replay=='content' else 2)
        assert len(list(queue._queue))==1 and list(queue._queue)[0][0]=='error'
    save.assert_not_called()
