import asyncio
from datetime import UTC,datetime
from unittest.mock import Mock

import pytest

from support import Database,bind


@pytest.mark.parametrize('exists',[False,True])
async def test_check_user_read_only(modules,database,exists):
    database.row={'exists':exists}
    assert await modules('common').check_user(database,7) is exists
    assert len(database.calls)==1
    sql,params=database.calls[0]
    assert 'select' in sql.lower() and params is not None and 7 in params
    assert not any(x in database.events for x in ['commit','lease_enter'])


@pytest.mark.parametrize('failure',['execute','fetch'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_reads_propagate(modules,failure,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('read failure')
    for module,name in [('common','check_user'),('db','load_user_messages')]:
        db=Database(fail=failure,error=error)
        with pytest.raises(type(error)):await getattr(modules(module),name)(db,7)
        assert 'commit' not in db.events


async def test_load_history_parameterized_order(modules,database):
    database.rows=[{'message_id':5,'message_data':{}},{'message_id':8,'message_data':{}}]
    result=await modules('db').load_user_messages(database,7)
    assert result==database.rows
    sql,params=database.calls[0];sql=' '.join(sql.lower().split())
    assert 'join' in sql and 'request_api_name' in sql and 7 in params
    order=sql.split('order by',1)[1]
    assert 'message_id' in order and 'request_id' not in order
    assert 'commit' not in database.events


async def test_save_request_commits_before_return(modules,database):
    from psycopg.types.json import Jsonb
    ts=datetime.now(UTC);args={'prompt':'new'}
    result=await modules('db').save_request(database,7,'chat',args,ts)
    assert result==41 and database.committed and database.released
    assert len(database.calls)==1
    sql,params=database.calls[0]
    assert 'returning' in sql.lower() and 'requests' in sql.lower()
    assert 7 in params and 'chat' in params and ts in params
    assert any(isinstance(p,Jsonb) and p.obj==args for p in params)


@pytest.mark.parametrize('kind',['single','batch','empty'])
async def test_save_messages_converts_before_one_transaction(modules,messages,database,monkeypatch,kind):
    module=modules('db');original=module.db_message
    converted=[]
    def convert(msg,ts):
        assert 'lease_enter' not in database.events
        converted.append(msg)
        return original(msg,ts)
    bind(monkeypatch,module,'db_message',convert)
    human=messages.HumanMessage(content='prompt',id='41')
    items=[messages.AIMessage(content='one'),messages.ToolMessage(content='two',tool_call_id='c')]
    value=human if kind=='single' else items if kind=='batch' else []
    expected=[human] if kind=='single' else value
    ids=await module.save_messages(database,41,value)
    assert converted==expected and len(ids)==len(expected)
    assert len(database.calls)==len(expected) and database.committed and database.released
    assert database.events.count('transaction_enter')==1
    from psycopg.types.json import Jsonb
    for (sql,params),msg in zip(database.calls,expected):
        assert 'messages' in sql.lower() and 'requests' not in sql.lower() and 41 in params
        assert any(isinstance(x,Jsonb) and x.obj==messages.message_to_dict(msg) for x in params)


@pytest.mark.parametrize('phase',['lease_enter','transaction_enter','execute','fetch','commit','transaction_exit','lease_exit','second_insert'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_save_failure_matrix(modules,messages,phase,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('write boundary failed')
    db=Database(fail=phase,error=error)
    with pytest.raises(type(error)) as raised:
        await modules('db').save_messages(db,41,[messages.AIMessage(content='a'),messages.AIMessage(content='b')])
    assert raised.value is error
    if phase!='lease_enter':assert db.released
    if phase in {'execute','fetch','second_insert'}:assert 'rollback' in db.events
    assert len(db.calls)<=2


@pytest.mark.parametrize('phase',['lease_enter','transaction_enter','execute','fetch','commit','transaction_exit','lease_exit'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_request_failure_matrix(modules,phase,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('write boundary failed')
    db=Database(fail=phase,error=error)
    with pytest.raises(type(error)) as raised:
        await modules('db').save_request(db,7,'chat',{'prompt':'x'},datetime.now(UTC))
    assert raised.value is error and len(db.calls)<=1
    if phase!='lease_enter':assert db.released


async def test_conversion_failure_precedes_any_database_work(modules,messages,database,monkeypatch):
    module=modules('db')
    bind(monkeypatch,module,'db_message',Mock(side_effect=TypeError('serialization failed')))
    with pytest.raises(TypeError):await module.save_messages(database,41,messages.AIMessage(content='x'))
    assert not database.events and not database.calls
