"""Real SQL and multi-function Information workflows; opt in with --database."""
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi import FastAPI

from information_support import APIS, FIELDS, NOW, changing, load, response, snapshot
from support import asgi_call
from test_postgres import postgres, create_organization, second_user

pytestmark=[pytest.mark.database,pytest.mark.integration]


async def add_meeting(p,org,**changes):
    row=dict(meeting_title='Meeting',meeting_zoom_uuid=uuid.uuid4().hex,meeting_zoom_number=98765432101,
             meeting_zoom_link='https://example.invalid/meeting',scheduled_time=NOW,actual_time=None,
             meeting_visibility='all',org_id=org,user_id=p.user,transcript_status='pending',summary_status='pending')|changes
    async with p.pool.connection() as c:
        result=await (await c.execute(
          'INSERT INTO meetings (meeting_title,meeting_zoom_uuid,meeting_zoom_number,meeting_zoom_link,scheduled_time,'
          'actual_time,meeting_visibility,org_id,user_id,transcript_status,summary_status) '
          'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING meeting_id',tuple(row.values()))).fetchone()
    return result['meeting_id']


async def add_task(p,org,versions):
    async with p.pool.connection() as c:
        task=await load('utils.db.tasks').insert_task(c,org)
        ids=[]
        for changes in versions:
            source=changes.get('meeting_id');editor=None if source is not None else p.user
            row=changing(snapshot())|{key:value for key,value in changes.items() if key in FIELDS}
            result=await (await c.execute(
              'INSERT INTO tasks_history (task_id,meeting_id,editor,task_name,status,task_visibility,overview,due_date,to_dos,assignees,task_history_ts) '
              'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING task_history_id',
              (task,source,editor,*(row[key] for key in FIELDS),changes.get('task_history_ts',NOW)))).fetchone()
            ids.append(result['task_history_id'])
    return task,ids


@pytest.mark.information(1)
async def test_native_user_helpers_and_audit(postgres):
    p=postgres;users=load('utils.db.users');common=load('utils.db.common');other=await second_user(p)
    async with p.pool.connection() as c:
        await c.execute("UPDATE users SET first_name='same',last_name='same' WHERE user_id=ANY(%s)",([p.user,other],))
        assert await users.check_user(c,p.user) is True and await users.check_user(c,-1) is False
        people=await users.load_people(c,[other,p.user,other,-2,-1])
        real=await (await c.execute('SELECT user_id,user_name,first_name,last_name FROM users WHERE user_id=ANY(%s) ORDER BY first_name,last_name,user_name',([p.user,other],))).fetchall()
        assert people==real+[dict(user_id=i,user_name=None,first_name=None,last_name=None) for i in [-2,-1]]
        await c.execute("UPDATE users SET first_name='z' WHERE user_id=%s",(p.user,))
        assert [row['user_id'] for row in await users.load_people(c,[p.user,other])]==[other,p.user]
        await c.execute("UPDATE users SET first_name='same',last_name='z' WHERE user_id=%s",(p.user,))
        assert [row['user_id'] for row in await users.load_people(c,[p.user,other])]==[other,p.user]
        assert await users.load_people(c,[])==[]
        rid=await common.save_request(c,other,'tasks/read',{'task_id':21},NOW)
        await c.execute("INSERT INTO messages (request_id,message_type,message_data,message_ts,error) VALUES (%s,'human',%s,%s,false)",(rid,'{"type":"human","data":{"content":"synthetic"}}',NOW))
        assert await users.delete_user(c,other)==1 and await users.delete_user(c,other)==0
        assert await (await c.execute('SELECT request_id FROM requests WHERE request_id=%s',(rid,))).fetchone() is None
        assert await (await c.execute('SELECT message_id FROM messages WHERE request_id=%s',(rid,))).fetchone() is None
        assert await users.load_people(c,[other])==[dict(user_id=other,user_name=None,first_name=None,last_name=None)]


