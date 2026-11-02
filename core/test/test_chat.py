import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock,Mock

import pytest

from support import Database,bind


def request_for(app,body):
    from starlette.requests import Request
    async def receive():return {'type':'http.request','body':json.dumps(body).encode(),'more_body':False}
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
    def parsing(body):step('parse');return parse(body)
    async def exists(*args):step('user');return controls.exists
    async def record(pool,user,api,args,ts):
        step('request');records.append((user,api,args,ts));return 41
    def locking(*args):step('lock');return lock(*args)
    async def save(pool,rid,msg):step('human');saved.append(msg);return [101]
    async def load(*args):
        step('load');return [{'message_data':messages.message_to_dict(saved[-1])}]
    restore=modules('agent').restore_history
    def restoring(rows):step('restore');return restore(rows)
    def ordering(values):step('order');return list(values)
    for name,value in [('parse_chat_input',parsing),('check_user',exists),('save_request',record),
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
    assert p.saved[0].content=='  exact\n' and p.saved[0].id=='41'
    assert p.guards=={7:41} and p.db.released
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
    assert raised.value.status_code==404 and not p.records and not p.guards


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
