"""SQL-only ownership and parameterization; native semantics are tested separately."""
import asyncio
from copy import deepcopy
from datetime import date
from zoneinfo import ZoneInfo

import pytest

from rag_support import function, hit, load, prepared
from support import Database

pytestmark=pytest.mark.rag

CASES=[
    ('save_meeting_chunks',(31,[prepared()])),('save_task_chunks',(101,[prepared()])),
    ('delete_meeting_chunks',(31,)),('load_visible_chunk_keys',({11:('all',)},)),
    ('load_chunks',({11:('all',)},[('task',101,1)])),
]


@pytest.mark.parametrize('name,args',CASES)
async def test_chunk_sql_uses_caller_connection_and_bound_values(name,args):
    module=load('chunks');db=Database();db.rowcount=1
    db.row=dict(chunk_id=51,start_index=0,end_index=7);db.rows=[hit(51)]
    before=deepcopy(args)
    await function(module,name)(db,*args)
    assert args==before
    assert not {'lease_enter','transaction_enter','commit'} & set(db.events)
    assert db.calls and all(params is not None for query,params in db.calls if '%s' in query)
    if name.startswith('save_'):
        assert all('returning' in query.lower() for query,_ in db.calls if 'insert' in query.lower())
        assert all('text' not in query.lower().split('values',1)[0] for query,_ in db.calls if 'insert' in query.lower())


@pytest.mark.parametrize('name,args,phase',[(name,args,phase) for name,args in CASES for phase in ['execute','fetch'] if phase!='fetch' or name!='delete_meeting_chunks'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_sql_failures_and_cancellation_are_left_to_caller(name,args,phase,cancel):
    error=asyncio.CancelledError() if cancel else RuntimeError('synthetic SQL boundary')
    db=Database(fail=phase,error=error);db.rowcount=1
    db.row=dict(chunk_id=1);db.rows=[hit()]
    with pytest.raises(type(error)) as caught:await function(load('chunks'),name)(db,*args)
    assert caught.value is error and 'commit' not in db.events


@pytest.mark.parametrize('name,parent',[('save_meeting_chunks',31),('save_task_chunks',101)])
async def test_empty_chunk_batches_do_not_issue_inserts(name,parent):
    db=Database();result=await function(load('chunks'),name)(db,parent,[])
    assert result==[] and not db.calls


async def test_selected_history_loader_binds_ids_and_omits_missing_rows():
    db=Database();db.rows=[dict(task_history_id=101,task_id=21,org_id=11)]
    result=await function(load('tasks'),'load_task_histories')(db,[101,999,101])
    assert result==db.rows and not db.committed
    assert any(params is not None and any(isinstance(value,(list,tuple)) and 101 in value for value in params) for _,params in db.calls)


@pytest.mark.parametrize('name,args',[
    ('load_task_histories',([] ,)),('load_chunks',({11:('all',)},[])),('load_visible_chunk_keys',({},)),
])
async def test_empty_lookup_inputs_do_not_scan_unrelated_sources(name,args):
    db=Database();db.rows=[]
    module=load('tasks' if name=='load_task_histories' else 'chunks')
    assert await function(module,name)(db,*args)==[]
    assert not db.calls


async def test_visible_keys_pass_organization_dates_and_indexed_assignment_parameters():
    db=Database();db.rows=[]
    options=dict(org_id=11,creation_start_date=date(2026,3,8),creation_end_date=date(2026,3,8),
                 due_start_date=date(2026,4,1),due_end_date=date(2026,4,30),assignee_ids=[8],
                 caller_timezone=ZoneInfo('America/Detroit'))
    await function(load('chunks'),'load_visible_chunk_keys')(db,{11:('all','executives')},**options)
    assert db.calls and not db.committed
    query=' '.join(str(sql).lower() for sql,_ in db.calls)
    assert 'task_history_ts' in query and 'due_date' in query and 'assignees' in query
    assert 'America/Detroit' not in query and '2026-03-08' not in query
