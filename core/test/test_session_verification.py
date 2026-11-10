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
    module = load('utils.verify.verify')
    operation = function(module, 'validate_session')
    freeze(monkeypatch, module)
    calls = {}
    for name, result in [('load_session', {'end_time': NOW + timedelta(seconds=1)}),
                         ('check_session', False), ('refresh_session', None), ('delete_session', 1)]:
        calls[name] = AsyncMock(return_value=result)
        monkeypatch.setattr(module, name, calls[name])
    return SimpleNamespace(module=module, operation=operation, db=Database(), calls=calls)


@pytest.mark.parametrize('logout', [False, True])
@pytest.mark.parametrize('seconds', [-1, 0, 1])
async def test_matched_session_valid_expired_and_logout(validation, seconds, logout):
    v = validation
    ticket = secrets.token_urlsafe(32)
    v.calls['load_session'].return_value = {'end_time': NOW + timedelta(seconds=seconds)}
    if seconds <= 0:
        with pytest.raises(HTTPException) as raised:
            await v.operation(v.db, 7, ticket, logout=logout)
        assert raised.value.status_code == 401
        assert ('already logged out' in raised.value.detail.lower()) is logout
        assert v.db.committed and v.db.released and 'rollback' not in v.db.events
    else:
        assert await v.operation(v.db, 7, ticket, logout=logout) is None
        assert v.db.committed and v.db.released
    v.calls['load_session'].assert_awaited_once_with(v.db, 7, digest(ticket))
    v.calls['check_session'].assert_not_awaited()
    if seconds <= 0 or logout:
        v.calls['delete_session'].assert_awaited_once_with(v.db, 7, digest(ticket))
        v.calls['refresh_session'].assert_not_awaited()
    else:
        v.calls['refresh_session'].assert_awaited_once_with(v.db, 7, digest(ticket), NOW + timedelta(hours=1))
        v.calls['delete_session'].assert_not_awaited()


@pytest.mark.parametrize('logout', [False, True])
@pytest.mark.parametrize('exists', [False, True])
async def test_no_matching_ticket_never_mutates_current_session(validation, logout, exists):
    v = validation
    ticket = secrets.token_urlsafe(32)
    v.calls['load_session'].return_value = None
    v.calls['check_session'].return_value = exists
    with pytest.raises(HTTPException) as raised:
        await v.operation(v.db, 7, ticket, logout=logout)
    assert raised.value.status_code == 401 and ticket not in raised.value.detail
    assert ('already logged out' in raised.value.detail.lower()) is (logout and not exists)
    v.calls['refresh_session'].assert_not_awaited()
    v.calls['delete_session'].assert_not_awaited()
    if logout:
        v.calls['check_session'].assert_awaited_once_with(v.db, 7)
    else:
        v.calls['check_session'].assert_not_awaited()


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
        return {'end_time': NOW}
    monkeypatch.setattr(v.module, 'datetime', Clock)
    v.calls['load_session'].side_effect = delayed_lock
    with pytest.raises(HTTPException) as raised:
        await v.operation(v.db, 7, secrets.token_urlsafe(32))
    assert raised.value.status_code == 401 and v.db.committed
    v.calls['delete_session'].assert_awaited_once()


