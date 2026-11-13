import asyncio
import logging
import secrets
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi import HTTPException

from session_support import NOW, digest, freeze, function, load, request
from support import Database


@pytest.fixture
def validation(monkeypatch):
    module = load('utils.common.credential')
    operation = function(module, 'validate_session')
    freeze(monkeypatch, module)
    calls = {}
    for name, result in [('load_session', {'ticket': digest('sample'), 'end_time': NOW + timedelta(seconds=1)}), ('refresh_session', None), ('delete_session', 1)]:
        calls[name] = AsyncMock(return_value=result)
        monkeypatch.setattr(module, name, calls[name])
    return SimpleNamespace(module=module, operation=operation, db=Database(), calls=calls)


@pytest.mark.parametrize('seconds', [-1, 0, 1])
async def test_matched_session_valid_or_expired(validation, seconds):
    v = validation
    ticket = secrets.token_urlsafe(32)
    v.calls['load_session'].return_value = {'ticket': digest(ticket), 'end_time': NOW + timedelta(seconds=seconds)}
    if seconds <= 0:
        with pytest.raises(HTTPException) as raised:
            await v.operation(v.db, 7, ticket)
        assert raised.value.status_code == 401 and raised.value.detail == 'Session has expired.'
        assert v.db.committed and v.db.released and 'rollback' not in v.db.events
        v.calls['delete_session'].assert_awaited_once_with(v.db, 7)
        v.calls['refresh_session'].assert_not_awaited()
    else:
        assert await v.operation(v.db, 7, ticket) is None
        assert v.db.committed and v.db.released
        v.calls['refresh_session'].assert_awaited_once_with(v.db, 7, NOW + timedelta(hours=1))
        v.calls['delete_session'].assert_not_awaited()
    v.calls['load_session'].assert_awaited_once_with(v.db, 7)


@pytest.mark.parametrize('exists', [False, True])
async def test_no_matching_ticket_never_mutates_current_session(validation, exists):
    v = validation
    v.calls['load_session'].return_value = {'ticket': digest('other'), 'end_time': NOW} if exists else None
    with pytest.raises(HTTPException) as raised:
        await v.operation(v.db, 7, secrets.token_urlsafe(32))
    assert raised.value.status_code == 401
    assert raised.value.detail == 'Session ticket is incorrect or replaced.'
    v.calls['refresh_session'].assert_not_awaited()
    v.calls['delete_session'].assert_not_awaited()


async def test_expiration_clock_is_read_after_matching_row_lock(validation, monkeypatch):
    v = validation
    locked = False
    class Clock:
        @staticmethod
        def now(tz):
            assert locked, 'Expiration was checked before acquiring the session row lock'
            return NOW
    async def delayed_lock(*args):
        nonlocal locked
        await asyncio.sleep(0)
        locked = True
        return {'ticket': digest('sample'), 'end_time': NOW}
    monkeypatch.setattr(v.module, 'datetime', Clock)
    v.calls['load_session'].side_effect = delayed_lock
    with pytest.raises(HTTPException) as raised:
        await v.operation(v.db, 7, 'sample')
    assert raised.value.status_code == 401 and v.db.committed
    v.calls['delete_session'].assert_awaited_once()


@pytest.mark.parametrize('stage', ['load_session', 'refresh_session', 'delete_session',
                                  'lease_enter', 'commit', 'lease_exit'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_authentication_failure_and_cancellation_do_not_report_success(validation, stage, cancel):
    v = validation
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic session failure')
    if stage in v.calls:
        v.calls[stage].side_effect = error
        if stage == 'delete_session':
            v.calls['load_session'].return_value = {'ticket': digest('sample'), 'end_time': NOW}
    else:
        v.db.fail, v.db.error = stage, error
    with pytest.raises(type(error)) as raised:
        await v.operation(v.db, 7, 'sample')
    assert raised.value is error
    if stage != 'lease_enter':
        assert v.db.released
    if stage in v.calls:
        assert 'rollback' in v.db.events and not v.db.committed


@pytest.fixture
def parser(monkeypatch):
    module = load('utils.common.credential')
    function(module, 'validate_session')
    validation = AsyncMock()
    monkeypatch.setattr(module, 'validate_session', validation)
    return module.validate_api_request, validation


@pytest.mark.parametrize('authorization', ['', 'Bearer', 'Bearer ', 'Basic ignored', 'Bearer one two'])
async def test_missing_or_malformed_bearer_rejected_before_session_lookup(parser, authorization):
    parse, validation = parser
    with pytest.raises(HTTPException) as raised:
        await parse(request({'user_id': 7, 'args': {}}, authorization=authorization))
    assert raised.value.status_code == 401
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['chat', 'zoom/connect'])
async def test_protected_parser_preserves_envelope_and_uses_backend_logout_mode(parser, api, caplog):
    parse, validation = parser
    ticket = secrets.token_urlsafe(32)
    args = {} if api == 'users/logout' else {'unused': '\u0000', 'operation': 'users/login'}
    incoming = request({'user_id': 7, 'args': args, 'request_api_name': 'users/login'},
                       pool=object(), authorization='bEaReR ' + ticket)
    incoming.scope['route'] = SimpleNamespace(path='/' + api)
    with caplog.at_level(logging.INFO):
        assert await parse(incoming) == {'user_id': 7, 'args': args}
    validation.assert_awaited_once_with(incoming.app.state.pool, 7, ticket)
    assert ticket not in caplog.text


@pytest.mark.parametrize('error', [HTTPException(401, detail='Controlled rejection.'),
                                  RuntimeError('synthetic authentication failure'), asyncio.CancelledError()])
async def test_parser_does_not_accept_or_log_verified_identity_when_authentication_fails(parser, error, caplog):
    parse, validation = parser
    validation.side_effect = error
    with caplog.at_level(logging.INFO), pytest.raises(type(error)) as raised:
        await parse(request({'user_id': 7, 'args': {}}, ticket=secrets.token_urlsafe(32)))
    assert raised.value is error
    assert not any('API request accepted.' in record.getMessage() for record in caplog.records)


@pytest.mark.parametrize('body,status', [
    ({'user_id':7,'args':{}}, None),
    (b'{', 400), ([], 400),
    ({'args':{}}, 422), ({'user_id':True,'args':{}}, 422),
    ({'user_id':2**31,'args':{}}, 422), ({'user_id':7,'args':[]}, 422),
])
async def test_envelope_parsing_never_authenticates_or_changes_sessions(body, status, monkeypatch):
    module = load('utils.common.credential')
    validate = AsyncMock(side_effect=AssertionError('Envelope parsing must not authenticate'))
    monkeypatch.setattr(module, 'validate_session', validate)
    db = Database()
    incoming = request(body, pool=db)
    if status is None:
        assert await module.parse_request_envelope(incoming) == body
    else:
        with pytest.raises(HTTPException) as raised:
            await module.parse_request_envelope(incoming)
        assert raised.value.status_code == status
    validate.assert_not_awaited()
    assert not db.events
