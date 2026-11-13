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


@pytest.mark.zoom(17)
@pytest.mark.parametrize('role',['Member','Executive','Leader'])
@pytest.mark.parametrize('visibility',['all','executives'])
async def test_meeting_detail_access(role,visibility,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/read'));endpoint.positions[7]=role
    endpoint.overrides['load_meeting_detail']=meeting(meeting_visibility=visibility)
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
    endpoint=Endpoint(monkeypatch,api(route));endpoint.errors['load_meeting_detail' if route in ('meetings/read','meetings/visibility-preview') else 'load_meeting_row']=HTTPException(422,'Requested item is unavailable.')
    assert await endpoint.invoke()==(422,{'detail':'Requested item is unavailable.'})
    assert not endpoint.named('insert_manual_snapshot') and not endpoint.named('delete_meeting') and not endpoint.named('set_meeting_visibility')


@pytest.mark.zoom(17)
async def test_meeting_detail_latest_tasks_counts_and_stored_visibility_skips(monkeypatch):
    from summary_support import skipped
    endpoint=Endpoint(monkeypatch,api('meetings/read'));endpoint.positions[7]='Member'
    rows=[snapshot(task_id=21,status='complete',task_history_id=110,assignees=[person(8)]),
          snapshot(task_id=22,task_history_id=111,assignees=[]),
          snapshot(task_id=23,task_visibility='executives',assignees=[])]
    entries=[skipped(task_name='Skipped')]
    endpoint.overrides['load_meeting_summary']=dict(topics=[],decisions=['decision'],
                                                   people_mentioned=[person(9)],not_applied=entries)
    endpoint.overrides['load_meeting_related_tasks']=[row | {'created_by_meeting':row['task_id']!=22} for row in rows]
    status,body=await endpoint.invoke();assert status==200
    assert [task['task_id'] for task in body['tasks']]==[21,22]
    assert body['tasks'][0]['task_history_id']==110 and body['tasks'][0]['status']=='complete'
    assert body['tasks'][0]['assignees']==[person(8)] and body['tasks'][1]['assignees']==[]
    assert all(set(task)=={'task_id','task_history_id','task_name','status','due_date','assignees'} for task in body['tasks'])
    assert body['tasks_created_count']==body['tasks_updated_count']==1
    assert body['not_applied']==entries and body['people_mentioned']==[person(9)]
    assert 'error_reason' not in body
    assert not endpoint.named('load_users') and not endpoint.named('filter_not_applied')
    assert not endpoint.named('load_organization_tasks')
    assert endpoint.named('load_meeting_related_tasks')==[(endpoint.db,31)]
    assert len(endpoint.named('list_organization_members'))==1


@pytest.mark.parametrize('empty',[False,True])
async def test_meeting_visibility_preview_skips_matching_and_includes_completed(empty,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility-preview'))
    endpoint.overrides['load_organization_tasks']=[] if empty else [snapshot(status='complete'),snapshot(task_id=22,task_visibility='executives')]
    endpoint.overrides['visibility_effects']=[8]
    status,body=await endpoint.invoke();assert status==200
    expected=[] if empty else [dict(task_id=21,task_name='Task',task_status='complete',task_visibility='executives',removed_assignees=[person(8)])]
    assert body=={'modified_tasks':expected}
    assert len(endpoint.named('visibility_effects'))==(0 if empty else 1)
    assert not {'insert_manual_snapshot','set_meeting_visibility','lock_organization'} & set(endpoint.names())


@pytest.mark.parametrize('meeting_changed',[False,True])
@pytest.mark.parametrize('apply',[False,True])
@pytest.mark.parametrize('task_changed',[False,True])
async def test_meeting_visibility_change_matrix(meeting_changed,apply,task_changed,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('meetings/visibility'))
    endpoint.overrides['load_meeting_row']=meeting(meeting_visibility='all' if meeting_changed else 'executives')
    old=snapshot(status='complete',task_visibility='all' if task_changed else 'executives')
    endpoint.overrides['load_organization_tasks']=[old];endpoint.overrides['load_task_detail']=old
    endpoint.overrides['visibility_effects']=[8]
    before=deepcopy(old)
    status,body=await endpoint.invoke({'org_id':11,'meeting_id':31,'meeting_visibility':'executives','apply_to_linked_tasks':apply})
    expected=204 if meeting_changed or (apply and task_changed) else 409
    assert status==expected and (body is None if expected==204 else set(body)=={'detail'})
    assert bool(endpoint.named('set_meeting_visibility'))==meeting_changed
    assert bool(endpoint.named('load_organization_tasks'))==apply
    assert len(endpoint.named('visibility_effects'))==int(apply and task_changed)
    assert len(endpoint.named('insert_manual_snapshot'))==int(apply and task_changed)
    if apply and task_changed:
        assert endpoint.named('insert_manual_snapshot')==[(endpoint.db, old['task_id'], 7, (changing(old)|{'task_visibility':'executives','assignees':[7]} | {'task_id': 21}))]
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
    assert status==422 and endpoint.names()==['validate_api_request']


@pytest.mark.parametrize('failure',['insert_manual_snapshot','set_meeting_visibility','delete_meeting'])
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


@pytest.mark.parametrize('route', ['meetings/visibility-preview', 'meetings/visibility'])
async def test_reopening_meeting_visibility_also_reopens_restricted_tasks(route, monkeypatch):
    endpoint = Endpoint(monkeypatch, api(route))
    endpoint.overrides['load_meeting_row'] = meeting(meeting_visibility='executives')
    old = snapshot(task_visibility='executives')
    endpoint.overrides['load_organization_tasks'] = [old]
    endpoint.overrides['load_task_detail'] = old
    endpoint.overrides['visibility_effects'] = []
    status, body = await endpoint.invoke(dict(org_id=11, meeting_id=31, meeting_visibility='all',
                                            apply_to_linked_tasks=True))
    if route == 'meetings/visibility-preview':
        assert status == 200
        assert body['modified_tasks'] == [dict(task_id=21, task_name='Task', task_status='incomplete',
                                             task_visibility='all', removed_assignees=[])]
    else:
        assert status == 204
        assert endpoint.named('insert_manual_snapshot') == [(endpoint.db, old['task_id'], 7, (changing(old) | dict(task_visibility='all') | {'task_id': 21}))]
    assert endpoint.named('visibility_effects') == [(endpoint.db, 11, [7, 8], 'executives', 'all')]
