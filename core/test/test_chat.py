import asyncio
import json
import secrets
from types import SimpleNamespace
from uuid import UUID
from unittest.mock import AsyncMock,Mock

import pytest

from support import Database,bind


def request_for(app,body):
    from starlette.requests import Request
    raw=body if isinstance(body,bytes) else json.dumps(body).encode()
    async def receive():return {'type':'http.request','body':raw,'more_body':False}
    return Request({'type':'http','method':'POST','path':'/chat','headers':[(b'authorization',('Bearer '+secrets.token_urlsafe(32)).encode())],
                    'app':app,'state':{},'route':SimpleNamespace(path='/chat')},receive)


@pytest.fixture
def preparation(chat,modules,messages,candidate,monkeypatch):
    db=Database();guards={};order=[];saved=[]
    app=SimpleNamespace(state=SimpleNamespace(pool=db,runners=(candidate,),chat_guards=guards,search={}))
    controls=SimpleNamespace(fail=None,cancel=False,exists=True)
    def step(name):
        order.append(name)
        if controls.fail==name:raise asyncio.CancelledError() if controls.cancel else RuntimeError(name)
    parse=chat.parse_chat_input;lock=chat.lock_user
    async def parsing(request):step('parse');return await parse(request)
    async def exists(pool,user):
        assert pool is db  # The verifier supplies its caller-owned connection.
        step('user');return controls.exists
    async def profile(connection,ids):
        step('profile');return [dict(user_id=ids[0],user_name='example',first_name='Example',last_name='User')]
    monkeypatch.setattr(chat,'load_users',profile,raising=False)
    def locking(*args):step('lock');return lock(*args)
    async def save(connection,rid,rows):step('human');saved.extend(rows);return [101]
    async def load(pool,user):
        assert pool is db  # History uses a caller-owned connection too.
        step('load');return [saved[-1]]
    restore=modules('agent').restore_history
    def restoring(rows):step('restore');return restore(rows)
    def ordering(values):step('order');return list(values)
    async def validate(pool,user,ticket,logout=False):
        from fastapi import HTTPException
        async with pool.connection() as connection:
            if not await exists(connection,user):raise HTTPException(401,detail='Invalid session ticket.')
    bind(monkeypatch,modules('verify'),'validate_session',validate)
    for name,value in [('parse_chat_input',parsing),
        ('lock_user',locking),('save_messages',save),('load_user_messages',load),
        ('restore_history',restoring),('order_runners',ordering)]:bind(monkeypatch,chat,name,value)
    producer=AsyncMock();bind(monkeypatch,chat,'run_agent',producer)
    return SimpleNamespace(app=app,guards=guards,order=order,saved=saved,
                           controls=controls,producer=producer,db=db)


async def test_handler_prepares_before_configuring_siblings(chat,preparation):
    from sse_starlette.sse import EventSourceResponse
    p=preparation
    response=await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'  exact\n','timezone':'UTC'}}))
    assert isinstance(response,EventSourceResponse)
    assert p.order==['parse','user','lock','profile','human','load','restore','order']
    assert p.saved[0]['message_data']['data']['content']=='  exact\n'
    UUID(p.saved[0]['message_data']['data']['id'])
    assert p.db.released
    assert p.guards=={7:p.saved[0]['message_data']['data']['id']}
    p.producer.assert_not_awaited()
    assert callable(response.data_sender_callable)
    hook=response.data_sender_callable
    assert hook.func is p.producer
    queues=[v for v in (*hook.args,*hook.keywords.values()) if isinstance(v,asyncio.Queue)]
    assert len(queues)==1 and queues[0].maxsize==0
    await response.body_iterator.aclose()


@pytest.mark.parametrize('phase',['parse','user','lock','profile','human','load','restore','order'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_every_preparation_failure_stops_later_work(chat,preparation,phase,cancel):
    p=preparation;p.controls.fail=phase;p.controls.cancel=cancel
    with pytest.raises(asyncio.CancelledError if cancel else Exception):
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}}))
    sequence=['parse','user','lock','profile','human','load','restore','order']
    assert p.order==sequence[:sequence.index(phase)+1]
    assert not p.guards and p.producer.await_count==0
    assert not any('insert' in query.lower() for query, _ in p.db.calls)
    assert len(p.saved)==(sequence.index(phase)>sequence.index('human'))


async def test_busy_chat_records_request_without_message(chat,preparation):
    p=preparation;p.guards[7]=99
    with pytest.raises(Exception) as raised:
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}}))
    assert raised.value.status_code==409
    assert not any('insert' in query.lower() for query, _ in p.db.calls) and p.saved==[] and p.guards=={7:99}