@pytest.mark.information(2)
async def test_native_organization_and_membership_catalog(postgres):
    p=postgres;orgs=load('utils.db.organizations');members=load('utils.db.members');other=await second_user(p)
    name='information-'+uuid.uuid4().hex
    async with p.pool.connection() as c:
        org=await orgs.insert_organization(c,name,p.user,NOW);p.orgs.append(org)
        assert await members.insert_membership(c,org,p.user,'Executive')==1
        assert await members.insert_membership(c,org,p.user,'Member')==0
        assert await members.insert_membership(c,org,other,'Member')==1
    async with p.pool.connection() as c:
        assert await orgs.get_organization(c,org)==dict(org_id=org,org_name=name,leader_id=p.user,register_ts=NOW)
        assert await orgs.get_organization(c,-1) is None
        assert await orgs.lock_organization(c,org) is None and await orgs.lock_organization(c,-1) is None
        assert await orgs.find_organization(c,name)==dict(org_id=org,org_name=name)
        assert await orgs.find_organization(c,name.upper()) is None
        names=await orgs.list_all_organizations(c);assert names==sorted(names,key=lambda r:r['org_name'])
        assert dict(org_id=org,org_name=name) in names
        assert await orgs.list_user_organizations(c,p.user)==[dict(org_id=org,org_name=name,leader_id=p.user,position='Executive')]
        assert await orgs.list_user_led_organizations(c,p.user)==[dict(org_id=org)]
        assert await orgs.list_user_organizations(c,-1)==[] and await orgs.list_user_led_organizations(c,-1)==[]
        roster=await members.list_organization_members(c,org)
        assert {r['user_id']:r['position'] for r in roster}=={p.user:'Executive',other:'Member'}
        assert all(set(r)=={'user_id','user_name','first_name','last_name','position'} for r in roster)
        assert await members.list_organization_members(c,-1)==[]
        expected=[dict(user_id=i,position=role) for i,role in sorted([(p.user,'Leader'),(other,'Member')])]
        assert await members.list_member_positions(c,org)==expected
        assert await members.list_member_positions(c,org,[other,p.user,other,-1])==expected
        assert await members.list_member_positions(c,org,[])==[]
        assert await members.list_member_positions(c,-1)==[]
        assert await members.list_user_memberships(c,other)==[dict(org_id=org,user_id=other,position='Member')]
        assert await members.list_user_memberships(c,-1)==[]
        assert await members.update_member_role(c,org,other,'Executive')==1
        assert await members.update_member_role(c,org,-1,'Member')==0
        assert await orgs.update_organization_leader(c,org,other)==1
        assert await orgs.update_organization_leader(c,-1,other)==0
        assert await members.list_member_positions(c,org,[p.user,other])==[
          dict(user_id=i,position=role) for i,role in sorted([(p.user,'Executive'),(other,'Leader')])]
        assert await members.delete_membership(c,org,p.user)==1 and await members.delete_membership(c,org,p.user)==0
        assert await orgs.delete_organization(c,org)==1 and await orgs.delete_organization(c,org)==0
        assert await members.list_organization_members(c,org)==[]
        assert await load('utils.db.users').check_user(c,p.user)


