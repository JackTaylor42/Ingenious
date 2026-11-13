import asyncio
from unittest.mock import ANY, AsyncMock

import pytest
from fastapi import HTTPException

from support import bind
from zoom_support import credential, database, freeze, function, load, tokens

pytestmark = pytest.mark.zoom(6)


def access(monkeypatch, *, seconds=3600, locked=None, replacement=None):
    module=load('utils.zoom.credential'); function(module,'check_zoom_access'); freeze(monkeypatch,module)
    db=database(); original=credential(seconds=seconds)
    read=AsyncMock(return_value=original)
    lock=AsyncMock(return_value=[original] if locked is None else locked)
    refresh=AsyncMock(return_value=tokens() if replacement is None else replacement)
    update=AsyncMock(return_value=2); delete=AsyncMock(return_value=2)
    for name,value in [('load_credential',read),('lock_issuer_credentials',lock),
                       ('_exchange_zoom_refresh_token',refresh),('update_issuer_credentials',update),
                       ('delete_issuer_credentials',delete)]:
        bind(monkeypatch,module,name,value)
    return module,db,original,read,lock,refresh,update,delete


async def test_valid_access_never_locks_or_refreshes(monkeypatch):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch)
    assert await module.check_zoom_access(db,object(),7)==dict(access_token=row['access_token'],issuer_user_id=row['issuer_user_id'])
    read.assert_awaited_once()
    for call in (lock,refresh,update,delete): call.assert_not_awaited()


@pytest.mark.parametrize('seconds,needed', [(61,False),(60,True),(59,True),(-1,True)])
async def test_one_minute_boundary_and_shared_update(monkeypatch,seconds,needed):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=seconds)
    async def renew(*args):
        assert db.events[-1]=='lease_enter'
        assert lock.await_count==1
        return tokens()
    refresh.side_effect=renew
    result=await module.check_zoom_access(db,object(),7)
    assert refresh.await_count==update.await_count==int(needed)
    if needed:
        lock.assert_awaited_once_with(db,'zoom','shared')
        assert result==dict(access_token=update.await_args.args[-1]['access_token'],issuer_user_id='shared')
        assert update.await_args.args[:3]==(db,'zoom','shared')
        assert db.events[-2:]==['commit','lease_exit']
    else: assert result==dict(access_token=row['access_token'],issuer_user_id=row['issuer_user_id'])
    delete.assert_not_awaited()


async def test_waiter_refreshes_using_current_locked_refresh_token(monkeypatch):
    newer=credential()
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0,locked=[newer])
    result=await module.check_zoom_access(db,object(),7)
    refresh.assert_awaited_once_with(ANY,newer['refresh_token'])
    assert result==dict(access_token=update.await_args.args[-1]['access_token'],issuer_user_id='shared')
    delete.assert_not_awaited()


@pytest.mark.parametrize('missing_at_lock',[False,True])
async def test_missing_credentials_require_authorization_without_refresh(monkeypatch,missing_at_lock):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0,locked=[])
    if not missing_at_lock: read.return_value=None
    with pytest.raises(HTTPException) as error: await module.check_zoom_access(db,object(),7)
    assert error.value.status_code==403 and error.value.detail=='Zoom authorization required.'
    for call in (refresh,update,delete): call.assert_not_awaited()


async def test_rejected_refresh_deletes_group_and_commits_before_403(monkeypatch):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0)
    refresh.return_value=None
    with pytest.raises(HTTPException) as error: await module.check_zoom_access(db,object(),7)
    assert error.value.status_code==403 and error.value.detail=='Zoom authorization required.'
    delete.assert_awaited_once_with(db,'zoom','shared'); update.assert_not_awaited()
    assert db.events[-2:]==['commit','lease_exit'] and 'rollback' not in db.events


@pytest.mark.parametrize('failure',[500,502,504,'cancel'])
async def test_failed_refresh_preserves_group_and_releases_transaction(monkeypatch,failure):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0)
    error=asyncio.CancelledError() if failure=='cancel' else HTTPException(failure,'controlled')
    refresh.side_effect=error
    with pytest.raises(type(error)) as raised: await module.check_zoom_access(db,object(),7)
    assert raised.value is error
    update.assert_not_awaited(); delete.assert_not_awaited()
    assert db.events[-2:]==['rollback','lease_exit']


