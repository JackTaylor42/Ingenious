"""Caller-owned SQL boundaries; native semantics are tested separately."""
import asyncio

import pytest

from zoom_support import NOW, database, function, load

CALLS=[
    pytest.param('load_meeting_row',(31,),marks=pytest.mark.zoom(9)),
    pytest.param('insert_zoom_meeting',(11,7,'User title','all',98765432101,None,NOW,'https://example.invalid/fresh'),marks=pytest.mark.zoom(9)),
    pytest.param('associate_zoom_meeting_session',(11,31,'actual',NOW),marks=pytest.mark.zoom(11)),
    pytest.param('set_zoom_transcript_status',(31,'ready'),marks=pytest.mark.zoom(12)),
]


FAILURES=[pytest.param(*case.values,failure,marks=case.marks,id=case.values[0]+'-'+failure)
          for case in CALLS for failure in ['execute','fetch']
          if not (case.values[0]=='set_zoom_transcript_status' and failure=='fetch')]


@pytest.mark.parametrize('name,args,failure',FAILURES)
@pytest.mark.parametrize('cancel',[False,True])
async def test_meeting_sql_failures_propagate_without_transaction_or_http_ownership(name,args,failure,cancel):
    call=function(load('utils.db.meetings'),name)
    db=database();db.fail=failure
    db.error=asyncio.CancelledError() if cancel else RuntimeError('synthetic SQL failure')
    with pytest.raises(type(db.error)):await call(db,*args)
    assert not {'commit','rollback','lease_enter','transaction_enter'} & set(db.events)


@pytest.mark.zoom(9)
@pytest.mark.parametrize('row',[None,{'meeting_id':31,'org_id':11,'summary_status':'pending'}])
async def test_load_zoom_meeting_uses_internal_id_and_returns_native_row(row):
    call=function(load('utils.db.meetings'),'load_meeting_row');db=database();db.row=row
    assert await call(db,31)==row
    assert len(db.calls)==1 and db.calls[0][1]==(31,)
    assert not {'commit','lease_enter'} & set(db.events)


@pytest.mark.zoom(12)
@pytest.mark.parametrize('status',['ready','error'])
@pytest.mark.parametrize('count',[0,1])
async def test_status_update_returns_affected_count_without_committing(status,count):
    call=function(load('utils.db.meetings'),'set_zoom_transcript_status');db=database();db.rowcount=count
    assert await call(db,31,status)==count
    assert len(db.calls)==1 and db.calls[0][1]==(status,31)
    assert 'WHERE meeting_id = %s' in db.calls[0][0]
    assert not {'commit','lease_enter','transaction_enter'} & set(db.events)


@pytest.mark.zoom(9)
async def test_insert_zoom_meeting_returns_identity_without_owning_transaction():
    call=function(load('utils.db.meetings'),'insert_zoom_meeting')
    db=database();db.row={'meeting_id':31}
    assert await call(db,11,7,'User title','all',98765432101,'opaque',NOW,'https://example.invalid/fresh')==31
    assert not {'commit','rollback','lease_enter','transaction_enter'} & set(db.events)
    params=[value for _,values in db.calls for value in (values or ())]
    assert 'User title' in params and 'opaque' in params and 98765432101 in params


@pytest.mark.zoom(11)
@pytest.mark.parametrize('conflict',[False,True])
@pytest.mark.parametrize('count',[0,1])
async def test_association_checks_another_meeting_before_update_and_keeps_transaction_caller_owned(conflict,count):
    call=function(load('utils.db.meetings'),'associate_zoom_meeting_session')
    db=database();db.row={'meeting_id':32} if conflict else None;db.rowcount=count
    assert await call(db,11,31,'actual',NOW)==(None if conflict else count)
    assert not {'commit','rollback','lease_enter','transaction_enter'} & set(db.events)
    if conflict:assert not any(query.lstrip().lower().startswith('update') for query,_ in db.calls)
