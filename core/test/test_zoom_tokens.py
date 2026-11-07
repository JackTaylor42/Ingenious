import asyncio
import base64
import secrets
from urllib.parse import parse_qs

import httpx
import pytest
from fastapi import HTTPException

from zoom_support import NOW, freeze, function, load

pytestmark = pytest.mark.zoom(4)


@pytest.fixture
def settings(monkeypatch):
    values = dict(ZOOM_CLIENT_ID=secrets.token_urlsafe(24), ZOOM_CLIENT_SECRET=secrets.token_urlsafe(24),
                  ZOOM_REDIRECT_URL='https://callback.example.test/oauth/zoom/callback')
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return values


@pytest.mark.parametrize('name,grant', [('exchange_zoom_code','authorization_code'), ('_exchange_zoom_refresh_token','refresh_token')])
async def test_token_exchange_form_authentication_and_expiry(name, grant, settings, monkeypatch, canary):
    module = load('utils.zoom.zoom'); call = function(module, name); freeze(monkeypatch, module)
    access, refresh = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    calls = []
    def respond(request):
        calls.append(request)
        assert str(request.url)=='https://zoom.us/oauth/token' and request.method=='POST'
        assert not request.url.query and request.headers['content-type'].startswith('application/x-www-form-urlencoded')
        expected = base64.b64encode((settings['ZOOM_CLIENT_ID']+':'+settings['ZOOM_CLIENT_SECRET']).encode()).decode()
        assert request.headers['authorization']=='Basic '+expected
        form = parse_qs(request.content.decode())
        assert form['grant_type']==[grant]
        assert form['code' if grant=='authorization_code' else 'refresh_token']==[canary]
        if grant=='authorization_code':
            assert form['redirect_uri']==[settings['ZOOM_REDIRECT_URL']]
        else:
            assert set(form)=={'grant_type','refresh_token'}
        return httpx.Response(200, json=dict(access_token=access, refresh_token=refresh, expires_in=3600,
                                            scope='unused', api_url='https://untrusted.example.test'))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        result = await call(client, canary)
        assert not client.is_closed
    assert result==dict(access_token=access, refresh_token=refresh, access_token_expires_at=NOW.replace(hour=1))
    assert len(calls)==1


@pytest.mark.parametrize('name', ['exchange_zoom_code','_exchange_zoom_refresh_token'])
@pytest.mark.parametrize('bad', ['access','refresh','boolean','zero','negative','string','json','root'])
async def test_malformed_tokens_are_controlled_and_not_saved(name, bad, settings, canary, caplog):
    call = function(load('utils.zoom.zoom'), name)
    payload = dict(access_token=secrets.token_urlsafe(24), refresh_token=secrets.token_urlsafe(24), expires_in=3600)
    if bad=='access': payload['access_token']=''
    elif bad=='refresh': payload.pop('refresh_token')
    elif bad in ('boolean','zero','negative','string'): payload['expires_in']={'boolean':True,'zero':0,'negative':-1,'string':'3600'}[bad]
    def respond(request):
        return httpx.Response(200, text=canary) if bad=='json' else httpx.Response(200, json=[] if bad=='root' else payload)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await call(client, canary)
    assert error.value.status_code==502 and error.value.detail=='Unable to communicate with Zoom.'
    assert canary not in caplog.text and canary not in str(error.value.detail)


@pytest.mark.parametrize('name', ['exchange_zoom_code','_exchange_zoom_refresh_token'])
@pytest.mark.parametrize('failure,status', [('timeout',504),('transport',502),(429,502),(500,502)])
async def test_token_failures_do_not_retry_or_expose_provider_text(name, failure, status, settings, canary, caplog):
    call = function(load('utils.zoom.zoom'), name); calls=[]
    def respond(request):
        calls.append(request)
        if failure=='timeout': raise httpx.ReadTimeout(canary, request=request)
        if failure=='transport': raise httpx.ConnectError(canary, request=request)
        return httpx.Response(failure, text=canary)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await call(client, canary)
    assert error.value.status_code==status and len(calls)==1
    assert canary not in str(error.value.detail) and canary not in caplog.text


