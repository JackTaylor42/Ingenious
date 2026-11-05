import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock,Mock

import pytest

from support import Database,bind


def request_for(app,body):
    from starlette.requests import Request
    raw=body if isinstance(body,bytes) else json.dumps(body).encode()
    async def receive():return {'type':'http.request','body':raw,'more_body':False}
    return Request({'type':'http','method':'POST','path':'/chat','headers':[],
                    'app':app,'state':{}},receive)


@pytest.fixture
def preparation(chat,modules,messages,candidate,monkeypatch):
    db=Database();guards={};order=[];records=[];saved=[]
    app=SimpleNamespace(state=SimpleNamespace(pool=db,runners=(candidate,),guards=guards))
    controls=SimpleNamespace(fail=None,cancel=False,exists=True)
    def step(name):
        order.append(name)
        if controls.fail==name:raise asyncio.CancelledError() if controls.cancel else RuntimeError(name)
    parse=chat.parse_chat_input;lock=chat.lock_user
    async def parsing(request):step('parse');return await parse(request)
    async def exists(pool,user):
        assert pool is db  # The verifier supplies its caller-owned connection.
        step('user');return controls.exists
    async def record(pool,user,api,args,ts):
        step('request');records.append((user,api,args,ts));return 41
    def locking(*args):step('lock');return lock(*args)
    async def save(connection,rid,rows):step('human');saved.extend(rows);return [101]
    async def load(pool,user):
        assert pool is db  # History uses a caller-owned connection too.
        step('load');return [saved[-1]]
    restore=modules('agent').restore_history
    def restoring(rows):step('restore');return restore(rows)
    def ordering(values):step('order');return list(values)
    bind(monkeypatch,modules('verify'),'check_user',exists)
    bind(monkeypatch,modules('verify'),'save_request',record)
    for name,value in [('parse_chat_input',parsing),
        ('lock_user',locking),('save_messages',save),('load_user_messages',load),
        ('restore_history',restoring),('order_runners',ordering)]:bind(monkeypatch,chat,name,value)
    producer=AsyncMock();bind(monkeypatch,chat,'run_agent',producer)
    return SimpleNamespace(app=app,guards=guards,order=order,records=records,saved=saved,
                           controls=controls,producer=producer,db=db)


async def test_handler_prepares_before_configuring_siblings(chat,preparation):
    from sse_starlette.sse import EventSourceResponse
    p=preparation
    response=await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'  exact\n'}}))
    assert isinstance(response,EventSourceResponse)
    assert p.order==['parse','user','request','lock','human','load','restore','order']
    assert p.records[0][:3]==(7,'chat',{'prompt':'  exact\n'})
    assert p.records[0][3].tzinfo is not None
    assert p.saved[0]['message_data']['data']['content']=='  exact\n'
    assert p.saved[0]['message_data']['data']['id']=='41' and p.db.released
    assert p.guards=={7:41}
    p.producer.assert_not_awaited()
    assert callable(response.data_sender_callable)
    hook=response.data_sender_callable
    assert hook.func is p.producer
    queues=[v for v in (*hook.args,*hook.keywords.values()) if isinstance(v,asyncio.Queue)]
    assert len(queues)==1 and queues[0].maxsize==0
    await response.body_iterator.aclose()


