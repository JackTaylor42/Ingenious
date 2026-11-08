"""Native schema, SQL semantics, and short organization-lock integration."""
import asyncio

import psycopg
import pytest

from test_postgres import postgres, create_organization
from test_information_postgres import add_meeting
from zoom_support import NOW, function, load

pytestmark=[pytest.mark.database,pytest.mark.integration]
NUMBER=98765432101


@pytest.mark.zoom(8)
async def test_pending_schema_nullable_uuid_occurrence_and_required_api_id(postgres):
    p=postgres;org=await create_organization(p)
    meeting=await add_meeting(p,org,meeting_zoom_number=NUMBER,api_meeting_id=NUMBER,zoom_occurrence_id='opaque')
    async with p.pool.connection() as c:
        row=await (await c.execute('SELECT * FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row['meeting_zoom_uuid'] is None and row['actual_time'] is None
        assert row['zoom_occurrence_id']=='opaque' and row['api_meeting_id']==NUMBER
        assert row['transcript_status']==row['summary_status']=='pending'
        with pytest.raises(psycopg.errors.NotNullViolation):
            async with c.transaction():
                await c.execute('UPDATE meetings SET api_meeting_id=NULL WHERE meeting_id=%s',(meeting,))


@pytest.mark.zoom(8)
async def test_pending_uniqueness_is_org_number_not_occurrence_api_or_global(postgres):
    p=postgres;org=await create_organization(p);other=await create_organization(p)
    first=await add_meeting(p,org,meeting_zoom_number=NUMBER,api_meeting_id=1,zoom_occurrence_id='one')
    with pytest.raises(psycopg.errors.UniqueViolation) as error:
        await add_meeting(p,org,meeting_zoom_number=NUMBER,api_meeting_id=2,zoom_occurrence_id='two')
    assert error.value.diag.constraint_name=='meetings_pending_org_zoom_number_unique'
    cross=await add_meeting(p,other,meeting_zoom_number=NUMBER,api_meeting_id=3)
    async with p.pool.connection() as c:
        await c.execute('UPDATE meetings SET actual_time=%s,meeting_zoom_uuid=%s WHERE meeting_id=%s',(NOW,'actual',first))
        await c.execute('UPDATE meetings SET actual_time=%s,meeting_zoom_uuid=%s WHERE meeting_id=%s',(NOW,'actual',cross))
        shared=await (await c.execute('SELECT meeting_id FROM meetings WHERE meeting_zoom_uuid=%s',('actual',))).fetchall()
        assert {row['meeting_id'] for row in shared}=={first,cross}
    later=await add_meeting(p,org,meeting_zoom_number=NUMBER)
    async with p.pool.connection() as c:
        await c.execute('DELETE FROM meetings WHERE meeting_id=%s',(later,))
    assert await add_meeting(p,org,meeting_zoom_number=NUMBER)


@pytest.mark.zoom(9)
async def test_native_registration_insert_and_load_round_trip_preserve_user_title(postgres):
    module=load('utils.db.meetings')
    insert=function(module,'insert_zoom_meeting');read=function(module,'load_zoom_meeting')
    p=postgres;org=await create_organization(p)
    async with p.pool.connection() as c:
        result=await insert(c,org,p.user,'User Defined Title','executives',NUMBER,12345678901,'opaque',NOW,'https://example.invalid/fresh')
        row=await read(c,result)
        assert row['org_id']==org and row['user_id']==p.user
        assert row['meeting_title']=='User Defined Title' and row['meeting_visibility']=='executives'
        assert row['meeting_zoom_number']==NUMBER and row['api_meeting_id']==12345678901
        assert row['zoom_occurrence_id']=='opaque' and row['meeting_zoom_uuid'] is None
        assert row['scheduled_time']==NOW and row['actual_time'] is None
        assert row['meeting_zoom_link']=='https://example.invalid/fresh'
        assert await read(c,-1) is None


@pytest.mark.zoom(11)
@pytest.mark.parametrize('existing_status',['pending','ready','error'])
async def test_native_duplicate_actual_session_rejected_before_any_changes(postgres,existing_status):
    call=function(load('utils.db.meetings'),'associate_zoom_meeting_session')
    lock=load('utils.db.organizations').lock_organization
    p=postgres;org=await create_organization(p);other=await create_organization(p)
    original=await add_meeting(p,org,meeting_zoom_number=NUMBER,actual_time=NOW,
        meeting_zoom_uuid='claimed',transcript_status=existing_status)
    selected=await add_meeting(p,org,meeting_zoom_number=NUMBER)
    cross_org=await add_meeting(p,other,meeting_zoom_number=NUMBER)
    async with p.pool.connection() as c:
        before=await (await c.execute('SELECT * FROM meetings WHERE org_id=%s ORDER BY meeting_id',(org,))).fetchall()
        await lock(c,org)
        assert await call(c,org,selected,'claimed',NOW) is None
        after=await (await c.execute('SELECT * FROM meetings WHERE org_id=%s ORDER BY meeting_id',(org,))).fetchall()
        assert after==before
        assert await call(c,org,original,'claimed',NOW)==1
    async with p.pool.connection() as c:
        await lock(c,other)
        assert await call(c,other,cross_org,'claimed',NOW)==1
        assert await call(c,other,-1,'unused',NOW)==0


@pytest.mark.zoom(11)
async def test_native_association_resets_status_and_preserves_title_schedule_and_summary(postgres):
    call=function(load('utils.db.meetings'),'associate_zoom_meeting_session')
    p=postgres;org=await create_organization(p)
    meeting=await add_meeting(p,org,scheduled_time=NOW,actual_time=NOW,meeting_zoom_uuid='previous',transcript_status='ready',summary_status='error')
    async with p.pool.connection() as c:
        await load('utils.db.organizations').lock_organization(c,org)
        assert await call(c,org,meeting,'replacement',NOW)==1
        row=await (await c.execute('SELECT * FROM meetings WHERE meeting_id=%s',(meeting,))).fetchone()
        assert row['meeting_zoom_uuid']=='replacement' and row['actual_time']==NOW
        assert row['transcript_status']=='pending' and row['summary_status']=='error'
        assert row['meeting_title']=='Meeting' and row['scheduled_time']==NOW


@pytest.mark.zoom(11)
async def test_native_competing_meetings_cannot_both_claim_same_session(postgres):
    call=function(load('utils.db.meetings'),'associate_zoom_meeting_session')
    lock=load('utils.db.organizations').lock_organization
    p=postgres;org=await create_organization(p)
    first=await add_meeting(p,org,meeting_zoom_number=NUMBER)
    second=await add_meeting(p,org,meeting_zoom_number=NUMBER+1)
    async with p.pool.connection() as owner,p.pool.connection() as waiter,p.pool.connection() as observer:
        await lock(owner,org)
        assert await call(owner,org,first,'contended',NOW)==1
        async def claim():
            await lock(waiter,org)
            return await call(waiter,org,second,'contended',NOW)
        async with asyncio.TaskGroup() as group:
            waiting=group.create_task(claim())
            async with asyncio.timeout(3):
                while True:
                    blockers=await (await observer.execute('SELECT pg_blocking_pids(%s) AS ids',(waiter.info.backend_pid,))).fetchone()
                    if owner.info.backend_pid in blockers['ids']:break
                    await asyncio.sleep(0)
            assert not waiting.done()
            await owner.commit()
        assert waiting.result() is None


@pytest.mark.zoom(12)
async def test_native_status_update_changes_only_selected_ids_and_rolls_back(postgres):
    call=function(load('utils.db.meetings'),'set_zoom_transcript_status')
    p=postgres;org=await create_organization(p)
    selected=await add_meeting(p,org);untouched=await add_meeting(p,org)
    async with p.pool.connection() as c:
        assert await call(c,[selected],'ready')==1
        assert await call(c,[-1],'error')==0
        with pytest.raises(RuntimeError):
            async with c.transaction():
                assert await call(c,[selected],'error')==1
                raise RuntimeError('synthetic rollback')
        rows=await (await c.execute('SELECT meeting_id,transcript_status,summary_status FROM meetings WHERE org_id=%s ORDER BY meeting_id',(org,))).fetchall()
        assert rows==[{'meeting_id':selected,'transcript_status':'ready','summary_status':'pending'},
                      {'meeting_id':untouched,'transcript_status':'pending','summary_status':'pending'}]
