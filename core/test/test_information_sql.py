"""Steps 1–3: SQL boundaries. Native query semantics live in test_information_postgres.py."""
import asyncio
from copy import deepcopy

import pytest

from information_support import SQL, NOW, changing, load, snapshot
from support import Database

CASES=[pytest.param(module,name,args,marks=pytest.mark.information(step),id=f'{module}.{name}')
       for module,(step,functions) in SQL.items() for name,args in functions.items()]
MANY={'load_users','list_user_organizations','list_all_organizations',
      'list_organization_members','load_organization_tasks',
      'load_one_task_full_history','load_meeting_related_tasks','load_organization_meetings'}
ONE={'get_organization','find_organization','load_task_row','load_task_detail','load_meeting_row','load_meeting_detail'}
IDS={'insert_organization':'org_id','insert_task':'task_id','insert_manual_snapshot':'task_history_id'}


def arguments(name,args):return (*args[:-1],changing(snapshot())|{'task_id':21}) if name in {'insert_task','insert_manual_snapshot'} else deepcopy(args)


@pytest.mark.parametrize('module,name,args',CASES)
async def test_sql_result_and_caller_ownership(module,name,args):
    db=Database();db.rowcount=1
    row={'exists':True,'count':4,'history_count':4,'count_task_history':4,'request_id':41,'org_id':11,
         'task_id':21,'task_history_id':101,'org_name':'club'}
    db.row=row;db.rows=[row]
    args=arguments(name,args);before=deepcopy(args)
    result=await getattr(load('utils.db.'+module),name)(db,*args)
    if name in MANY:assert result==[row]
    elif name in ONE:assert result==row
    elif name=='insert_task':assert result==dict(task_id=21,task_history_id=101)
    elif name in IDS:assert result==row[IDS[name]]
    elif name in {'check_user','update_default_role'}:assert result is True
    elif name=='count_task_history':assert result==4
    elif name=='lock_organization':assert result is None
    else:assert result==1
    assert args==before and db.calls
    assert not {'lease_enter','transaction_enter','commit','lease_exit'} & set(db.events)
    assert all(params is not None for sql,params in db.calls if '%s' in sql)
    parameters=[value for _,params in db.calls for value in (params or ())]
    for value in args:
        if not isinstance(value,(dict,bool)):assert value in parameters,f'{name} must bind its inputs rather than interpolate SQL'


