from copy import deepcopy
from datetime import date, timedelta

import pytest
from fastapi import HTTPException

from information_support import Endpoint, FIELDS, TASK_KEYS, api, changing, person, snapshot

pytestmark=pytest.mark.information(10)


@pytest.mark.parametrize('role',['Member','Executive','Leader'])
@pytest.mark.parametrize('scope',['all','mine'])
async def test_task_list_group_visibility_and_due_order(role,scope,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/list'));endpoint.positions[7]=role
    rows=[snapshot(task_id=i,status=status,due_date=due,task_visibility=visibility) for i,status,due,visibility in
      [(25,'incomplete',None,'all'),(23,'incomplete',date(2026,12,2),'all'),(22,'incomplete',date(2026,12,1),'all'),
       (21,'incomplete',date(2026,12,1),'all'),(26,'complete',None,'all'),(29,'complete',date(2026,12,1),'all'),
       (28,'complete',date(2026,12,2),'all'),(27,'complete',date(2026,12,2),'all'),(30,'complete',None,'executives')]]
    endpoint.overrides['load_organization_tasks']=rows[:-1] if role=='Member' else rows
    status,body=await endpoint.invoke({'org_id':11,'scope':scope})
    assert status==200 and set(body)=={'completed_tasks','incompleted_tasks'}
    assert [row['task_id'] for row in body['incompleted_tasks']]==[21,22,23,25]
    assert [row['task_id'] for row in body['completed_tasks']]==[27,28,29,26]+([] if role=='Member' else [30])
    assert all(set(row)==TASK_KEYS for group in body.values() for row in group)
    call=next(call for call in endpoint.calls if call[0]=='load_organization_tasks')
    assert call[2].get('assignee_id')==(7 if scope=='mine' else None)
    assert call[2].get('task_visibility')==('all' if role=='Member' else None)
    assert endpoint.named('load_users')==[(endpoint.db,[7,8])]


@pytest.mark.parametrize('route,field,value',[
 ('tasks/list','scope','other'),('tasks/create','task_visibility','other'),('tasks/visibility','task_visibility','other'),
 ('tasks/status','status','completed'),('tasks/create','task_name','   '),
 ('tasks/create','overview',None),('tasks/create','due_date','2026-02-30'),
 ('tasks/create','due_date',True),('tasks/create','due_date','20261120'),('tasks/create','to_dos',[1]),
 ('tasks/create','assignee_ids',[True]),('tasks/create','assignee_ids',[2**31]),
 ('tasks/create','task_visibility',None)])
async def test_task_endpoint_value_validation(route,field,value,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));args=deepcopy(endpoint.api[5]);args[field]=value
    status,body=await endpoint.invoke(args)
    assert status==422 and set(body)=={'detail'} and endpoint.names()==['validate_api_request']


