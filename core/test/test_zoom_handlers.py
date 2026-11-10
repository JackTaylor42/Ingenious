from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from support import bind
from zoom_support import database, function, load, request, tokens

pytestmark = pytest.mark.zoom(5)


@pytest.mark.parametrize('denied',[False,True])
async def test_callback_returns_fixed_app_redirect_with_encoded_values(denied,canary,caplog):
    handler=function(load('handlers.zoom'),'handle_zoom_callback')
    values=dict(state=canary+'& space/+?')
    values.update(error='access_denied') if denied else values.update(code=canary+'+&=/?')
    response=await handler(request(query=urlencode(values).encode(),method='GET'))
    assert response.status_code==302
    destination=urlsplit(response.headers['location'])
    assert (destination.scheme,destination.netloc,destination.path)==('ingenious','oauth','/zoom/callback')
    assert parse_qs(destination.query)=={name:[value] for name,value in values.items()}
    assert response.headers['cache-control']=='no-store'
    assert response.headers['referrer-policy']=='no-referrer'
    assert canary not in caplog.text


@pytest.mark.parametrize('query',[b'',b'code=x&state=',b'state=x',b'code=&state=x',
    b'code=x&state=y&code=z',b'code=x&state=y&state=z',
    b'code=x&state=y&error=access_denied',b'error=unknown&state=y'])
async def test_invalid_callback_is_controlled(query):
    handler=function(load('handlers.zoom'),'handle_zoom_callback')
    with pytest.raises(HTTPException) as error: await handler(request(query=query,method='GET'))
    assert error.value.status_code==422 and error.value.detail=='Invalid Zoom authorization callback.'


def connect(monkeypatch):
    module=load('handlers.zoom'); protocol=load('utils.zoom.zoom'); function(module,'handle_connect_zoom')
    db=database(); issued=tokens(); client=object(); calls=[]
    async def parse(incoming,name):
        assert name=='zoom/connect'
        return dict(user_id=7,args={'code':' '+issued['access_token']+' '})
    async def exchange(actual,code):
        assert actual is client and code==' '+issued['access_token']+' '
        assert 'lease_enter' not in db.events
        calls.append('exchange')
        return issued
    async def identity(actual,token):
        assert actual is client and token==issued['access_token']
        assert 'lease_enter' not in db.events
        calls.append('identity')
        return 'shared'
    async def lock(*args): calls.append('lock'); return []
    async def upsert(*args):
        assert args==(db,7,'zoom','shared',issued);calls.append('upsert')
    async def update(*args):
        assert args==(db,'zoom','shared',issued);calls.append('update');return 2
    dependencies=dict(parse_api_request=AsyncMock(side_effect=parse),
        exchange_zoom_code=AsyncMock(side_effect=exchange),load_zoom_user_id=AsyncMock(side_effect=identity),
        lock_issuer_credentials=AsyncMock(side_effect=lock),upsert_credential=AsyncMock(side_effect=upsert),
        update_issuer_credentials=AsyncMock(side_effect=update))
    for name,value in dependencies.items():bind(monkeypatch,module if name=='parse_api_request' else protocol,name,value)
    incoming=request(app=SimpleNamespace(state=SimpleNamespace(pool=db,zoom_client=client)))
    return module,db,incoming,dependencies,calls


async def test_connect_locks_upserts_and_updates_shared_identity_in_one_commit(monkeypatch):
    module,db,incoming,dependencies,calls=connect(monkeypatch)
    response=await module.handle_connect_zoom(incoming)
    assert response.status_code==204 and response.body==b''
    assert calls==['exchange','identity','lock','upsert','update']
    dependencies['lock_issuer_credentials'].assert_awaited_once_with(db,'zoom','shared')
    assert db.events==['lease_enter','commit','lease_exit']


@pytest.mark.parametrize('stage',['exchange_zoom_code','load_zoom_user_id'])
async def test_connection_provider_failure_preserves_all_local_credentials(monkeypatch,stage):
    module,db,incoming,dependencies,calls=connect(monkeypatch)
    dependencies[stage].side_effect=HTTPException(502,'Unable to communicate with Zoom.')
    with pytest.raises(HTTPException):await module.handle_connect_zoom(incoming)
    assert db.events==[]
    dependencies['upsert_credential'].assert_not_awaited()
    dependencies['update_issuer_credentials'].assert_not_awaited()