@pytest.mark.parametrize('phase',['parse','user','request','lock','human','load','restore','order'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_every_preparation_failure_stops_later_work(chat,preparation,phase,cancel):
    p=preparation;p.controls.fail=phase;p.controls.cancel=cancel
    with pytest.raises(asyncio.CancelledError if cancel else Exception):
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x'}}))
    sequence=['parse','user','request','lock','human','load','restore','order']
    assert p.order==sequence[:sequence.index(phase)+1]
    assert not p.guards and p.producer.await_count==0
    assert len(p.records)==(sequence.index(phase)>sequence.index('request'))
    assert len(p.saved)==(sequence.index(phase)>sequence.index('human'))


async def test_busy_chat_records_request_without_message(chat,preparation):
    p=preparation;p.guards[7]=99
    with pytest.raises(Exception) as raised:
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x'}}))
    assert raised.value.status_code==409
    assert len(p.records)==1 and p.saved==[] and p.guards=={7:99}


async def test_unknown_user_has_no_record(chat,preparation):
    p=preparation;p.controls.exists=False
    with pytest.raises(Exception) as raised:
        await chat.handle_chat(request_for(p.app,{'user_id':7,'args':{'prompt':'x'}}))
    assert raised.value.status_code==422 and not p.records and not p.guards


async def test_arrival_timestamp_precedes_body_loading(chat,preparation):
    from datetime import UTC,datetime
    from starlette.requests import Request
    p=preparation;reading=asyncio.Event();resume=asyncio.Event()
    async def receive():
        reading.set();await resume.wait()
        return {'type':'http.request','body':b'{"user_id":7,"args":{"prompt":"x"}}','more_body':False}
    request=Request({'type':'http','method':'POST','path':'/chat','headers':[],
                     'app':p.app,'state':{}},receive)
    task=asyncio.create_task(chat.handle_chat(request))
    try:
        await asyncio.wait_for(reading.wait(),1)
        released=datetime.now(UTC)
        resume.set()
        response=await asyncio.wait_for(task,1)
        assert p.records[0][3]<=released
        await response.body_iterator.aclose()
    finally:
        if not task.done():task.cancel()
        await asyncio.gather(task,return_exceptions=True)


# Shared parsing rejects invalid envelopes before user checks or request recording.
@pytest.mark.parametrize('body,status',[(None,422),([],422),(7,422),({},422),
    ({'user_id':True,'args':{}},422),({'user_id':'7','args':{}},422),
    ({'user_id':7.0,'args':{}},422),({'user_id':None,'args':{}},422),
    ({'user_id':-(2**31)-1,'args':{}},422),({'user_id':2**31,'args':{}},422),
    ({'user_id':7},422),({'user_id':7,'args':[]},422),({'user_id':7,'args':None},422),
    (b'{',400),(b'',400),(b'\xff',400)])
async def test_api_parser_rejects_before_database_work(modules,preparation,body,status):
    from starlette.exceptions import HTTPException
    p=preparation;request=request_for(p.app,body)
    with pytest.raises(HTTPException) as raised:
        await modules('verify').parse_api_input(request,'example')
    # An invalid envelope cannot acquire an API identity or guard.
    assert raised.value.status_code==status and not p.order and not p.records
    assert not hasattr(request.state,'request_id') and not p.guards


@pytest.mark.parametrize('args',[{}, {'limit':3,'nested':{'ids':[1,2]}},
    {'prompt':'  hello 世界\n','model':'ignored','systemPrompt':'ignored'}])
async def test_api_parser_preserves_arguments_and_records_identity(modules,preparation,args):
    p=preparation
    body={'user_id':7,'args':args,'request_id':999,'request_api_name':'frontend'}
    request=request_for(p.app,body)
    parsed=await modules('verify').parse_api_input(request,'example')
    # The caller owns API naming, while the helper returns only the common envelope.
    assert parsed=={'user_id':7,'args':args} and request.state.request_id==41
    assert p.records[0][:3]==(7,'example',args) and p.records[0][3].tzinfo is not None
    assert p.order==['user','request'] and not p.saved and not p.guards
    assert p.db.committed and p.db.released


@pytest.mark.parametrize('user_id',[-(2**31),2**31-1])
async def test_api_parser_accepts_integer_boundaries(modules,preparation,user_id):
    p=preparation;request=request_for(p.app,{'user_id':user_id,'args':{}})
    parsed=await modules('verify').parse_api_input(request,'example')
    assert parsed['user_id']==user_id and p.records[0][0]==user_id


@pytest.mark.parametrize('failure',['invalid_json','unsupported_character','unicode_encoding'])
async def test_unrecordable_json_is_422_and_rolls_back(modules,preparation,monkeypatch,failure):
    from psycopg.errors import InvalidTextRepresentation,UntranslatableCharacter
    from starlette.exceptions import HTTPException
    errors={'invalid_json':InvalidTextRepresentation('invalid JSON value'),
            'unsupported_character':UntranslatableCharacter('unsupported JSON character'),
            'unicode_encoding':UnicodeEncodeError('utf-8','\ud800',0,1,'unsupported character')}
    parser=modules('verify');p=preparation
    monkeypatch.setattr(parser,'save_request',AsyncMock(side_effect=errors[failure]))
    request=request_for(p.app,{'user_id':7,'args':{'prompt':'\x00'}})
    with pytest.raises(HTTPException) as raised:
        await parser.parse_api_input(request,'chat')
    assert raised.value.status_code==422
    assert raised.value.detail=='args contains values that cannot be stored as JSON.'
    assert p.db.released and not p.db.committed and not p.records
    assert not hasattr(request.state,'request_id') and not p.guards


# An API identity becomes visible only after the recording connection exits cleanly.
@pytest.mark.parametrize('phase',['lease_enter','commit','lease_exit'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_api_parser_waits_for_connection_exit(modules,preparation,phase,cancel):
    p=preparation;p.db.fail=phase
    error=asyncio.CancelledError() if cancel else RuntimeError('connection boundary')
    p.db.error=error
    request=request_for(p.app,{'user_id':7,'args':{}})
    with pytest.raises(type(error)) as raised:
        await modules('verify').parse_api_input(request,'example')
    # Failed or cancelled context exit must not publish an unconfirmed request ID.
    assert raised.value is error and not hasattr(request.state,'request_id')
    assert not p.saved and not p.guards
    if phase!='lease_enter':assert p.db.released
