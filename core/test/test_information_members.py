import pytest

from information_support import Endpoint, api, snapshot

pytestmark=pytest.mark.information(9)


@pytest.mark.parametrize('exists,count,status,message',[
 (False,1,422,'Organization does not exist'),(True,0,409,'Already a member of this organization'),(True,1,204,None)])
async def test_join_is_self_only_member_and_never_overwrites(exists,count,status,message,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/add-member'));endpoint.positions={}
    if not exists:endpoint.overrides['get_organization']=None
    endpoint.overrides['insert_member']=count
    actual,body=await endpoint.invoke()
    assert actual==status and body==({'detail':message} if message else None)
    if exists:assert endpoint.named('insert_member')==[(endpoint.db,11,7)]
    else:assert not endpoint.named('insert_member')


@pytest.mark.parametrize('route',['organizations/member-role','organizations/member-role-preview'])
@pytest.mark.parametrize('target,requested,status',[(None,'Member',422),('Leader','Member',422),('Member','Member',409),
 ('Executive','Executive',409),('Member','Executive',None),('Executive','Member',None)])
async def test_role_target_matrix(route,target,requested,status,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route))
    if target is None:endpoint.positions.pop(8)
    elif target!='Leader':endpoint.positions[8]=target
    target_id=7 if target=='Leader' else 8
    actual,body=await endpoint.invoke({'org_id':11,'member_user_id':target_id,'position':requested})
    assert actual==(status or endpoint.api[4])
    if status:
        assert set(body)=={'detail'} and not endpoint.named('update_member_role') and not endpoint.named('insert_manual_snapshot')
    else:
        lookups=endpoint.named('list_organization_members')
        assert [lookup[2] for lookup in lookups]==[[7],[8]]
        if requested=='Executive':
            if route.endswith('preview'):assert body=={'removed_assignment':[]}
            assert not endpoint.named('remove_user_assignments') and not endpoint.named('load_organization_tasks')


@pytest.mark.parametrize('route',['organizations/member-role','organizations/member-role-preview'])
@pytest.mark.parametrize('position',['Leader','member','executive','other'])
async def test_role_enum_and_self_target(route,position,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route))
    status,_=await endpoint.invoke({'org_id':11,'member_user_id':8,'position':position})
    assert status==422 and endpoint.names()==['validate_api_request']
    status,_=await endpoint.invoke({'org_id':11,'member_user_id':7,'position':'Member'})
    assert status==422 and not endpoint.named('update_member_role')


async def test_demotion_prepares_restricted_changes_before_role_update(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/member-role'))
    changes=[snapshot(status='complete',assignees=[7]),
             snapshot(task_id=22,assignees=[])]
    endpoint.overrides['remove_user_assignments']=changes
    assert await endpoint.invoke()==(204,None)
    assert endpoint.named('remove_user_assignments')==[(endpoint.db,11,8,'executives')]
    assert endpoint.named('insert_manual_snapshot')==[(endpoint.db, c['task_id'], 7, c) for c in changes]
    assert endpoint.names().index('insert_manual_snapshot')<endpoint.names().index('update_member_role')
    assert endpoint.named('update_member_role')==[(endpoint.db,11,8,'Member')]


async def test_demotion_preview_includes_completed_latest_tasks_and_status(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/member-role-preview'))
    endpoint.overrides['load_organization_tasks']=[snapshot(status='complete',task_visibility='executives')]
    status,body=await endpoint.invoke()
    assert status==200 and body=={'removed_assignment':[{'task_id':21,'task_name':'Task','task_status':'complete','task_visibility':'executives'}]}
    call=next(call for call in endpoint.calls if call[0]=='load_organization_tasks')
    assert call[2].get('assignee_id')==8 and call[2].get('task_visibility')=='executives'
    assert not {'insert_manual_snapshot','update_member_role','lock_organization'} & set(endpoint.names())


@pytest.mark.parametrize('target,status',[(None,422),('Member',204),('Executive',204)])
async def test_transfer_promotes_only_member_before_changing_leader(target,status,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/transfer-leadership'))
    if target is None:endpoint.positions.pop(8)
    else:endpoint.positions[8]=target
    actual,_=await endpoint.invoke();assert actual==status
    if target=='Member':
        assert endpoint.named('update_member_role')==[(endpoint.db,11,8,'Executive')]
        assert endpoint.names().index('update_member_role')<endpoint.names().index('update_organization_leader')
    else:assert not endpoint.named('update_member_role')
    assert not endpoint.named('remove_user_assignments') and not endpoint.named('insert_manual_snapshot')


async def test_self_transfer_is_conflict(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/transfer-leadership'))
    status,_=await endpoint.invoke({'org_id':11,'new_leader_user_id':7})
    assert status==409 and not endpoint.named('update_organization_leader')


@pytest.mark.parametrize('target,status',[(None,422),('Leader',422),('Executive',409),('Member',204)])
async def test_remove_member_requires_demotion_first(target,status,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/remove-member'))
    if target is None:endpoint.positions.pop(8)
    else:endpoint.positions[8]=target
    actual,body=await endpoint.invoke();assert actual==status
    if status==204:assert endpoint.named('remove_membership')==[(endpoint.db,11,8)]
    else:assert set(body)=={'detail'} and not endpoint.named('remove_membership')


@pytest.mark.parametrize('route,departing',[('organizations/remove-member',8),('organizations/leave',7)])
async def test_departure_records_all_cleanup_with_actor_as_editor(route,departing,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.positions[8]='Member'
    if route.endswith('leave'):endpoint.positions[7]='Executive'
    changes=[snapshot(status='complete',assignees=[])]
    endpoint.overrides['remove_membership']=changes
    assert await endpoint.invoke()==(204,None)
    assert endpoint.named('remove_membership')==[(endpoint.db,11,departing)]
    assert endpoint.named('insert_manual_snapshot')==[(endpoint.db, changes[0]['task_id'], 7, changes[0])]
    assert not endpoint.named('delete_user')


@pytest.mark.parametrize('route,failure',[
 ('organizations/member-role','insert_manual_snapshot'),('organizations/member-role','update_member_role'),
 ('organizations/transfer-leadership','update_organization_leader'),('organizations/remove-member','insert_manual_snapshot'),
 ('organizations/leave','remove_membership')])
async def test_membership_action_failure_rolls_back(route,failure,monkeypatch):
    endpoint=Endpoint(monkeypatch,api(route));endpoint.positions[8]='Member' if 'remove-member' in route else 'Executive'
    if route.endswith('leave'):endpoint.positions[7]='Member'
    changes=[snapshot()]
    endpoint.overrides['remove_user_assignments']=changes;endpoint.overrides['remove_membership']=changes
    endpoint.errors[failure]=RuntimeError('synthetic failure')
    with pytest.raises(RuntimeError):await endpoint.invoke()
    assert 'rollback' in endpoint.db.events and endpoint.db.released


@pytest.mark.parametrize('role', ['Member', 'Executive', 'Leader'])
async def test_remove_self_directs_caller_to_leave_organization(role, monkeypatch):
    endpoint=Endpoint(monkeypatch,api('organizations/remove-member'))
    endpoint.positions[7]=role
    assert await endpoint.invoke({'org_id':11,'member_user_id':7})==(
        422, {'detail':'Use leave organization to remove yourself.'})
    assert endpoint.names()==['validate_api_request']
    assert not endpoint.db.events