@pytest.mark.information(3)
async def test_native_latest_task_filters_history_and_outcomes(postgres):
    p=postgres;org=await create_organization(p);other_org=await create_organization(p)
    meeting=await add_meeting(p,org);tasks=load('utils.db.tasks')
    task,ids=await add_task(p,org,[dict(meeting_id=meeting,task_visibility='all',assignees=[p.user]),
      dict(task_visibility='executives',assignees=[],task_name='Latest',status='complete',task_history_ts=NOW-timedelta(days=1))])
    updated,updated_ids=await add_task(p,org,[dict(assignees=[]),dict(meeting_id=meeting,assignees=[p.user])])
    foreign,_=await add_task(p,other_org,[dict(meeting_id=meeting)])
    async with p.pool.connection() as c:
        no_history=await tasks.insert_task(c,org)
        rows=await tasks.load_organization_tasks(c,org)
        assert [row['task_id'] for row in rows]==[task,updated] and no_history not in [row['task_id'] for row in rows]
        current=rows[0];assert current['task_history_id']==ids[-1] and current['task_name']=='Latest' and current['status']=='complete'
        assert current['task_visibility']=='executives' and current['assignees']==[]
        assert set(current)=={'task_id','org_id','task_history_id',*FIELDS,'meeting_id','editor','task_history_ts'}
        assert await tasks.load_organization_tasks(c,org,task_ids=[])==[]
        assert await tasks.load_organization_tasks(c,org,task_ids=[foreign,-1])==[]
        assert [r['task_id'] for r in await tasks.load_organization_tasks(c,org,task_ids=[task,task])]==[task]
        assert [r['task_id'] for r in await tasks.load_organization_tasks(c,org,task_visibility='all')]==[updated]
        assert [r['task_id'] for r in await tasks.load_organization_tasks(c,org,assignee_id=p.user)]==[updated]
        assert [r['task_id'] for r in await tasks.load_organization_tasks(c,org,meeting_id=meeting)]==[task,updated]
        assert await tasks.load_organization_tasks(c,org,task_ids=[task],assignee_id=p.user,task_visibility='all')==[]
        history=await tasks.load_task_history(c,task)
        assert [r['task_history_id'] for r in history]==ids[::-1]
        assert history[-1]['source_meeting_title']=='Meeting' and history[-1]['source_meeting_org_id']==org
        assert history[0]['source_meeting_title'] is None
        assert await tasks.count_task_history(c,task)==2 and await tasks.count_task_history(c,no_history)==0
        assert await tasks.load_task_history(c,-1)==[]
        assert await tasks.load_meeting_outcomes(c,org,meeting)==[
          dict(task_id=task,earliest_task_history_id=ids[0],meeting_task_history_id=ids[0]),
          dict(task_id=updated,earliest_task_history_id=updated_ids[0],meeting_task_history_id=updated_ids[1])]
        assert await tasks.load_meeting_outcomes(c,org,-1)==[]
        manual=changing(current)|{'overview':'manual','assignees':[p.user]}
        new_id=await tasks.insert_snapshot(c,task,p.user,manual)
        new=(await tasks.load_task_history(c,task))[0]
        assert new_id>ids[-1] and new['editor']==p.user and new['meeting_id'] is None
        assert changing(new)==manual and new['task_history_ts']>NOW-timedelta(days=1)
        assert await tasks.delete_task(c,task)==1 and await tasks.delete_task(c,task)==0
        assert await tasks.count_task_history(c,task)==0
        assert await load('utils.db.meetings').load_organization_meetings(c,org,meeting)


@pytest.mark.information(3)
async def test_native_meeting_metadata_order_preserved_sources_and_org_cascades(postgres):
    p=postgres;org=await create_organization(p);registrant=await second_user(p);meetings=load('utils.db.meetings')
    first=await add_meeting(p,org,scheduled_time=NOW+timedelta(days=2),user_id=registrant)
    second=await add_meeting(p,org,scheduled_time=NOW,actual_time=NOW+timedelta(days=3),transcript_status='ready',summary_status='error')
    third=await add_meeting(p,org,scheduled_time=NOW+timedelta(days=3))
    task,ids=await add_task(p,org,[dict(meeting_id=first)])
    async with p.pool.connection() as c:
        await load('utils.db.users').delete_user(c,registrant)
        rows=await meetings.load_organization_meetings(c,org)
        assert [r['meeting_id'] for r in rows]==[third,second,first]
        assert rows[-1]['has_happened'] is False and rows[1]['has_happened'] is True
        assert rows[1]['meeting_time']==NOW+timedelta(days=3)
        assert rows[-1]['registered_by']==dict(user_id=registrant,user_name=None,first_name=None,last_name=None)
        assert rows[1]['transcript_status']=='ready' and rows[1]['summary_status']=='error'
        assert rows[0]['meeting_zoom_number']==98765432101
        assert not {'user_id','user_name','first_name','last_name'} & rows[0].keys()
        assert await meetings.load_organization_meetings(c,org,-1)==[]
        assert [r['meeting_id'] for r in await meetings.load_organization_meetings(c,org,second)]==[second]
        assert await meetings.set_meeting_visibility(c,first,'executives')==1
        assert await meetings.set_meeting_visibility(c,-1,'all')==0
        assert await meetings.delete_meeting(c,first)==1 and await meetings.delete_meeting(c,first)==0
        history=await load('utils.db.tasks').load_task_history(c,task)
        assert history[0]['meeting_id']==first and history[0]['source_meeting_title'] is None
        rid=await load('utils.db.common').save_request(c,p.user,'tasks/read',{},NOW)
        assert await load('utils.db.organizations').delete_organization(c,org)==1
        assert await meetings.load_organization_meetings(c,org)==[]
        assert await load('utils.db.tasks').count_task_history(c,task)==0
        assert await (await c.execute('SELECT request_id FROM requests WHERE request_id=%s',(rid,))).fetchone()
        assert await load('utils.db.users').check_user(c,p.user)