async def test_shared_update_failure_rolls_back_actor_upsert(monkeypatch):
    module,db,incoming,dependencies,calls=connect(monkeypatch)
    dependencies['update_issuer_credentials'].side_effect=RuntimeError('synthetic database failure')
    with pytest.raises(RuntimeError):await module.handle_connect_zoom(incoming)
    dependencies['upsert_credential'].assert_awaited_once()
    assert db.events==['lease_enter','rollback','lease_exit']


@pytest.mark.parametrize('code',[None,False,7,'','  '])
async def test_invalid_code_fails_before_network_or_writes(monkeypatch,code):
    module,db,incoming,dependencies,calls=connect(monkeypatch)
    dependencies['parse_api_request'].side_effect=None
    dependencies['parse_api_request'].return_value=dict(user_id=7,args={'code':code})
    with pytest.raises(HTTPException) as error:await module.handle_connect_zoom(incoming)
    assert error.value.status_code==422 and calls==[] and db.events==[]


@pytest.mark.parametrize('valid', [False, True])
async def test_registered_callback_uses_controlled_errors_and_safe_logs(canary, caplog, valid):
    import json
    import logging
    from support import asgi_call
    main = load('main')
    route = next(route for route in main.app.routes if getattr(route, 'path', None) == '/oauth/zoom/callback')
    assert route.endpoint is load('handlers.zoom').handle_zoom_callback and route.methods == {'GET'}
    values = dict(code=canary, state=canary) if valid else dict(code=canary, state='')
    with caplog.at_level(logging.INFO):
        frames = await asgi_call(main.app, {}, method='GET', path='/oauth/zoom/callback', query=urlencode(values).encode())
    assert frames[0]['status'] == (302 if valid else 422)
    assert all(canary not in str(record.__dict__) for record in caplog.records)
    if not valid:
        body = b''.join(frame.get('body', b'') for frame in frames)
        assert json.loads(body) == {'detail': 'Invalid Zoom authorization callback.'}


async def test_registered_connect_composes_real_parser_network_and_sql(monkeypatch, canary, caplog):
    import httpx
    import logging
    from support import asgi_call
    main = load('main'); db = database(); issued = tokens()
    verify=load('utils.verify.verify');function(verify,'validate_session')
    validation=AsyncMock()
    async def authenticate(*args,**kwargs):
        async with db.connection():pass
    validation.side_effect=authenticate
    bind(monkeypatch,verify,'validate_session',validation)
    for name in ('ZOOM_CLIENT_ID', 'ZOOM_CLIENT_SECRET'):
        monkeypatch.setenv(name, canary)
    monkeypatch.setenv('ZOOM_REDIRECT_URL', 'https://callback.example.test/oauth/zoom/callback')
    def respond(incoming):
        assert db.events[-1] == 'lease_exit'
        if incoming.url.host == 'zoom.us':
            return httpx.Response(200, json=dict(access_token=issued['access_token'], refresh_token=issued['refresh_token'], expires_in=3600))
        return httpx.Response(200, json={'id': 'verified'})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        monkeypatch.setattr(main.app.state, 'pool', db, raising=False)
        monkeypatch.setattr(main.app.state, 'zoom_client', client, raising=False)
        with caplog.at_level(logging.INFO):
            frames = await asgi_call(main.app, dict(user_id=7, args={'code': canary}), path='/zoom/connect',
                                     headers={'Authorization':'Bearer '+canary})
    assert frames[0]['status'] == 204 and b''.join(frame.get('body', b'') for frame in frames) == b''
    validation.assert_awaited_once_with(db,7,canary,logout=False)
    assert sum(event == 'commit' for event in db.events) == 2
    statements = [query.lower() for query, _ in db.calls]
    assert any('insert into credentials' in query for query in statements)
    assert any('update credentials' in query for query in statements)
    assert not any('requests' in query for query in statements)
    assert all(canary not in str(record.__dict__) and issued['access_token'] not in str(record.__dict__) and
               issued['refresh_token'] not in str(record.__dict__) for record in caplog.records)


async def test_unrelated_foreign_key_failure_is_not_misreported_as_deleted_actor(monkeypatch):
    from psycopg.errors import ForeignKeyViolation
    class Failure(ForeignKeyViolation):
        @property
        def diag(self):
            return SimpleNamespace(constraint_name='unrelated_constraint')
    module, db, incoming, dependencies, calls = connect(monkeypatch)
    failure = Failure('Synthetic unrelated constraint failure')
    dependencies['upsert_credential'].side_effect = failure
    with pytest.raises(Failure) as error:
        await module.handle_connect_zoom(incoming)
    assert error.value is failure and db.events == ['lease_enter', 'rollback', 'lease_exit']