ERROR_CASES = [
    pytest.param(400, {'error':'invalid_grant','reason':'Invalid authorization code'}, 422, None, id='invalid-grant-400'),
    pytest.param(400, {'error':'invalid_grant'}, 422, None, id='invalid-grant-without-reason'),
    pytest.param(400, {'error':'invalid_grant','reason':'Invalid Token!'}, 422, None, id='invalid-grant-token-reason'),
    pytest.param(401, {'error':'invalid_request','reason':'Invalid Token!'}, 502, None, id='legacy-invalid-token-exact'),
    pytest.param(400, {'error':'invalid_request','reason':'Invalid Token!'}, 500, 500, id='legacy-wrong-status'),
    pytest.param(401, {'error':'invalid_request','reason':'invalid token!'}, 500, 500, id='legacy-reason-case'),
    pytest.param(401, {'error':'invalid_request','reason':'Invalid Token! extra'}, 500, 500, id='legacy-reason-no-substring'),
    pytest.param(401, {'error':'invalid_request'}, 500, 500, id='invalid-request-no-reason'),
    pytest.param(400, {'error':'invalid_client'}, 500, 500, id='invalid-client-400'),
    pytest.param(401, {'error':'invalid_client'}, 500, 500, id='invalid-client-401'),
    pytest.param(400, {'error':'unauthorized_client'}, 500, 500, id='unauthorized-client-400'),
    pytest.param(401, {'error':'unauthorized_client'}, 500, 500, id='unauthorized-client-401'),
    pytest.param(400, {'error':'unsupported_grant_type'}, 500, 500, id='unsupported-grant-400'),
    pytest.param(401, {'error':'unsupported_grant_type'}, 500, 500, id='unsupported-grant-401'),
    pytest.param(400, {'error':'invalid_scope'}, 500, 500, id='invalid-scope-400'),
    pytest.param(401, {'error':'invalid_scope'}, 500, 500, id='invalid-scope-401'),
    pytest.param(401, {'error':'invalid_grant'}, 502, 502, id='invalid-grant-wrong-status'),
    pytest.param(403, {'error':'invalid_grant'}, 502, 502, id='forbidden-not-rejection'),
    pytest.param(429, {'error':'invalid_grant'}, 502, 502, id='rate-limit-not-rejection'),
    pytest.param(503, {'error':'invalid_grant'}, 502, 502, id='outage-not-rejection'),
    pytest.param(200, {'error':'invalid_grant'}, 502, 502, id='error-in-success-body'),
    pytest.param(400, {'code':4711}, 502, 502, id='numeric-scope-mismatch'),
    pytest.param(400, {'code':4737}, 502, 502, id='numeric-missing-authentication'),
    pytest.param(400, {'code':4733}, 502, 502, id='numeric-expired-code'),
    pytest.param(401, {'code':4741}, 502, 502, id='numeric-revocation'),
    pytest.param(400, {'error':4737}, 502, 502, id='numeric-error-field'),
    pytest.param(400, {'error':'4737'}, 502, 502, id='numeric-string-error'),
    pytest.param(400, {'error':'INVALID_GRANT'}, 502, 502, id='error-case-sensitive'),
    pytest.param(400, {'error':True}, 502, 502, id='boolean-error'),
    pytest.param(400, {'error':['invalid_grant']}, 502, 502, id='array-error'),
    pytest.param(400, {'reason':'Invalid Token!'}, 502, 502, id='reason-without-error'),
    pytest.param(401, {}, 502, 502, id='bare-unauthorized'),
    pytest.param(400, [], 502, 502, id='non-object-body'),
    pytest.param(400, None, 502, 502, id='malformed-json'),
]


@pytest.mark.parametrize('name', ['exchange_zoom_code','_exchange_zoom_refresh_token'])
@pytest.mark.parametrize('status,payload,exchange_status,refresh_status', ERROR_CASES)
async def test_oauth_error_mapping_is_exact_and_controlled(name,status,payload,exchange_status,refresh_status,
                                                          settings,canary,caplog):
    call=function(load('utils.zoom.zoom'),name);calls=[]
    expected=exchange_status if name=='exchange_zoom_code' else refresh_status
    explanations={422:'Zoom authorization code is invalid or expired.',
                  500:'Internal server error.',502:'Unable to communicate with Zoom.'}
    def respond(request):
        calls.append(request)
        body=payload | {'error_description':canary} if isinstance(payload,dict) else payload
        return httpx.Response(status,text=canary) if payload is None else httpx.Response(status,json=body)
    with caplog.at_level('DEBUG'):
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            if expected is None:
                assert await call(client,canary) is None
            else:
                with pytest.raises(HTTPException) as error:
                    await call(client,canary)
                assert error.value.status_code==expected and error.value.detail==explanations[expected]
    assert len(calls)==1
    assert canary not in caplog.text
    assert all(canary not in str(record.__dict__) for record in caplog.records)


async def test_refresh_does_not_require_redirect_url(settings, monkeypatch, canary):
    module=load('utils.zoom.zoom'); call=function(module,'_exchange_zoom_refresh_token')
    monkeypatch.delenv('ZOOM_REDIRECT_URL')
    def respond(request):
        return httpx.Response(200, json=dict(access_token=canary, refresh_token=secrets.token_urlsafe(24), expires_in=3600))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        assert (await call(client, canary))['access_token']==canary


@pytest.mark.parametrize('name', ['exchange_zoom_code','_exchange_zoom_refresh_token'])
async def test_cancellation_propagates(name, settings, canary):
    call=function(load('utils.zoom.zoom'),name)
    def respond(request): raise asyncio.CancelledError()
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(asyncio.CancelledError): await call(client,canary)


