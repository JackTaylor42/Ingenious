"""Each handler: required inputs, strict types, authority, response and ownership boundaries."""
import asyncio
from copy import deepcopy

import pytest
from fastapi import HTTPException

from information_support import APIS, Endpoint, patch_dependency

ALL=[pytest.param(item,marks=pytest.mark.information(item[0]),id=item[3]) for item in APIS]
OPTIONAL={'tasks/create':{'task_visibility','overview','due_date','to_dos','assignee_ids'},
          'meetings/visibility':{'apply_to_linked_tasks'}}
LEADER={'organizations/delete','organizations/member-role','organizations/member-role-preview','organizations/transfer-leadership'}
EXECUTIVE={'organizations/remove-member','tasks/create','tasks/overview','tasks/to-dos','tasks/due-date','tasks/status',
           'tasks/visibility','tasks/assignees','tasks/delete','meetings/visibility-preview','meetings/visibility','meetings/delete'}
MEMBER={'organizations/read','organizations/leave','tasks/list','tasks/read','tasks/history','meetings/list','meetings/read'}
MUTATIONS={item[3] for item in APIS if item[4] in {201,204}}


@pytest.mark.parametrize('item',ALL)
async def test_each_handler_success_shape_and_connection_boundary(item,monkeypatch):
    endpoint=Endpoint(monkeypatch,item)
    if item[3]=='organizations/remove-member':endpoint.positions[8]='Member'
    if item[3]=='organizations/leave':endpoint.positions[7]='Member'
    status,body=await endpoint.invoke()
    assert status==item[4]
    if status==204:assert body is None
    else:
        assert isinstance(body,dict) and not {'success','err_msg'} & body.keys()
    names=endpoint.names();assert names[0]=='validate_api_request'
    existing_mutation=item[3] in MUTATIONS-{'organizations/register','tasks/create','users/delete'}
    if existing_mutation or item[3]=='tasks/create':
        assert names.index('lock_organization')<min(names.index(name) for name in
          ('list_organization_members','get_organization') if name in names)
    else:assert 'lock_organization' not in names
    for name,args,_ in endpoint.calls:
        if name not in {'validate_api_request','load_meeting_summary','filter_not_applied','change_task_field'}:
            assert args[0] is endpoint.db,f'{name} must share the caller-owned connection'
    assert endpoint.db.released and 'commit' in endpoint.db.events


MISSING=[pytest.param(item,key,marks=pytest.mark.information(item[0]),id=f'{item[3]}:{key}')
         for item in APIS for key in item[5] if key not in OPTIONAL.get(item[3],set())]


@pytest.mark.parametrize('item,key',MISSING)
async def test_missing_required_argument_is_recorded_before_422(item,key,monkeypatch):
    endpoint=Endpoint(monkeypatch,item);args=deepcopy(item[5]);del args[key]
    status,body=await endpoint.invoke(args)
    assert status==422 and set(body)=={'detail'} and isinstance(body['detail'],str)
    assert endpoint.names()==['validate_api_request'] and not endpoint.db.events


INVALID=[]
for item in APIS:
    for key,value in item[5].items():
        bad_values=([True,'1',None,2**31,-2**31-1] if type(value) is int else
                    [None,1,{},[]] if isinstance(value,str) else [None,'bad',{},[True],[2**31]])
        if key=='due_date':bad_values=[True,1,[],{},'2026-02-30','20261120','2026-11-20T00:00:00']
        if key=='to_dos':bad_values=[None,'bad',{},[1]]
        for index,bad in enumerate(bad_values):
            INVALID.append(pytest.param(item,key,bad,marks=pytest.mark.information(item[0]),id=f'{item[3]}:{key}:{index}'))