def app_for(p,step):
    app=FastAPI();app.state.pool=p.pool;app.state.guards={}
    for required,module,function,route,status,_ in APIS:
        if required<=step:
            app.add_api_route('/'+route,getattr(load('handlers.'+module),function),methods=['POST'],status_code=status)
    return app


async def call(app,user,route,args):
    return response(await asgi_call(app,{'user_id':user,'args':args},path='/'+route))


@pytest.mark.information(8)
async def test_native_organization_handlers_audit_and_registration_rollback(postgres):
    p=postgres;app=app_for(p,8);name='information-'+uuid.uuid4().hex
    status,body=await call(app,p.user,'organizations/register',{'org_name':' '+name.upper()+' '})
    assert status==201 and body['org_name']==name;org=body['org_id'];p.orgs.append(org)
    assert (await call(app,p.user,'organizations/read',{'org_id':org}))[1]['people'][0]['position']=='Leader'
    assert await call(app,p.user,'organizations/search',{'query':name.upper()})==(200,{'found':True,'organizations':[body]})
    assert (await call(app,p.user,'organizations/register',{'org_name':name}))[0]==409
    assert (await call(app,p.user,'organizations/read',{'org_id':True}))[0]==422
    async with p.pool.connection() as c:
        records=await (await c.execute('SELECT request_api_name,request_args FROM requests WHERE user_id=%s ORDER BY request_id',(p.user,))).fetchall()
        assert len(records)==5 and records[0]['request_args']['org_name']==' '+name.upper()+' '
        assert records[-1]['request_args']=={'org_id':True}
        assert await load('utils.db.members').list_member_positions(c,org)==[dict(user_id=p.user,position='Leader')]
    listed=await call(app,p.user,'organizations/list',{})
    assert listed==(200,{'organizations':[dict(org_id=org,org_name=name,position='Leader')]})
    assert await call(app,p.user,'organizations/delete',{'org_id':org})==(204,None)
    async with p.pool.connection() as c:
        assert await load('utils.db.organizations').get_organization(c,org) is None
        assert await load('utils.db.users').check_user(c,p.user)


@pytest.mark.information(9)
async def test_native_demotion_transfer_departure_and_account_cascades(postgres):
    p=postgres;org=await create_organization(p);other=await second_user(p);app=app_for(p,9)
    async with p.pool.connection() as c:
        await load('utils.db.members').insert_membership(c,org,other,'Executive')
    restricted,_=await add_task(p,org,[dict(task_visibility='executives',assignees=[other,p.user],status='complete')])
    public,_=await add_task(p,org,[dict(assignees=[other])])
    preview=await call(app,p.user,'organizations/member-role-preview',{'org_id':org,'member_user_id':other,'position':'Member'})
    assert preview==(200,{'removed_assignment':[dict(task_id=restricted,task_name='Task',task_status='complete',task_visibility='executives')]})
    assert await call(app,p.user,'organizations/member-role',{'org_id':org,'member_user_id':other,'position':'Member'})==(204,None)
    async with p.pool.connection() as c:
        rows=await load('utils.db.tasks').load_organization_tasks(c,org)
        assert {row['task_id']:row['assignees'] for row in rows}=={restricted:[p.user],public:[other]}
        assert rows[0]['editor']==p.user and await load('utils.db.tasks').count_task_history(c,restricted)==2
    assert await call(app,p.user,'organizations/transfer-leadership',{'org_id':org,'new_leader_user_id':other})==(204,None)
    assert (await call(app,other,'users/delete',{}))[0]==409
    assert await call(app,other,'organizations/transfer-leadership',{'org_id':org,'new_leader_user_id':p.user})==(204,None)
    assert await call(app,p.user,'organizations/member-role',{'org_id':org,'member_user_id':other,'position':'Member'})==(204,None)
    assert await call(app,other,'users/delete',{})==(204,None)
    async with p.pool.connection() as c:
        assert not await load('utils.db.users').check_user(c,other)
        assert await load('utils.db.members').list_user_memberships(c,other)==[]
        row=(await load('utils.db.tasks').load_organization_tasks(c,org,task_ids=[public]))[0]
        assert row['assignees']==[] and row['editor']==other
        assert await (await c.execute('SELECT request_id FROM requests WHERE user_id=%s',(other,))).fetchall()==[]
        assert await load('utils.db.users').load_people(c,[other])==[dict(user_id=other,user_name=None,first_name=None,last_name=None)]
    assert app.state.guards=={}