@pytest.mark.parametrize('stage', ['load_session', 'check_session', 'refresh_session', 'delete_session',
                                  'lease_enter', 'commit', 'lease_exit'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_authentication_failure_and_cancellation_do_not_report_success(validation, stage, cancel):
    v = validation
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic session failure')
    if stage in v.calls:
        v.calls[stage].side_effect = error
        if stage == 'check_session':
            v.calls['load_session'].return_value = None
        if stage == 'delete_session':
            v.calls['load_session'].return_value = {'end_time': NOW}
    else:
        v.db.fail, v.db.error = stage, error
    with pytest.raises(type(error)) as raised:
        await v.operation(v.db, 7, secrets.token_urlsafe(32), logout=stage == 'check_session')
    assert raised.value is error
    if stage != 'lease_enter':
        assert v.db.released
    if stage in v.calls:
        assert 'rollback' in v.db.events and not v.db.committed


@pytest.fixture
def parser(monkeypatch):
    module = load('utils.verify.verify')
    function(module, 'validate_session')
    validation = AsyncMock()
    monkeypatch.setattr(module, 'validate_session', validation)
    return module.parse_api_request, validation


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('length', [8, 20])
async def test_public_parser_accepts_boundaries_without_identity_or_ticket(parser, api, length, caplog):
    parse, validation = parser
    password = secrets.token_hex(10)[:length]
    args = dict(user_name='', password=password, first_name='', last_name='')
    incoming = request({'args': args, 'user_id': {'untrusted': True}})
    with caplog.at_level(logging.INFO):
        assert await parse(incoming, api) == {'args': args}
    validation.assert_not_awaited()
    assert UUID(incoming.state.request_id)
    assert password not in caplog.text
    records = [record for record in caplog.records if getattr(record, 'operation', None) == api]
    assert len(records) == 1 and not hasattr(records[0], 'user_id')


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('field,value', [
    ('password', None), ('password', 12345678), ('password', True), ('password', []), ('password', {}),
    ('password', 'short'), ('password', 'x' * 21),
    *[('password', 'x' * 8 + character) for character in [' ', '\t', '\n', '\r', '\u00a0', '\u2003']],
    ('password', 'x' * 8 + '\ud800'),
    ('user_name', None), ('user_name', 7), ('user_name', True), ('user_name', []), ('user_name', {}),
    ('user_name', 'x' * 31), ('user_name', '\u0130' * 16),
])
async def test_public_parser_rejects_bad_credentials_without_authentication(parser, api, field, value):
    parse, validation = parser
    args = dict(user_name='account', password=secrets.token_hex(8)) | {field: value}
    with pytest.raises(HTTPException) as raised:
        await parse(request({'args': args}), api)
    assert raised.value.status_code == 422 and isinstance(raised.value.detail, str)
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('field', ['user_name', 'password'])
async def test_public_parser_rejects_missing_credentials(parser, api, field):
    parse, validation = parser
    args = dict(user_name='account', password=secrets.token_hex(8))
    args.pop(field)
    with pytest.raises(HTTPException) as raised:
        await parse(request({'args': args}), api)
    assert raised.value.status_code == 422
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('body,status', [(b'{', 400), (b'\xff', 400), (None, 422), ([], 422),
                                        ({}, 422), ({'args':None}, 422), ({'args':[]}, 422)])
async def test_public_parser_rejects_malformed_body_and_args_without_database(parser, api, body, status):
    parse, validation = parser
    incoming = request(body)
    with pytest.raises(HTTPException) as raised:
        await parse(incoming, api)
    assert raised.value.status_code == status and UUID(incoming.state.request_id)
    validation.assert_not_awaited()


@pytest.mark.parametrize('name', ['', 'x' * 30, '\u0130' * 15])
async def test_username_limit_applies_after_lowercasing(parser, name):
    parse, validation = parser
    args = dict(user_name=name, password=secrets.token_hex(8))
    assert await parse(request({'args': args}), 'users/login') == {'args': args}
    validation.assert_not_awaited()


@pytest.mark.parametrize('authorization', ['', 'Bearer', 'Bearer ', 'Basic ignored', 'Bearer one two'])
async def test_missing_or_malformed_bearer_rejected_before_session_lookup(parser, authorization):
    parse, validation = parser
    with pytest.raises(HTTPException) as raised:
        await parse(request({'user_id': 7, 'args': {}}, authorization=authorization), 'chat')
    assert raised.value.status_code == 401
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['chat', 'zoom/connect', 'users/logout'])
async def test_protected_parser_preserves_envelope_and_uses_backend_logout_mode(parser, api, caplog):
    parse, validation = parser
    ticket = secrets.token_urlsafe(32)
    args = {} if api == 'users/logout' else {'unused': '\u0000', 'operation': 'users/login'}
    incoming = request({'user_id': 7, 'args': args, 'request_api_name': 'users/login'},
                       pool=object(), authorization='bEaReR ' + ticket)
    with caplog.at_level(logging.INFO):
        assert await parse(incoming, api) == {'user_id': 7, 'args': args}
    validation.assert_awaited_once_with(incoming.app.state.pool, 7, ticket, logout=api == 'users/logout')
    assert ticket not in caplog.text


async def test_logout_nonempty_args_rejected_before_authentication_or_deletion(parser):
    parse, validation = parser
    with pytest.raises(HTTPException) as raised:
        await parse(request({'user_id': 7, 'args': {'unexpected': True}}, ticket=secrets.token_urlsafe(32)), 'users/logout')
    assert raised.value.status_code == 422
    validation.assert_not_awaited()


@pytest.mark.parametrize('error', [HTTPException(401, detail='Controlled rejection.'),
                                  RuntimeError('synthetic authentication failure'), asyncio.CancelledError()])
async def test_parser_does_not_accept_or_log_verified_identity_when_authentication_fails(parser, error, caplog):
    parse, validation = parser
    validation.side_effect = error
    with caplog.at_level(logging.INFO), pytest.raises(type(error)) as raised:
        await parse(request({'user_id': 7, 'args': {}}, ticket=secrets.token_urlsafe(32)), 'chat')
    assert raised.value is error
    assert not any(getattr(record, 'operation', None) == 'chat' for record in caplog.records)