@pytest.mark.parametrize('item,key,bad',INVALID)
async def test_argument_types_and_database_integer_range(item,key,bad,monkeypatch):
    endpoint=Endpoint(monkeypatch,item);args=deepcopy(item[5]);args[key]=bad
    status,body=await endpoint.invoke(args)
    assert status==422 and set(body)=={'detail'} and isinstance(body['detail'],str)
    assert endpoint.names()==['validate_api_request'] and not endpoint.db.events


PERMISSIONS=[pytest.param(item,role,marks=pytest.mark.information(item[0]),id=f'{item[3]}:{role}')
 for item in APIS if item[3] in LEADER|EXECUTIVE|MEMBER
 for role in [None,'Member','Executive','Leader']]


@pytest.mark.parametrize('item,role',PERMISSIONS)
async def test_actor_permission_matrix(item,role,monkeypatch):
    endpoint=Endpoint(monkeypatch,item);route=item[3]
    if role is None:endpoint.positions.pop(7)
    else:endpoint.positions[7]=role
    if route=='organizations/remove-member':endpoint.positions[8]='Member'
    allowed=role=='Leader' if route in LEADER else role in {'Executive','Leader'} if route in EXECUTIVE else role is not None
    expected=204 if route=='organizations/leave' and role in {'Member','Executive'} else 409 if route=='organizations/leave' and role=='Leader' else item[4] if allowed else 422
    status,body=await endpoint.invoke()
    assert status==expected
    if status>=400:
        assert set(body)=={'detail'} and isinstance(body['detail'],str)
        assert not set(endpoint.names()) & {'insert_manual_snapshot','insert_task','update_member_role','update_organization_leader',
          'delete_member','remove_membership','delete_organization','delete_task','delete_meeting','set_meeting_visibility'}
        if route.startswith(('tasks/','meetings/')) and (role is None):assert body['detail']=='Requested item is unavailable.'


@pytest.mark.parametrize('item',ALL)
async def test_shared_verifier_error_stops_each_handler(item,monkeypatch):
    endpoint=Endpoint(monkeypatch,item)
    async def rejected(*args):raise HTTPException(422,'Caller rejected.')
    patch_dependency(monkeypatch,endpoint.module,'validate_api_request',rejected)
    assert await endpoint.invoke()==(422,{'detail':'Caller rejected.'})
    assert endpoint.calls==[] and endpoint.db.events==[]


@pytest.mark.parametrize('item',ALL)
@pytest.mark.parametrize('cancel',[False,True])
async def test_action_exception_rolls_back_and_propagates(item,cancel,monkeypatch):
    endpoint=Endpoint(monkeypatch,item)
    if item[3]=='organizations/leave':endpoint.positions[7]='Member'
    if item[3]=='organizations/remove-member':endpoint.positions[8]='Member'
    # Failure at acquisition is distinct from failures inside the action transaction.
    error=asyncio.CancelledError() if cancel else RuntimeError('synthetic action failure')
    endpoint.db.fail='lease_enter';endpoint.db.error=error
    with pytest.raises(type(error)) as caught:await endpoint.invoke()
    assert caught.value is error
    assert endpoint.names()==['validate_api_request']


@pytest.mark.parametrize('item',ALL)
@pytest.mark.parametrize('boundary',['verify','acquire','query','commit'])
@pytest.mark.parametrize('failure',['pool-timeout','connection-failure'])
async def test_database_unavailability_is_controlled_503(item,boundary,failure,monkeypatch):
    from psycopg.errors import ConnectionFailure
    from psycopg_pool import PoolTimeout
    endpoint=Endpoint(monkeypatch,item)
    from main import handle_unexpected_error
    endpoint.app.middleware('http')(handle_unexpected_error)
    if item[3]=='organizations/leave':endpoint.positions[7]='Member'
    if item[3]=='organizations/remove-member':endpoint.positions[8]='Member'
    error=(PoolTimeout if failure=='pool-timeout' else ConnectionFailure)('synthetic private database detail')
    if boundary=='verify':
        async def unavailable(*args):raise error
        patch_dependency(monkeypatch,endpoint.module,'validate_api_request',unavailable)
    elif boundary in {'acquire','commit'}:
        endpoint.db.fail='lease_enter' if boundary=='acquire' else 'commit';endpoint.db.error=error
    else:
        first={'organizations/list':'list_user_organizations','organizations/search':'find_organization',
               'organizations/register':'insert_organization','organizations/add-member':'get_organization',
               'users/delete':'list_user_led_organizations'}.get(item[3],'list_organization_members')
        endpoint.errors[first]=error
    status,body=await endpoint.invoke()
    assert status==503 and set(body)=={'detail'} and isinstance(body['detail'],str) and body['detail']
    assert 'synthetic private database detail' not in body['detail']
    if item[3]=='users/delete':assert endpoint.app.state.chat_guards=={}