async def test_profile_uses_me_and_returns_only_verified_id(canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_user_id'); calls=[]
    def respond(request):
        calls.append(request)
        assert str(request.url)=='https://api.zoom.us/v2/users/me'
        assert request.headers['authorization']=='Bearer '+canary
        return httpx.Response(200,json={'id':'verified-user','email':'ignored@example.test'})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        assert await call(client,canary)=='verified-user'
    assert len(calls)==1


@pytest.mark.parametrize('payload', [{}, {'id':''}, {'id':7}, []])
async def test_invalid_profile_is_controlled(payload, canary):
    call=function(load('utils.zoom.zoom'),'load_zoom_user_id')
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request:httpx.Response(200,json=payload))) as client:
        with pytest.raises(HTTPException) as error: await call(client,canary)
    assert error.value.status_code==502


@pytest.mark.parametrize('name', ['exchange_zoom_code', '_exchange_zoom_refresh_token'])
@pytest.mark.parametrize('setting', ['ZOOM_CLIENT_ID', 'ZOOM_CLIENT_SECRET'])
async def test_missing_configuration_fails_before_http(name, setting, settings, monkeypatch, canary):
    monkeypatch.setenv(setting, ' ')
    def forbidden(request):
        pytest.fail('Invalid configuration must stop before HTTP')
    async with httpx.AsyncClient(transport=httpx.MockTransport(forbidden)) as client:
        with pytest.raises(HTTPException) as error:
            await getattr(load('utils.zoom.zoom'), name)(client, canary)
    assert error.value.status_code == 500 and error.value.detail == 'Internal server error.'


@pytest.mark.parametrize('redirect', ['', 'http://callback.example.test/oauth/zoom/callback',
                                     'https://callback.example.test/other', 'https://[invalid'])
async def test_invalid_redirect_configuration_is_controlled(settings, monkeypatch, canary, redirect):
    monkeypatch.setenv('ZOOM_REDIRECT_URL', redirect)
    def forbidden(request):
        pytest.fail('Invalid redirect must stop before HTTP')
    async with httpx.AsyncClient(transport=httpx.MockTransport(forbidden)) as client:
        with pytest.raises(HTTPException) as error:
            await load('utils.zoom.zoom').exchange_zoom_code(client, canary)
    assert error.value.status_code == 500


@pytest.mark.parametrize('failure,expected', [('timeout', 504), ('transport', 502), ('json', 502), (401, 502)])
async def test_profile_failure_preserves_controlled_boundary(canary, failure, expected):
    def respond(request):
        if failure == 'timeout':
            raise httpx.ReadTimeout(canary, request=request)
        if failure == 'transport':
            raise httpx.ConnectError(canary, request=request)
        return httpx.Response(200, text=canary) if failure == 'json' else httpx.Response(failure, json={'id': canary})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await load('utils.zoom.zoom').load_zoom_user_id(client, canary)
    assert error.value.status_code == expected and canary not in error.value.detail


@pytest.mark.parametrize('name', ['exchange_zoom_code', '_exchange_zoom_refresh_token'])
@pytest.mark.parametrize('failure', [httpx.InvalidURL, httpx.UnsupportedProtocol, httpx.LocalProtocolError, ValueError])
async def test_client_configuration_exceptions_never_escape(name, failure, settings, canary):
    def respond(request):
        raise failure(canary)
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await getattr(load('utils.zoom.zoom'), name)(client, canary)
    assert error.value.status_code == 500 and error.value.detail == 'Internal server error.'
    assert error.value.__suppress_context__ and error.value.__cause__ is None


@pytest.mark.parametrize('name', ['exchange_zoom_code', '_exchange_zoom_refresh_token'])
async def test_unrepresentable_expiration_is_unusable_response(name, settings, canary):
    def respond(request):
        return httpx.Response(200, json=dict(access_token=canary, refresh_token=secrets.token_urlsafe(24), expires_in=10**100))
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(HTTPException) as error:
            await getattr(load('utils.zoom.zoom'), name)(client, canary)
    assert error.value.status_code == 502 and error.value.detail == 'Unable to communicate with Zoom.'


@pytest.mark.parametrize('name,operation', [('exchange_zoom_code', 'exchange_zoom_code'), ('load_zoom_user_id', 'load_zoom_user_id')])
@pytest.mark.parametrize('transport_failure', [False, True])
async def test_connection_diagnostics_only_report_operation_status_and_class(name, operation, transport_failure, settings, canary, caplog):
    import logging
    def respond(request):
        if transport_failure:
            raise httpx.ConnectError(canary, request=request)
        return httpx.Response(503, json={'error_description': canary})
    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with caplog.at_level(logging.INFO), pytest.raises(HTTPException) as error:
            await getattr(load('utils.zoom.zoom'), name)(client, canary)
    assert error.value.status_code == 502
    records = [record for record in caplog.records if record.name == 'utils.zoom.zoom']
    assert len(records) == 1 and records[0].operation == operation
    if transport_failure:
        assert records[0].error_type == 'ConnectError'
    else:
        assert records[0].status_code == 503
    assert all(canary not in str(record.__dict__) and record.exc_info is None for record in records)