async def test_unknown_user_has_no_record(chat,preparation):
    p=preparation;p.controls.exists=False
    with pytest.raises(Exception) as raised:
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x','timezone':'UTC'}}))
    assert raised.value.status_code==401 and not any('insert' in query.lower() for query, _ in p.db.calls) and not p.guards


async def test_arrival_timestamp_precedes_body_loading(chat,preparation,caplog):
    from datetime import UTC,datetime
    from starlette.requests import Request
    p=preparation;reading=asyncio.Event();resume=asyncio.Event()
    async def receive():
        reading.set();await resume.wait()
        return {'type':'http.request','body':b'{"user_id":7,"args":{"prompt":"x","timezone":"UTC"}}','more_body':False}
    request=Request({'type':'http','method':'POST','path':'/chat','headers':[(b'authorization',('Bearer '+secrets.token_urlsafe(32)).encode())],
                     'app':p.app,'state':{},'route':SimpleNamespace(path='/chat')},receive)
    task=asyncio.create_task(chat.handle_chat(request))
    try:
        await asyncio.wait_for(reading.wait(),1)
        released=datetime.now(UTC)
        resume.set()
        response=await asyncio.wait_for(task,1)
        record=next(record for record in caplog.records if 'operation=chat' in record.getMessage())
        assert datetime.fromisoformat(record.getMessage().split('request_ts=')[1])<=released
        await response.body_iterator.aclose()
    finally:
        if not task.done():task.cancel()
        await asyncio.gather(task,return_exceptions=True)


# Shared parsing rejects invalid envelopes before user checks or request recording.
@pytest.mark.parametrize('body,status',[(None,400),([],400),(7,400),({},422),
    ({'user_id':True,'args':{}},422),({'user_id':'7','args':{}},422),
    ({'user_id':7.0,'args':{}},422),({'user_id':None,'args':{}},422),
    ({'user_id':-(2**31)-1,'args':{}},422),({'user_id':2**31,'args':{}},422),
    ({'user_id':7},422),({'user_id':7,'args':[]},422),({'user_id':7,'args':None},422),
    (b'{',400),(b'',400),(b'\xff',400)])
async def test_api_parser_rejects_before_database_work(modules,preparation,body,status):
    from starlette.exceptions import HTTPException
    p=preparation;request=request_for(p.app,body)
    with pytest.raises(HTTPException) as raised:
        await modules('verify').validate_api_request(request)
    # An invalid envelope cannot acquire an API identity or guard.
    assert raised.value.status_code==status and not p.order and not any('insert' in query.lower() for query, _ in p.db.calls)
    assert UUID(request.state.request_id) and not p.guards


@pytest.mark.parametrize('args',[{}, {'limit':3,'nested':{'ids':[1,2]}},
    {'prompt':'  hello 世界\n','model':'ignored','systemPrompt':'ignored'}])
async def test_api_parser_preserves_arguments_and_records_identity(modules,preparation,args,caplog):
    p=preparation
    body={'user_id':7,'args':args,'request_id':999,'request_api_name':'frontend'}
    request=request_for(p.app,body)
    parsed=await modules('verify').validate_api_request(request)
    # The caller owns API naming, while the helper returns only the common envelope.
    assert parsed=={'user_id':7,'args':args} and UUID(request.state.request_id)
    record=next(record for record in caplog.records if 'operation=chat' in record.getMessage())
    assert 'user_id=7' in record.getMessage() and request.state.request_id in record.getMessage()
    assert 'request_ts=' in record.getMessage() and not any('insert' in query.lower() for query, _ in p.db.calls)
    assert p.order==['user'] and not p.saved and not p.guards
    assert p.db.committed and p.db.released


@pytest.mark.parametrize('user_id',[-(2**31),2**31-1])
async def test_api_parser_accepts_integer_boundaries(modules,preparation,user_id):
    p=preparation;request=request_for(p.app,{'user_id':user_id,'args':{}})
    parsed=await modules('verify').validate_api_request(request)
    assert parsed['user_id']==user_id and not any('insert' in query.lower() for query, _ in p.db.calls)


# An API identity becomes visible only after the recording connection exits cleanly.
@pytest.mark.parametrize('phase',['lease_enter','commit','lease_exit'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_api_parser_waits_for_connection_exit(modules,preparation,phase,cancel):
    p=preparation;p.db.fail=phase
    error=asyncio.CancelledError() if cancel else RuntimeError('connection boundary')
    p.db.error=error
    request=request_for(p.app,{'user_id':7,'args':{}})
    with pytest.raises(type(error)) as raised:
        await modules('verify').validate_api_request(request)
    # Failed or cancelled context exit must not save_zoom_transcript an unconfirmed request ID.
    assert raised.value is error and UUID(request.state.request_id)
    assert not p.saved and not p.guards
    if phase!='lease_enter':assert p.db.released