@pytest.mark.information(9)
async def test_native_account_failure_rolls_back_every_org_but_retains_audit(postgres,monkeypatch):
    p=postgres;orgs=[await create_organization(p),await create_organization(p)];other=await second_user(p)
    async with p.pool.connection() as c:
        for org in orgs:await load('utils.db.members').insert_membership(c,org,other,'Member')
    tasks=[(await add_task(p,org,[dict(assignees=[other])]))[0] for org in orgs]
    app=app_for(p,9);module=load('handlers.users')
    from information_support import patch_dependency
    async def failure(*args):raise RuntimeError('synthetic final delete failure')
    patch_dependency(monkeypatch,module,'delete_user',failure)
    with pytest.raises(RuntimeError):await call(app,other,'users/delete',{})
    async with p.pool.connection() as c:
        assert len(await load('utils.db.members').list_user_memberships(c,other))==2
        for org,task in zip(orgs,tasks):
            row=(await load('utils.db.tasks').load_organization_tasks(c,org,task_ids=[task]))[0]
            assert row['assignees']==[other] and await load('utils.db.tasks').count_task_history(c,task)==1
        assert await (await c.execute("SELECT request_id FROM requests WHERE user_id=%s AND request_api_name='users/delete'",(other,))).fetchone()
    assert app.state.guards=={}


@pytest.mark.information(9)
async def test_native_pending_chat_rechecks_user_after_account_deleted(postgres,monkeypatch):
    import asyncio
    from information_support import patch_dependency
    p=postgres;other=await second_user(p);app=app_for(p,9);chat=load('handlers.chat')
    app.add_api_route('/chat',chat.handle_chat,methods=['POST']);app.state.runners=()
    ready=asyncio.Event();resume=asyncio.Event();original=chat.parse_chat_input
    async def paused(request):
        parsed=await original(request);ready.set();await resume.wait();return parsed
    patch_dependency(monkeypatch,chat,'parse_chat_input',paused)
    async with asyncio.timeout(5),asyncio.TaskGroup() as group:
        pending=group.create_task(call(app,other,'chat',{'prompt':'prepared before deletion'}))
        await ready.wait()
        try:assert await call(app,other,'users/delete',{})==(204,None)
        finally:resume.set()
    status,body=pending.result()
    assert status==422 and set(body)=={'detail'} and app.state.guards=={}
    async with p.pool.connection() as c:
        assert await (await c.execute('SELECT request_id FROM requests WHERE user_id=%s',(other,))).fetchall()==[]


@pytest.mark.information(10)
async def test_native_task_lifecycle_history_visibility_and_failed_actions(postgres):
    p=postgres;org=await create_organization(p);member=await second_user(p);app=app_for(p,10)
    assert await call(app,member,'organizations/add-member',{'org_id':org})==(204,None)
    status,body=await call(app,p.user,'tasks/create',{'org_id':org,'task_name':'  Task  ','assignee_ids':[member]})
    assert status==201;task=body['task_id'];base={'org_id':org,'task_id':task}
    assert await call(app,p.user,'tasks/overview',base|{'overview':'new'})==(204,None)
    assert await call(app,p.user,'tasks/to-dos',base|{'to_dos':['b','a']})==(204,None)
    assert await call(app,p.user,'tasks/due-date',base|{'due_date':'2028-02-29'})==(204,None)
    assert await call(app,p.user,'tasks/status',base|{'status':'complete'})==(204,None)
    assert (await call(app,p.user,'tasks/status',base|{'status':'complete'}))[0]==409
    assert (await call(app,p.user,'tasks/assignees',base|{'add':[member],'remove':[]}))[0]==409
    assert await call(app,p.user,'tasks/visibility',base|{'task_visibility':'executives'})==(204,None)
    assert (await call(app,member,'tasks/history',base))==(422,{'detail':'Requested item is unavailable.'})
    assert await call(app,p.user,'tasks/visibility',base|{'task_visibility':'all'})==(204,None)
    detail=(await call(app,member,'tasks/read',base))[1]
    assert detail['assignees']==[] and detail['history_count']==7 and detail['status']=='complete'
    history=(await call(app,member,'tasks/history',base))[1]['history']
    assert len(history)==7 and all(row['editor']['user_id']==p.user and 'meeting_id' not in row for row in history)
    assert history[0]['task_visibility']=='all' and history[1]['task_visibility']=='executives'
    assert await call(app,p.user,'tasks/assignees',base|{'add':[member,member],'remove':[]})==(204,None)
    assert (await call(app,member,'tasks/list',{'org_id':org,'scope':'mine'}))[1]['completed_tasks'][0]['task_id']==task
    assert await call(app,p.user,'tasks/delete',base)==(204,None)
    assert (await call(app,p.user,'tasks/read',base))[0]==422