@pytest.mark.parametrize('module,name,args',CASES)
@pytest.mark.parametrize('cancel',[False,True])
async def test_sql_execute_errors_propagate_without_http_translation(module,name,args,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('synthetic SQL failure')
    db=Database(fail='execute',error=error);db.rowcount=0
    with pytest.raises(type(error)) as raised:
        await getattr(load('utils.db.'+module),name)(db,*arguments(name,args))
    assert raised.value is error
    assert not {'commit','lease_enter','transaction_enter'} & set(db.events)


@pytest.mark.parametrize('module,name,args',[
    case for case in CASES if case.values[1] in MANY|ONE|set(IDS)|{'check_user','count_task_history'}])
async def test_sql_fetch_failure_is_not_swallowed(module,name,args):
    error=RuntimeError('synthetic fetch failure');db=Database(fail='fetch',error=error)
    with pytest.raises(RuntimeError) as raised:
        await getattr(load('utils.db.'+module),name)(db,*arguments(name,args))
    assert raised.value is error


@pytest.mark.parametrize('module,name,args',[
    case for case in CASES if case.values[1] in MANY|ONE|{'check_user','count_task_history'} or case.values[1].startswith(('delete_','update_','set_'))])
async def test_sql_missing_record_result(module,name,args):
    db=Database();db.rows=[];db.row=None;db.rowcount=0
    if name=='check_user':db.row={'exists':False}
    if name=='count_task_history':db.row={'count':0,'history_count':0,'count_task_history':0}
    result=await getattr(load('utils.db.'+module),name)(db,*arguments(name,args))
    expected=[] if name in MANY else None if name in ONE else False if name in {'check_user','update_default_role'} else 0
    assert result==expected


@pytest.mark.information(2)
async def test_membership_insert_uses_organization_default_without_overwriting_role():
    db=Database();db.rowcount=0
    assert await load('utils.db.members').insert_member(db,11,7)==0
    sql=' '.join(sql.lower() for sql,_ in db.calls)
    assert 'default_role_id from organizations' in sql
    assert 'on conflict' in sql and 'do nothing' in sql and 'do update' not in sql


@pytest.mark.information(2)
async def test_organization_lock_is_separate_from_read_and_creation():
    db=Database();db.row={'org_id':11}
    module=load('utils.db.organizations')
    await module.get_organization(db,11)
    assert all('for no key update' not in sql.lower() for sql,_ in db.calls)
    db.calls.clear();assert await module.lock_organization(db,11) is None
    assert any('for no key update' in sql.lower() for sql,_ in db.calls)
    db.calls.clear();assert await module.insert_organization(db,'club',7,NOW)==11
    sql=' '.join(sql.lower() for sql,_ in db.calls)
    assert 'default_role_id' in db.calls[0][0]
    assert 'set constraints' not in sql and 'for no key update' not in sql
    assert 'INSERT INTO roles' in db.calls[1][0]
    assert db.calls[-1][1]==(11,7)
    assert 'INSERT INTO belongs' in db.calls[-1][0]


@pytest.mark.information(2)
async def test_organization_creator_membership_failure_propagates_to_caller():
    db=Database();db.row={'org_id':11}
    execute=db.execute
    failure=RuntimeError('synthetic creator membership failure')
    async def insert_fails(sql,params=None):
        if 'INSERT INTO belongs' in sql:
            raise failure
        return await execute(sql,params)
    db.execute=insert_fails
    with pytest.raises(RuntimeError) as raised:
        await load('utils.db.organizations').insert_organization(db,'club',7,NOW)
    assert raised.value is failure and 'commit' not in db.events


@pytest.mark.information(3)
async def test_snapshot_insertion_copies_only_the_seven_changing_fields():
    db=Database();db.row={'task_history_id':102}
    old=snapshot(task_id=654,meeting_id=31,editor=None);before=deepcopy(old)
    assert await load('utils.db.tasks').insert_manual_snapshot(db,(old)["task_id"], 7,old)==102
    assert db.calls[0][1][0]==654
    sql=' '.join(query.lower() for query,_ in db.calls)
    inserted=sql.split('values',1)[0]
    assert 'task_history_ts' not in inserted and old==before
    values=[value for _,params in db.calls for value in (params or ())]
    assert 101 not in values and NOW not in values and 31 not in values


@pytest.mark.information(3)
@pytest.mark.parametrize('by_meeting,source_id',[(False,7),(True,31)])
async def test_insert_task_saves_initial_snapshot_before_returning(by_meeting,source_id):
    db=Database();db.row={'task_id':21,'task_history_id':101}
    value=changing(snapshot());before=deepcopy(value)
    assert await load('utils.db.tasks').insert_task(db,11,by_meeting,source_id,value)==dict(task_id=21,task_history_id=101)
    assert len(db.calls)==2 and value==before
    assert 'INSERT INTO tasks (' in db.calls[0][0]
    assert 'INSERT INTO tasks_history (' in db.calls[1][0]
    assert db.calls[1][1][:2]==(21,source_id)
    assert ('editor, meeting_id' if not by_meeting else 'meeting_id, editor') in db.calls[1][0]
    assert not {'lease_enter','commit','transaction_enter'} & set(db.events)


@pytest.mark.information(3)
@pytest.mark.parametrize('by_meeting', [False,True])
async def test_insert_task_propagates_initial_snapshot_failure(monkeypatch,by_meeting):
    from unittest.mock import AsyncMock
    module=load('utils.db.tasks');db=Database();db.row={'task_id':21}
    failure=RuntimeError('synthetic initial snapshot failure')
    insert=AsyncMock(side_effect=failure)
    monkeypatch.setattr(module,'insert_meeting_snapshot' if by_meeting else 'insert_manual_snapshot',insert)
    value=changing(snapshot())
    with pytest.raises(RuntimeError) as raised:
        await module.insert_task(db,11,by_meeting,7,value)
    assert raised.value is failure
    insert.assert_awaited_once_with(db,21,7,value)