async def test_code_only_callback_connects_configured_user_without_redirect(monkeypatch, canary, caplog):
    module = load('handlers.zoom'); db = database(); client = object()
    monkeypatch.setenv('ZOOM_TEST_USER_ID', '7')
    monkeypatch.setattr(module, 'check_user', AsyncMock(return_value=True))
    connection = AsyncMock()
    monkeypatch.setattr(module, 'connect_zoom', connection)
    incoming = request(query=urlencode({'code': canary, 'user_id': 8}).encode(), method='GET',
                       app=SimpleNamespace(state=SimpleNamespace(pool=db, zoom_client=client)))
    response = await module.handle_zoom_callback(incoming)
    assert response.status_code == 204 and response.body == b'' and 'location' not in response.headers
    assert response.headers['cache-control'] == 'no-store' and response.headers['referrer-policy'] == 'no-referrer'
    module.check_user.assert_awaited_once_with(db, 7)
    connection.assert_awaited_once_with(db, client, 7, canary)
    assert db.events == ['lease_enter', 'commit', 'lease_exit']
    assert all(canary not in str(record.__dict__) for record in caplog.records)


@pytest.mark.parametrize('setting', [None, '', ' ', 'invalid', '1.5', str(2**31), str(-(2**31)-1)])
async def test_code_only_callback_requires_valid_server_configuration(monkeypatch, canary, setting):
    module = load('handlers.zoom'); connection = AsyncMock()
    monkeypatch.setattr(module, 'connect_zoom', connection)
    if setting is None:
        monkeypatch.delenv('ZOOM_TEST_USER_ID', raising=False)
    else:
        monkeypatch.setenv('ZOOM_TEST_USER_ID', setting)
    with pytest.raises(HTTPException) as error:
        await module.handle_zoom_callback(request(query=urlencode({'code': canary}).encode(), method='GET'))
    assert error.value.status_code == 500 and error.value.detail == 'Internal server error.'
    connection.assert_not_awaited()


async def test_code_only_callback_unknown_test_user_stops_before_exchange(monkeypatch, canary):
    module = load('handlers.zoom'); db = database(); connection = AsyncMock()
    monkeypatch.setenv('ZOOM_TEST_USER_ID', '7')
    monkeypatch.setattr(module, 'check_user', AsyncMock(return_value=False))
    monkeypatch.setattr(module, 'connect_zoom', connection)
    incoming = request(query=urlencode({'code': canary}).encode(), method='GET',
                       app=SimpleNamespace(state=SimpleNamespace(pool=db)))
    with pytest.raises(HTTPException) as error:
        await module.handle_zoom_callback(incoming)
    assert error.value.status_code == 422 and error.value.detail == 'User not found.'
    connection.assert_not_awaited()
    assert db.events == ['lease_enter', 'rollback', 'lease_exit']


@pytest.mark.parametrize('query', [b'code=x&state=', b'code=x&code=y', b'code=x&error=access_denied',
                                  b'error=access_denied', b'code=', b'code=++'])
async def test_malformed_callback_cannot_fall_back_to_test_user(monkeypatch, query):
    module = load('handlers.zoom'); connection = AsyncMock()
    monkeypatch.setenv('ZOOM_TEST_USER_ID', '7')
    monkeypatch.setattr(module, 'connect_zoom', connection)
    with pytest.raises(HTTPException) as error:
        await module.handle_zoom_callback(request(query=query, method='GET'))
    assert error.value.status_code == 422
    connection.assert_not_awaited()


@pytest.mark.parametrize('failure', [502, 504, 'cancel'])
async def test_code_only_callback_preserves_connection_failures(monkeypatch, canary, failure):
    import asyncio
    module = load('handlers.zoom'); db = database()
    monkeypatch.setenv('ZOOM_TEST_USER_ID', '7')
    monkeypatch.setattr(module, 'check_user', AsyncMock(return_value=True))
    expected = asyncio.CancelledError() if failure == 'cancel' else HTTPException(failure, 'Controlled Zoom failure.')
    monkeypatch.setattr(module, 'connect_zoom', AsyncMock(side_effect=expected))
    incoming = request(query=urlencode({'code': canary}).encode(), method='GET',
                       app=SimpleNamespace(state=SimpleNamespace(pool=db, zoom_client=object())))
    with pytest.raises(type(expected)) as error:
        await module.handle_zoom_callback(incoming)
    assert error.value is expected