@pytest.mark.information(11)
async def test_native_meeting_linked_visibility_diagnostics_and_source_deletion(postgres,tmp_path,monkeypatch):
    import json
    p=postgres;org=await create_organization(p);member=await second_user(p);app=app_for(p,11)
    assert await call(app,member,'organizations/add-member',{'org_id':org})==(204,None)
    meeting=await add_meeting(p,org,transcript_status='ready',summary_status='ready')
    linked,_=await add_task(p,org,[dict(meeting_id=meeting,assignees=[member]),dict(task_name='Latest',assignees=[member],status='complete')])
    unlinked,_=await add_task(p,org,[dict(assignees=[])])
    restricted,_=await add_task(p,org,[dict(meeting_id=meeting,task_visibility='executives',assignees=[])])
    monkeypatch.setenv('SUMMARY_DIRECTORY',str(tmp_path))
    (tmp_path/f'{meeting}.json').write_text(json.dumps(dict(topics=[],decisions=[],people_mentioned=[],not_applied=[
      dict(task_id=unlinked,task_name='unlinked',message='kept'),dict(task_id=restricted,task_name='secret',message='hidden')],error_reason=None)))
    base={'org_id':org,'meeting_id':meeting}
    status,detail=await call(app,member,'meetings/read',base)
    assert status==200 and [r['task_id'] for r in detail['tasks']]==[linked]
    assert detail['tasks'][0]['task_name']=='Latest' and detail['tasks_created_count']==1 and detail['tasks_updated_count']==0
    assert detail['not_applied']==[dict(task_id=unlinked,task_name='unlinked',message='kept')]
    status,preview=await call(app,p.user,'meetings/visibility-preview',base|{'meeting_visibility':'executives'})
    assert status==200 and [r['task_id'] for r in preview['modified_tasks']]==[linked]
    assert preview['modified_tasks'][0]['task_status']=='complete'
    assert await call(app,p.user,'meetings/visibility',base|{'meeting_visibility':'executives','apply_to_linked_tasks':True})==(204,None)
    assert (await call(app,member,'meetings/read',base))[0]==422
    assert await call(app,p.user,'meetings/visibility',base|{'meeting_visibility':'all','apply_to_linked_tasks':True})==(204,None)
    async with p.pool.connection() as c:
        current=(await load('utils.db.tasks').load_organization_tasks(c,org,task_ids=[linked]))[0]
        assert current['assignees']==[] and current['status']=='complete'
        assert await load('utils.db.tasks').count_task_history(c,linked)==4
    assert await call(app,p.user,'meetings/delete',base)==(204,None)
    history=(await call(app,member,'tasks/history',{'org_id':org,'task_id':linked}))[1]['history']
    assert len(history)==4 and all('meeting_id' not in row and 'meeting_title' not in row for row in history)
    assert (tmp_path/f'{meeting}.json').exists()


@pytest.mark.information(12)
async def test_native_registered_application_error_middleware(postgres,monkeypatch):
    p=postgres;main=load('main');monkeypatch.setattr(main.app.state,'pool',p.pool,raising=False)
    monkeypatch.setattr(main.app.state,'guards',{},raising=False)
    assert response(await asgi_call(main.app,b'{',path='/organizations/list'))[0]==400
    assert response(await asgi_call(main.app,{'user_id':-1,'args':{}},path='/organizations/list'))[0]==422
    from information_support import patch_dependency
    async def failed(*args):raise RuntimeError('synthetic backend failure')
    patch_dependency(monkeypatch,load('handlers.organizations'),'list_user_organizations',failed)
    status,body=response(await asgi_call(main.app,{'user_id':p.user,'args':{}},path='/organizations/list'))
    assert status==500 and body=={'detail':'Internal server error.'}


