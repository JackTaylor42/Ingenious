import asyncio
from datetime import UTC,datetime
from unittest.mock import Mock

import pytest

from support import Database,bind


@pytest.mark.parametrize('exists',[False,True])
async def test_check_user_read_only(modules,database,exists):
    database.row={'exists':exists}
    assert await modules('users').check_user(database,7) is exists
    assert len(database.calls)==1
    sql,params=database.calls[0]
    assert 'select' in sql.lower() and params is not None and 7 in params
    # DEPRECATED: Read helpers release their own lease without inserting rows.
    assert not database.committed and not database.released
    assert database.events==['execute','fetch']


@pytest.mark.parametrize('failure',['execute','fetch'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_reads_propagate(modules,failure,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('read failure')
    for module,name in [('users','check_user'),('db','load_user_messages')]:
        db=Database(fail=failure,error=error)
        with pytest.raises(type(error)):await getattr(modules(module),name)(db,7)
        # DEPRECATED: Failure and cancellation cannot strand a successfully acquired lease.
        assert not db.committed and not db.released and 'lease_enter' not in db.events


async def test_load_history_parameterized_order(modules,database):
    database.rows=[{'message_id':5,'message_data':{}},{'message_id':8,'message_data':{}}]
    result=await modules('db').load_user_messages(database,7)
    assert result==database.rows
    sql,params=database.calls[0];sql=' '.join(sql.lower().split())
    assert 'join' in sql and 'request_api_name' in sql and 7 in params
    order=sql.split('order by',1)[1]
    assert 'message_id' in order and 'request_id' not in order
    assert database.events==['execute','fetch'] and not database.released


async def test_save_request_returns_id_without_committing(modules,database):
    from psycopg.types.json import Jsonb
    ts=datetime.now(UTC);args={'prompt':'new'}
    result=await modules('common').save_request(database,7,'chat',args,ts)
    assert result==41 and not database.committed and not database.released
    assert len(database.calls)==1
    sql,params=database.calls[0]
    assert 'returning' in sql.lower() and 'requests' in sql.lower()
    assert 7 in params and 'chat' in params and ts in params
    assert any(isinstance(p,Jsonb) and p.obj==args for p in params)


@pytest.mark.parametrize('kind',['single','batch','empty'])
async def test_save_messages_writes_prepared_rows_in_order(modules,messages,database,kind):
    from psycopg.types.json import Jsonb
    human=messages.HumanMessage(content='prompt',id='41')
    items=[messages.AIMessage(content='one'),messages.ToolMessage(content='two',tool_call_id='c')]
    expected=[human] if kind=='single' else items if kind=='batch' else []
    # Callers finish native conversion before providing rows and a connection.
    rows=[modules('agent').db_message(message,datetime.now(UTC)) for message in expected]
    ids=await modules('db').save_messages(database,41,rows)
    assert len(ids)==len(expected) and len(database.calls)==len(expected)
    assert not database.committed and not database.released and 'lease_enter' not in database.events
    for (sql,params),msg in zip(database.calls,expected):
        assert 'messages' in sql.lower() and 'requests' not in sql.lower() and 41 in params
        assert any(isinstance(x,Jsonb) and x.obj==messages.message_to_dict(msg) for x in params)


@pytest.mark.parametrize('phase',['lease_enter','execute','fetch','commit','lease_exit','second_insert'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_save_failure_matrix(modules,messages,phase,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('write boundary failed')
    db=Database(fail=phase,error=error)
    rows=[modules('agent').db_message(messages.AIMessage(content=text),datetime.now(UTC)) for text in ['a','b']]
    with pytest.raises(type(error)) as raised:
        async with db.connection() as connection:
            await modules('db').save_messages(connection,41,rows)
    assert raised.value is error
    if phase!='lease_enter':assert db.released
    if phase in {'execute','fetch','second_insert'}:assert 'rollback' in db.events
    assert len(db.calls)<=2


@pytest.mark.parametrize('phase',['lease_enter','execute','fetch','commit','lease_exit'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_request_failure_matrix(modules,phase,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('write boundary failed')
    db=Database(fail=phase,error=error)
    with pytest.raises(type(error)) as raised:
        async with db.connection() as connection:
            await modules('common').save_request(connection,7,'chat',{'prompt':'x'},datetime.now(UTC))
    assert raised.value is error and len(db.calls)<=1
    if phase!='lease_enter':assert db.released


async def test_conversion_failure_precedes_any_database_work(modules,messages,database,monkeypatch):
    module=modules('chat')
    bind(monkeypatch,module,'db_message',Mock(side_effect=TypeError('serialization failed')))
    final=[messages.HumanMessage(content='input',id='41'),messages.AIMessage(content='x')]
    with pytest.raises(TypeError):
        await module.save_model_response(final,{'request_id':41,'human_message_id':'41'},database)
    assert not database.events and not database.calls
