import asyncio

import pytest

from information_support import Endpoint, api, snapshot

pytestmark=pytest.mark.information(9)
TRANSFER='Transfer leadership of every organization you lead before deleting your account.'


@pytest.mark.parametrize('leadership',['early','after-lock'])
async def test_account_leadership_rejection_changes_nothing(leadership,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'))
    if leadership=='early':endpoint.overrides['list_user_led_organizations']=[{'org_id':11}]
    else:
        endpoint.overrides['list_user_organizations']=[{'org_id':11,'user_id':7,'position':'Executive'}]
        endpoint.positions[7]='Leader'
    assert await endpoint.invoke()==(409,{'detail':TRANSFER})
    assert not endpoint.named('remove_membership') and not endpoint.named('delete_user')
    if leadership=='early':assert not endpoint.named('lock_organization')
    assert endpoint.app.state.chat_guards=={}


async def test_account_departures_lock_sorted_then_cleanup_and_delete_last(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'));endpoint.positions[7]='Executive'
    endpoint.overrides['list_user_organizations']=[dict(org_id=i,user_id=7,position='Executive') for i in [15,11]]
    changes=[snapshot(assignees=[8],status='complete')]
    endpoint.overrides['remove_membership']=changes
    def final_delete(connection,user_id):
        assert endpoint.app.state.chat_guards=={}
        return 1
    endpoint.overrides['delete_user']=final_delete
    assert await endpoint.invoke()==(204,None)
    assert endpoint.named('lock_organization')==[(endpoint.db,11),(endpoint.db,15)]
    names=endpoint.names();last_lock=max(i for i,n in enumerate(names) if n=='lock_organization')
    assert last_lock<names.index('list_organization_members')<names.index('remove_membership')
    assert names[-1]=='delete_user' and len(endpoint.named('insert_manual_snapshot'))==2
    assert all(args[1]==7 for args in endpoint.named('insert_manual_snapshot'))
    assert endpoint.app.state.chat_guards=={} and endpoint.db.released


async def test_account_deletion_allows_active_chat_without_releasing_its_guard(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'));endpoint.app.state.chat_guards[7]=99
    status,body=await endpoint.invoke()
    assert status==204 and body is None
    assert endpoint.named('delete_user')==[(endpoint.db,7)]
    assert endpoint.app.state.chat_guards=={7:99}


@pytest.mark.parametrize('failure',['list_user_led_organizations','lock_organization','list_organization_members','remove_membership','insert_manual_snapshot','delete_user'])
@pytest.mark.parametrize('cancel',[False,True])
async def test_account_failure_rolls_back_without_touching_chat_guard(failure,cancel,monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'));endpoint.positions[7]='Member'
    endpoint.overrides['list_user_organizations']=[dict(org_id=11,user_id=7,position='Member')]
    endpoint.overrides['remove_membership']=[snapshot()]
    endpoint.app.state.chat_guards[7]=99
    endpoint.errors[failure]=asyncio.CancelledError() if cancel else RuntimeError('synthetic failure')
    with pytest.raises(type(endpoint.errors[failure])):await endpoint.invoke()
    assert endpoint.app.state.chat_guards=={7:99} and endpoint.db.released and 'rollback' in endpoint.db.events


async def test_account_cleanup_does_not_release_replaced_guard(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'))
    def replacement(*args):endpoint.app.state.chat_guards[7]=99;return 1
    endpoint.overrides['delete_user']=replacement
    assert await endpoint.invoke()==(204,None)
    assert endpoint.app.state.chat_guards=={7:99}


async def test_account_deletion_does_not_require_chat_guard_state(monkeypatch):
    endpoint=Endpoint(monkeypatch,api('users/delete'))
    del endpoint.app.state.chat_guards
    assert await endpoint.invoke()==(204,None)