@pytest.mark.information(4)
async def test_native_require_helpers_reject_wrong_org_and_snapshotless_task(postgres):
    from fastapi import HTTPException
    p=postgres;org=await create_organization(p);other_org=await create_organization(p)
    task,_=await add_task(p,other_org,[dict(task_visibility='executives')])
    meeting_id=await add_meeting(p,other_org,meeting_visibility='executives')
    access=load('utils.information.access')
    async with p.pool.connection() as c:
        empty=await load('utils.db.tasks').insert_task(c,org)
        for name,args in [('require_task',(org,task)),('require_task',(org,empty)),('require_task',(org,-1)),
                          ('require_meeting',(org,meeting_id)),('require_meeting',(org,-1))]:
            with pytest.raises(HTTPException) as caught:await getattr(access,name)(c,*args)
            assert caught.value.status_code==422 and caught.value.detail=='Requested item is unavailable.'
        assert (await access.require_task(c,other_org,task))['task_visibility']=='executives'
        assert (await access.require_meeting(c,other_org,meeting_id))['meeting_visibility']=='executives'


@pytest.mark.information(9)
@pytest.mark.parametrize('leave',[False,True])
async def test_native_remove_and_leave_cleanup_both_visibility_groups(postgres,leave):
    p=postgres;org=await create_organization(p);other=await second_user(p);app=app_for(p,9)
    assert await call(app,other,'organizations/add-member',{'org_id':org})==(204,None)
    assert (await call(app,other,'organizations/add-member',{'org_id':org}))[0]==409
    tasks=[(await add_task(p,org,[dict(task_visibility=visibility,status='complete',assignees=[other,p.user])]))[0]
           for visibility in ['all','executives']]
    route='organizations/leave' if leave else 'organizations/remove-member'
    args={'org_id':org} if leave else {'org_id':org,'member_user_id':other}
    actor=other if leave else p.user
    assert await call(app,actor,route,args)==(204,None)
    async with p.pool.connection() as c:
        assert await load('utils.db.members').list_user_memberships(c,other)==[]
        assert await load('utils.db.users').check_user(c,other)
        rows=await load('utils.db.tasks').load_organization_tasks(c,org)
        assert [row['task_id'] for row in rows]==tasks
        assert all(row['assignees']==[p.user] and row['editor']==actor and row['status']=='complete' for row in rows)
        assert [await load('utils.db.tasks').count_task_history(c,task) for task in tasks]==[2,2]


@pytest.mark.information(10)
async def test_native_task_creation_failure_leaves_no_ownership_row(postgres,monkeypatch):
    from information_support import patch_dependency
    p=postgres;org=await create_organization(p);app=app_for(p,10)
    async def failure(*args):raise RuntimeError('synthetic first snapshot failure')
    patch_dependency(monkeypatch,load('handlers.tasks'),'insert_snapshot',failure)
    with pytest.raises(RuntimeError):await call(app,p.user,'tasks/create',{'org_id':org,'task_name':'Task'})
    async with p.pool.connection() as c:
        assert await (await c.execute('SELECT task_id FROM tasks WHERE org_id=%s',(org,))).fetchall()==[]
        assert await (await c.execute("SELECT request_id FROM requests WHERE user_id=%s AND request_api_name='tasks/create'",(p.user,))).fetchone()


@pytest.mark.information(11)
async def test_native_linked_visibility_failure_rolls_back_prior_snapshots(postgres,monkeypatch):
    from information_support import patch_dependency
    p=postgres;org=await create_organization(p);app=app_for(p,11);meeting=await add_meeting(p,org)
    task_ids=[(await add_task(p,org,[dict(meeting_id=meeting,assignees=[])]))[0] for _ in range(2)]
    original=load('utils.db.tasks').insert_snapshot;count=0
    async def second_fails(*args):
        nonlocal count
        count+=1
        if count==2:raise RuntimeError('synthetic later snapshot failure')
        return await original(*args)
    patch_dependency(monkeypatch,load('handlers.meetings'),'insert_snapshot',second_fails)
    with pytest.raises(RuntimeError):
        await call(app,p.user,'meetings/visibility',dict(org_id=org,meeting_id=meeting,meeting_visibility='executives',apply_to_linked_tasks=True))
    assert count==2
    async with p.pool.connection() as c:
        assert (await load('utils.db.meetings').load_organization_meetings(c,org,meeting))[0]['meeting_visibility']=='all'
        rows=await load('utils.db.tasks').load_organization_tasks(c,org)
        assert [row['task_id'] for row in rows]==task_ids and all(row['task_visibility']=='all' for row in rows)
        assert [await load('utils.db.tasks').count_task_history(c,task) for task in task_ids]==[1,1]