@pytest.mark.parametrize('item',ALL)
async def test_non_connection_database_error_propagates(item,monkeypatch):
    from psycopg.errors import SerializationFailure
    endpoint=Endpoint(monkeypatch,item)
    error=SerializationFailure('synthetic database operation failure')
    async def failed(*args):raise error
    patch_dependency(monkeypatch,endpoint.module,'validate_api_request',failed)
    with pytest.raises(SerializationFailure) as caught:await endpoint.invoke()
    assert caught.value is error and endpoint.db.events==[]


@pytest.mark.parametrize('item',ALL)
@pytest.mark.parametrize('boundary',['query','commit'])
async def test_cancellation_inside_action_is_not_http_error(item,boundary,monkeypatch):
    endpoint=Endpoint(monkeypatch,item)
    if item[3]=='organizations/leave':endpoint.positions[7]='Member'
    if item[3]=='organizations/remove-member':endpoint.positions[8]='Member'
    error=asyncio.CancelledError()
    if boundary=='commit':endpoint.db.fail='commit';endpoint.db.error=error
    else:
        first={'organizations/list':'list_user_organizations','organizations/search':'find_organization',
               'organizations/register':'insert_organization','organizations/add-member':'get_organization',
               'users/delete':'list_user_led_organizations'}.get(item[3],'list_organization_members')
        endpoint.errors[first]=error
    with pytest.raises(asyncio.CancelledError):await endpoint.invoke()
    assert endpoint.db.released
    if item[3]=='users/delete':assert endpoint.app.state.chat_guards=={}


@pytest.mark.parametrize('route', ['tasks/read','tasks/history','meetings/read','meetings/visibility-preview'])
@pytest.mark.parametrize('supplied_org', [None, True, 999])
async def test_item_reads_authorize_stored_org_and_ignore_frontend_org(route,supplied_org,monkeypatch):
    from information_support import api
    endpoint=Endpoint(monkeypatch,api(route))
    args=deepcopy(endpoint.api[5])
    if supplied_org is not None:
        args['org_id']=supplied_org
    assert (await endpoint.invoke(args))[0]==200
    assert all(call[1]==11 for call in endpoint.named('list_organization_members'))
    assert not endpoint.named('lock_organization')


@pytest.mark.parametrize('route', [
    'tasks/overview','tasks/to-dos','tasks/due-date','tasks/status','tasks/visibility','tasks/assignees','tasks/delete',
    'meetings/visibility','meetings/delete',
])
async def test_item_changes_reject_wrong_org_before_authority_and_writes(route,monkeypatch):
    from information_support import api
    endpoint=Endpoint(monkeypatch,api(route))
    loader='load_task_row' if route.startswith('tasks/') else 'load_meeting_row'
    endpoint.overrides[loader]={'org_id':22}
    assert await endpoint.invoke()==(422,{'detail':'Requested item is unavailable.'})
    assert endpoint.named('lock_organization')==[(endpoint.db,11)]
    assert not endpoint.named('list_organization_members')
    assert not set(endpoint.names()) & {'insert_manual_snapshot','set_meeting_visibility','delete_task','delete_meeting'}