async def test_failed_commit_never_returns_replacement(monkeypatch):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0)
    async def update_and_fail(*args):
        db.fail='commit'
        return 2
    update.side_effect=update_and_fail
    with pytest.raises(RuntimeError): await module.check_zoom_access(db,object(),7)
    assert db.released


async def test_other_users_locked_row_is_not_callers_identity(monkeypatch):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0,locked=[credential(user_id=8)])
    with pytest.raises(HTTPException) as error: await module.check_zoom_access(db,object(),7)
    assert error.value.status_code==403
    refresh.assert_not_awaited()


@pytest.mark.parametrize('status,payload,expected,removed', [
    pytest.param(400, {'error':'invalid_grant'}, 403, True, id='invalid-grant-deletes'),
    pytest.param(401, {'error':'invalid_request','reason':'Invalid Token!'}, 502, False, id='legacy-response-preserves'),
    pytest.param(401, {'error':'invalid_request','reason':'different'}, 502, False, id='request-error-preserves'),
    pytest.param(400, {'error':'invalid_scope'}, 502, False, id='scope-error-preserves'),
    pytest.param(400, {'code':4711}, 502, False, id='numeric-scope-preserves'),
    pytest.param(400, {'code':4737}, 502, False, id='numeric-authentication-preserves'),
    pytest.param(503, {'error':'invalid_grant'}, 502, False, id='outage-preserves'),
    pytest.param(401, {'error':'invalid_grant'}, 502, False, id='unmatched-status-preserves'),
])
async def test_real_refresh_classification_controls_shared_deletion(monkeypatch,canary,status,payload,expected,removed):
    import httpx
    module=load('utils.zoom.credential');protocol=function(module,'_exchange_zoom_refresh_token')
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,seconds=0)
    bind(monkeypatch,module,'_exchange_zoom_refresh_token',protocol)
    for name in ('ZOOM_CLIENT_ID','ZOOM_CLIENT_SECRET'):monkeypatch.setenv(name,canary)
    def respond(request):
        assert db.events[-1]=='lease_enter' and lock.await_count==1
        return httpx.Response(status,json=payload | {'error_description':canary})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await module.check_zoom_access(db,client,7)
    assert error.value.status_code==expected and canary not in str(error.value.detail)
    update.assert_not_awaited()
    if removed:
        delete.assert_awaited_once_with(db,'zoom','shared')
        assert db.events[-2:]==['commit','lease_exit'] and 'rollback' not in db.events
    else:
        delete.assert_not_awaited()
        assert db.events[-2:]==['rollback','lease_exit']


async def test_explicit_refresh_renews_unexpired_access_and_commits(monkeypatch):
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch)
    result=await module.refresh_zoom_tokens(db,object(),7)
    refresh.assert_awaited_once_with(ANY,row['refresh_token'])
    assert result==dict(access_token=update.await_args.args[-1]['access_token'],issuer_user_id='shared')
    assert db.events[-2:]==['commit','lease_exit']
    delete.assert_not_awaited()


async def test_explicit_refresh_uses_current_pair_even_after_replacement(monkeypatch):
    newer=credential()
    module,db,row,read,lock,refresh,update,delete=access(monkeypatch,locked=[newer])
    result=await module.refresh_zoom_tokens(db,object(),7)
    refresh.assert_awaited_once_with(ANY,newer['refresh_token'])
    assert result==dict(access_token=update.await_args.args[-1]['access_token'],issuer_user_id='shared')
    lock.assert_awaited_once()
    delete.assert_not_awaited()


async def test_direct_refresh_missing_credentials_stops_before_lock_or_http(monkeypatch):
    module=load('utils.zoom.credential');db=database()
    read=AsyncMock(return_value=None);lock=AsyncMock();exchange=AsyncMock()
    bind(monkeypatch,module,'load_credential',read)
    bind(monkeypatch,module,'lock_issuer_credentials',lock)
    bind(monkeypatch,module,'_exchange_zoom_refresh_token',exchange)
    with pytest.raises(HTTPException) as error:
        await module.refresh_zoom_tokens(db,object(),7)
    assert error.value.status_code==403 and error.value.detail=='Zoom authorization required.'
    read.assert_awaited_once_with(db,7,'zoom')
    lock.assert_not_awaited();exchange.assert_not_awaited()
    assert db.events==['lease_enter','commit','lease_exit']
