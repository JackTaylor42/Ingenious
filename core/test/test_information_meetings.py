from copy import deepcopy

import pytest
from fastapi import HTTPException

from information_support import Endpoint, MEETING_KEYS, SUMMARY_KEYS, api, changing, meeting, person, snapshot

pytestmark=pytest.mark.information(11)


@pytest.mark.parametrize('role',['Member','Executive','Leader'])
async def test_meeting_list_projection_visibility_statuses_and_registrant(role,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/list'));endpoint.positions[7]=role
    deleted=dict(user_id=99,user_name=None,first_name=None,last_name=None)
    endpoint.overrides['load_organization_meetings']=[meeting(meeting_id=32,transcript_status='error',summary_status='ready',registered_by=deleted),
      meeting(meeting_visibility='executives',has_happened=True,actual_time=meeting()['scheduled_time'])]
    status,body=await endpoint.invoke();assert status==200 and set(body)=={'meetings'}
    assert [row['meeting_id'] for row in body['meetings']]==([32] if role=='Member' else [32,31])
    assert all(set(row)==MEETING_KEYS for row in body['meetings'])
    assert body['meetings'][0]['registered_by']==deleted
    assert body['meetings'][0]['transcript_status']=='error' and body['meetings'][0]['summary_status']=='ready'
    assert body['meetings'][0]['has_happened'] is False


@pytest.mark.parametrize('role',['Member','Executive','Leader'])
@pytest.mark.parametrize('visibility',['all','executives'])
async def test_meeting_detail_access(role,visibility,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/read'));endpoint.positions[7]=role
    endpoint.overrides['require_meeting']=meeting(meeting_visibility=visibility)
    status,body=await endpoint.invoke()
    denied=role=='Member' and visibility=='executives'
    assert status==(422 if denied else 200)
    if denied:
        assert body=={'detail':'Requested item is unavailable.'}
        assert not endpoint.named('load_meeting_summary') and not endpoint.named('load_organization_tasks')
    else:
        assert set(body)==MEETING_KEYS|set(SUMMARY_KEYS)|{'meeting_zoom_number','meeting_zoom_link','tasks','tasks_created_count','tasks_updated_count'}
        assert body['tasks']==[] and body['tasks_created_count']==body['tasks_updated_count']==0
        assert all(body[key] is None for key in SUMMARY_KEYS)


@pytest.mark.parametrize('route',['meetings/read','meetings/visibility-preview','meetings/visibility','meetings/delete'])
async def test_unavailable_meeting_has_same_422(route,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.errors['require_meeting']=HTTPException(422,'Requested item is unavailable.')
    assert await endpoint.invoke()==(422,{'detail':'Requested item is unavailable.'})
    assert not endpoint.named('insert_snapshot') and not endpoint.named('delete_meeting') and not endpoint.named('set_meeting_visibility')


async def test_meeting_detail_latest_tasks_counts_and_unlinked_diagnostics(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/read'));endpoint.positions[7]='Member'
    rows=[snapshot(task_id=21,status='complete',task_history_id=110),snapshot(task_id=22,task_history_id=111),
          snapshot(task_id=23,task_visibility='executives')]
    diagnostic={'task_id':24,'task_name':'unlinked','message':'kept'}
    entries=[diagnostic,{'task_id':23,'task_name':'restricted','message':'hidden'},
             {'task_id':None,'task_name':None,'message':'omitted'}]
    endpoint.overrides['load_meeting_summary']=dict(topics=[],decisions=['decision'],people_mentioned=[],error_reason=None,not_applied=entries)
    def tasks(connection,org_id,**filters):
        if filters.get('meeting_id')==31:return rows
        ids=filters.get('task_ids');assert ids is not None and 24 in ids
        return [row for row in [snapshot(task_id=24),rows[2]] if row['task_id'] in ids]
    endpoint.overrides['load_organization_tasks']=tasks
    endpoint.overrides['load_meeting_outcomes']=[dict(task_id=i,earliest_task_history_id=first,meeting_task_history_id=source)
      for i,first,source in [(21,1,1),(22,2,3),(23,4,4)]]
    endpoint.overrides['filter_not_applied']=[diagnostic,entries[2]]
    status,body=await endpoint.invoke();assert status==200
    assert [task['task_id'] for task in body['tasks']]==[21,22]
    assert body['tasks'][0]['task_history_id']==110 and body['tasks'][0]['status']=='complete'
    assert all(set(task)=={'task_id','task_history_id','task_name','status','due_date','assignees'} for task in body['tasks'])
    assert body['tasks_created_count']==body['tasks_updated_count']==1
    filtered=endpoint.named('filter_not_applied')[0]
    assert filtered[0]==entries and 24 in filtered[1] and 23 not in filtered[1]
    assert body['not_applied']==[diagnostic,entries[2]] and body['topics']==[]
    assert len(endpoint.named('load_people'))==2
    assert len(endpoint.named('list_member_positions'))==1


@pytest.mark.parametrize('empty',[False,True])
async def test_meeting_visibility_preview_skips_matching_and_includes_completed(empty,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility-preview'))
    endpoint.overrides['load_organization_tasks']=[] if empty else [snapshot(status='complete'),snapshot(task_id=22,task_visibility='executives')]
    endpoint.overrides['visibility_effects']=[8]
    status,body=await endpoint.invoke();assert status==200
    expected=[] if empty else [dict(task_id=21,task_name='Task',task_status='complete',task_visibility='executives',removed_assignees=[person(8)])]
    assert body=={'modified_tasks':expected}
    assert len(endpoint.named('visibility_effects'))==(0 if empty else 1)
    assert not {'insert_snapshot','set_meeting_visibility','lock_organization'} & set(endpoint.names())


@pytest.mark.parametrize('meeting_changed',[False,True])
@pytest.mark.parametrize('apply',[False,True])
@pytest.mark.parametrize('task_changed',[False,True])
async def test_meeting_visibility_change_matrix(meeting_changed,apply,task_changed,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility'))
    endpoint.overrides['require_meeting']=meeting(meeting_visibility='all' if meeting_changed else 'executives')
    old=snapshot(status='complete',task_visibility='all' if task_changed else 'executives')
    endpoint.overrides['load_organization_tasks']=[old];endpoint.overrides['visibility_effects']=[8]
    before=deepcopy(old)
    status,body=await endpoint.invoke({'org_id':11,'meeting_id':31,'meeting_visibility':'executives','apply_to_linked_tasks':apply})
    expected=204 if meeting_changed or (apply and task_changed) else 409
    assert status==expected and (body is None if expected==204 else set(body)=={'detail'})
    assert bool(endpoint.named('set_meeting_visibility'))==meeting_changed
    assert bool(endpoint.named('load_organization_tasks'))==apply
    assert len(endpoint.named('visibility_effects'))==int(apply and task_changed)
    assert len(endpoint.named('insert_snapshot'))==int(apply and task_changed)
    if apply and task_changed:
        assert endpoint.named('insert_snapshot')==[(endpoint.db,21,7,changing(old)|{'task_visibility':'executives','assignees':[7]})]
    assert old==before


async def test_meeting_visibility_default_does_not_touch_tasks(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility'))
    assert await endpoint.invoke()==(204,None)
    assert not endpoint.named('load_organization_tasks') and not endpoint.named('visibility_effects')


@pytest.mark.parametrize('route,key,bad',[
 ('meetings/visibility','apply_to_linked_tasks',1),('meetings/visibility','apply_to_linked_tasks','true'),
 ('meetings/visibility','apply_to_linked_tasks',None),('meetings/visibility','meeting_visibility','other'),
 ('meetings/visibility-preview','meeting_visibility','other')])
async def test_meeting_values_are_validated_before_action(route,key,bad,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));args=deepcopy(endpoint.api[5]);args[key]=bad
    status,_=await endpoint.invoke(args)
    assert status==422 and endpoint.names()==['parse_api_request']


@pytest.mark.parametrize('failure',['insert_snapshot','set_meeting_visibility','delete_meeting'])
async def test_meeting_write_failure_rolls_back(failure,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/delete' if failure=='delete_meeting' else 'meetings/visibility'))
    endpoint.overrides['load_organization_tasks']=[snapshot()];endpoint.errors[failure]=RuntimeError('synthetic failure')
    args=deepcopy(endpoint.api[5])
    if failure!='delete_meeting':args['apply_to_linked_tasks']=True
    with pytest.raises(RuntimeError):await endpoint.invoke(args)
    assert endpoint.db.released and 'rollback' in endpoint.db.events


async def test_meeting_preview_all_linked_tasks_already_match(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility-preview'))
    endpoint.overrides['load_organization_tasks']=[snapshot(task_visibility='executives')]
    assert await endpoint.invoke()==(200,{'modified_tasks':[]})
    assert not endpoint.named('visibility_effects')