@pytest.mark.parametrize('defaults',[False,True])
async def test_create_task_initial_snapshot_and_response(defaults,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/create'))
    args={'org_id':11,'task_name':'  Keep CASE  '}
    if not defaults:args|={'task_visibility':'executives','overview':'text','due_date':'2026-12-01','to_dos':['b','a'],'assignee_ids':[8,8,7]}
    assert await endpoint.invoke(args)==(201,{'task_id':21})
    inserted=endpoint.named('insert_task');assert len(inserted)==1
    connection,org_id,by_meeting,editor,row=inserted[0]
    assert connection is endpoint.db and (org_id,by_meeting,editor)==(11,False,7)
    assert row==dict(task_name='Keep CASE',status='incomplete',task_visibility='all' if defaults else 'executives',
                    overview='' if defaults else 'text',due_date=None if defaults else date(2026,12,1),
                    to_dos=[] if defaults else ['b','a'],assignees=[] if defaults else [8,7])
    assert endpoint.names().index('validate_assignees')<endpoint.names().index('insert_task')
    assert not endpoint.named('insert_manual_snapshot')


@pytest.mark.parametrize('route',['tasks/read','tasks/history'])
@pytest.mark.parametrize('role',['Member','Executive','Leader'])
@pytest.mark.parametrize('visibility',['all','executives'])
async def test_task_read_and_history_latest_visibility(route,role,visibility,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.positions[7]=role
    endpoint.overrides['load_task_detail']=snapshot(task_visibility=visibility)
    status,body=await endpoint.invoke()
    denied=role=='Member' and visibility=='executives'
    assert status==(422 if denied else 200)
    if denied:
        assert body=={'detail':'Requested item is unavailable.'}
        assert not endpoint.named('load_one_task_full_history') and not endpoint.named('load_users')
    elif route=='tasks/read':
        assert set(body)==TASK_KEYS|{'overview','to_dos','history_count'}
        assert body['history_count']==3 and body['assignees']==[person(7),person(8)]
        assert endpoint.named('load_users')==[(endpoint.db,[7,8])]


@pytest.mark.parametrize('route',['tasks/read','tasks/history','tasks/delete','tasks/visibility','tasks/assignees'])
async def test_unavailable_task_propagates_without_writes(route,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.errors['load_task_detail']=HTTPException(422,'Requested item is unavailable.')
    assert await endpoint.invoke()==(422,{'detail':'Requested item is unavailable.'})
    assert not endpoint.named('insert_manual_snapshot') and not endpoint.named('delete_task')


@pytest.mark.parametrize('role',['Member','Executive','Leader'])
async def test_history_full_snapshots_source_access_and_editor_fallback(role,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/history'));endpoint.positions[7]=role
    rows=[snapshot(task_history_id=history,task_visibility=visibility,meeting_id=source,editor=editor,
                   meeting_visibility=meeting_visibility,
                   meeting_title='Source' if org else None,task_history_ts=snapshot()['task_history_ts']+timedelta(days=105-history))
      for history,visibility,source,editor,org,meeting_visibility in
      [(105,'executives',31,None,11,'all'),(104,'all',32,None,11,'executives'),
       (103,'all',33,None,None,None),(102,'all',34,None,11,'all'),(101,'all',None,99,None,None)]]
    endpoint.overrides['load_one_task_full_history']=rows
    endpoint.overrides['load_task_detail']=snapshot(task_history_id=105)
    def identities(connection,ids):
        return [person(i) if i!=99 else dict(user_id=99,user_name=None,first_name=None,last_name=None) for i in ids]
    endpoint.overrides['load_users']=identities
    status,body=await endpoint.invoke();assert status==200 and set(body)=={'task_id','task_name','org_id','org_name','history'}
    assert [row['task_history_id'] for row in body['history']]==[105,104,103,102,101]
    for raw,entry in zip(rows,body['history']):
        assert entry['task_history_ts']==raw['task_history_ts'].isoformat().replace('+00:00','Z') or entry['task_history_ts']==raw['task_history_ts'].isoformat()
        allowed=raw['meeting_visibility'] is not None and (raw['meeting_visibility']=='all' or role!='Member')
        assert ('meeting_id' in entry)==allowed and ('meeting_title' in entry)==allowed
        assert set(entry)=={'task_history_id','task_history_ts','task_name','task_visibility','status','overview','due_date','to_dos','editor','assignees','snapshot_status'}|({'meeting_id','meeting_title'} if allowed else set())
    assert body['history'][-1]['editor']==dict(user_id=99,user_name=None,first_name=None,last_name=None)
    assert body['history'][0]['editor'] is None
    assert endpoint.named('load_users')==[(endpoint.db,[7,8,99])]


async def test_empty_task_history_returns_no_entries(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/history'))
    assert await endpoint.invoke()==(200,dict(task_id=21,task_name='Task',org_id=11,org_name='club',history=[]))
    assert endpoint.named('load_users')==[(endpoint.db,[])]


@pytest.mark.parametrize('route,field,value,parsed',[
 ('tasks/overview','overview','', ''),('tasks/to-dos','to_dos',[],[]),
 ('tasks/to-dos','to_dos',['two','one'],['two','one']),('tasks/due-date','due_date',None,None),
 ('tasks/due-date','due_date','2028-02-29',date(2028,2,29)),
 ('tasks/status','status','complete','complete'),('tasks/status','status','incomplete','incomplete')])
async def test_four_field_handlers_delegate_and_insert_once(route,field,value,parsed,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));row=changing(snapshot(status='complete'))|{'task_id':21,field:parsed}
    endpoint.overrides['change_task_field']=row
    assert await endpoint.invoke({'org_id':11,'task_id':21,field:value})==(204,None)
    assert endpoint.named('change_task_field')==[(snapshot(),field,parsed)]
    assert endpoint.named('insert_manual_snapshot')==[(endpoint.db, row['task_id'], 7, row)]


@pytest.mark.parametrize('route',['tasks/overview','tasks/to-dos','tasks/due-date','tasks/status'])
@pytest.mark.parametrize('status',[409,422])
async def test_field_helper_conflict_has_only_message_and_no_current_task(route,status,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.errors['change_task_field']=HTTPException(status,'Unchanged or unavailable.')
    assert await endpoint.invoke()==(status,{'detail':'Unchanged or unavailable.'})
    assert not endpoint.named('insert_manual_snapshot')


@pytest.mark.parametrize('current,intended,removed',[('all','executives',[8]),('executives','all',[])])
async def test_task_visibility_is_one_combined_snapshot(current,intended,removed,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/visibility'));old=snapshot(task_visibility=current,status='complete')
    endpoint.overrides['load_task_detail']=old;endpoint.overrides['visibility_effects']=removed
    assert await endpoint.invoke({'org_id':11,'task_id':21,'task_visibility':intended})==(204,None)
    assert endpoint.named('visibility_effects')==[(endpoint.db,11,[7,8],current,intended)]
    assert endpoint.named('insert_manual_snapshot')==[(endpoint.db, old['task_id'], 7, (changing(old)|{
      'task_visibility':intended,'assignees':[i for i in old['assignees'] if i not in removed]} | {'task_id': 21}))]
    assert old['assignees']==[7,8]


async def test_task_visibility_unchanged_does_not_insert(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/visibility'));endpoint.errors['visibility_effects']=HTTPException(409,'Task visibility is unchanged.')
    assert await endpoint.invoke()==(409,{'detail':'Task visibility is unchanged.'})
    assert not endpoint.named('insert_manual_snapshot')


@pytest.mark.parametrize('add,remove,status',[([],[],422),([8],[8],422),([8],[],409),([],[9],409),([8,9],[42],409)])
async def test_assignee_conflicts_are_atomic(add,remove,status,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/assignees'))
    actual,body=await endpoint.invoke({'org_id':11,'task_id':21,'add':add,'remove':remove})
    assert actual==status and set(body)=={'detail'}
    if add==[8,9]:
        addition=await endpoint.invoke({'org_id':11,'task_id':21,'add':[8],'remove':[]})
        removal=await endpoint.invoke({'org_id':11,'task_id':21,'add':[],'remove':[42]})
        assert body==addition[1] and addition[1]!=removal[1]
    assert not endpoint.named('insert_manual_snapshot') and not endpoint.named('validate_assignees')
    if status==422:assert not endpoint.db.events


async def test_assignee_add_remove_dedup_and_complete_snapshot(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/assignees'));old=snapshot(status='complete');endpoint.overrides['load_task_detail']=old
    assert await endpoint.invoke({'org_id':11,'task_id':21,'add':[9,9,10],'remove':[8,8]})==(204,None)
    assert endpoint.named('validate_assignees')==[(endpoint.db,11,[9,10],'all')]
    args=endpoint.named('insert_manual_snapshot')[0]
    assert args[:3]==(endpoint.db,21,7) and set(args[3])==set(FIELDS)|{'task_id'}
    assert {key:value for key,value in args[3].items() if key not in ('assignees','task_id')}=={key:value for key,value in changing(old).items() if key!='assignees'}
    assert set(args[3]['assignees'])=={7,9,10} and len(args[3]['assignees'])==3 and old['assignees']==[7,8]


@pytest.mark.parametrize('failure',['validate_assignees','insert_task','delete_task'])
async def test_task_action_failure_rolls_back(failure,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/delete' if failure=='delete_task' else 'tasks/create'))
    endpoint.errors[failure]=RuntimeError('synthetic failure')
    with pytest.raises(RuntimeError):await endpoint.invoke()
    assert endpoint.db.released and 'rollback' in endpoint.db.events
    if failure=='validate_assignees':assert not endpoint.named('insert_task')


async def test_task_detail_preserves_database_person_order(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/read'))
    ordered=[person(8)|{'first_name':'a'},person(7)|{'first_name':'z'}]
    endpoint.overrides['load_users']=ordered
    assert (await endpoint.invoke())[1]['assignees']==ordered


@pytest.mark.parametrize('route', ['tasks/list', 'tasks/history'])
async def test_batched_people_preserve_order_missing_names_and_per_task_membership(route, monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route))
    missing=dict(user_id=99,user_name=None,first_name=None,last_name=None)
    ordered=[person(8),person(7),missing]
    rows=[snapshot(task_id=21,task_history_id=102,assignees=[99,7,7],editor=8,
                   meeting_visibility=None),
          snapshot(task_id=22,task_history_id=101,assignees=[8],editor=None,
                   meeting_visibility=None)]
    endpoint.overrides['load_organization_tasks' if route=='tasks/list' else 'load_one_task_full_history']=rows
    endpoint.overrides['load_users']=ordered
    status,body=await endpoint.invoke()
    assert status==200
    entries=body['incompleted_tasks'] if route=='tasks/list' else body['history']
    assert [entry['assignees'] for entry in entries]==[[person(7),missing],[person(8)]]
    if route=='tasks/history':
        assert entries[0]['editor']==person(8) and entries[1]['editor'] is None
    assert endpoint.named('load_users')==[(endpoint.db,[7,8,99])]


@pytest.mark.parametrize('route', ['tasks/list', 'tasks/history'])
async def test_empty_identity_sets_return_empty_people(route, monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route))
    row=snapshot(assignees=[],editor=None,meeting_visibility=None)
    endpoint.overrides['load_organization_tasks' if route=='tasks/list' else 'load_one_task_full_history']=[row]
    assert (await endpoint.invoke())[0]==200
    assert endpoint.named('load_users')==[(endpoint.db,[])]


@pytest.mark.parametrize('add,remove',[([9],[]),([],[8])])
async def test_assignee_single_direction_updates(add,remove,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/assignees'))
    assert await endpoint.invoke({'org_id':11,'task_id':21,'add':add,'remove':remove})==(204,None)
    row=endpoint.named('insert_manual_snapshot')[0][3]
    assert set(row['assignees'])==(set([7,8])-set(remove))|set(add)


async def test_invalid_assignee_addition_rejects_entire_edit(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('tasks/assignees'))
    endpoint.errors['validate_assignees']=HTTPException(422,'Assignee is not a member of this organization.')
    assert await endpoint.invoke()==(422,{'detail':'Assignee is not a member of this organization.'})
    assert not endpoint.named('insert_manual_snapshot')
