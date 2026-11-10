import asyncio
import logging
from uuid import UUID
import secrets
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from psycopg import OperationalError
from psycopg.errors import ForeignKeyViolation
from psycopg_pool import PoolTimeout

from session_support import NOW, digest, freeze, function, load, password_hash, request
from support import Database


@pytest.fixture
def account(monkeypatch):
    module = load('handlers.users')
    for name in ('handle_create_user', 'handle_login_user', 'handle_logout_user'):
        function(module, name)
    freeze(monkeypatch, module)
    db, calls = Database(), {}
    password = secrets.token_hex(8)
    args = dict(user_name='MiXeD', first_name='FiRsT', last_name='LaSt', password=password)
    for name, result in [('parse_api_request', {'args': args}), ('insert_user', 7),
                         ('load_user_login', {'user_id': 7, 'password_hash': password_hash()}), ('upsert_session', None)]:
        calls[name] = AsyncMock(return_value=result)
        monkeypatch.setattr(module, name, calls[name])
    calls['hash_password'] = Mock(return_value=password_hash())
    calls['verify_password'] = Mock(return_value=True)
    for name in ('hash_password', 'verify_password'):
        monkeypatch.setattr(module, name, calls[name])
    offloads = []
    async def offload(operation, *values):
        assert db.events.count('lease_enter') == db.events.count('lease_exit')
        offloads.append(operation)
        return operation(*values)
    monkeypatch.setattr(module.asyncio, 'to_thread', offload)
    incoming = request({'args': args}, pool=db)
    incoming.json = AsyncMock(return_value={'args': args})
    return SimpleNamespace(module=module, db=db, args=args, calls=calls, incoming=incoming, offloads=offloads)


async def test_create_normalizes_names_hashes_off_loop_and_commits_without_login(account):
    a = account
    assert await a.module.handle_create_user(a.incoming) == {'user_id': 7}
    a.calls['parse_api_request'].assert_not_awaited()
    a.calls['hash_password'].assert_called_once_with(a.args['password'])
    a.calls['insert_user'].assert_awaited_once_with(a.db, 'mixed', 'first', 'last', password_hash(), NOW)
    assert a.offloads == [a.calls['hash_password']] and a.db.committed and a.db.released
    a.calls['upsert_session'].assert_not_awaited()
    a.calls['load_user_login'].assert_not_awaited()


async def test_create_duplicate_username_is_controlled_conflict_without_session(account):
    a = account
    a.calls['insert_user'].return_value = None
    with pytest.raises(HTTPException) as raised:
        await a.module.handle_create_user(a.incoming)
    assert raised.value.status_code == 409 and a.db.released
    a.calls['upsert_session'].assert_not_awaited()


@pytest.mark.parametrize('field', ['first_name', 'last_name'])
@pytest.mark.parametrize('value', [None, 7, False, [], {}])
async def test_create_bad_name_types_reject_before_hashing_or_sql(account, field, value):
    a = account
    a.args[field] = value
    with pytest.raises(HTTPException) as raised:
        await a.module.handle_create_user(a.incoming)
    assert raised.value.status_code == 422
    a.calls['hash_password'].assert_not_called()
    assert not a.db.events


@pytest.mark.parametrize('field', ['first_name', 'last_name'])
async def test_create_missing_name_rejects_before_hashing(account, field):
    a = account
    a.args.pop(field)
    with pytest.raises(HTTPException) as raised:
        await a.module.handle_create_user(a.incoming)
    assert raised.value.status_code == 422
    a.calls['hash_password'].assert_not_called()


async def test_create_preserves_existing_empty_name_contract(account):
    a = account
    a.args.update(user_name='', first_name='', last_name='')
    assert await a.module.handle_create_user(a.incoming) == {'user_id': 7}
    assert a.calls['insert_user'].await_args.args[1:4] == ('', '', '')


async def test_login_returns_ticket_only_after_upsert_commits(account, monkeypatch):
    a = account
    ticket = secrets.token_urlsafe(32)
    generation = Mock(return_value=ticket)
    monkeypatch.setattr(a.module.secrets, 'token_urlsafe', generation)
    result = await a.module.handle_login_user(a.incoming)
    a.calls['parse_api_request'].assert_not_awaited()
    a.calls['load_user_login'].assert_awaited_once_with(a.db, 'mixed')
    a.calls['verify_password'].assert_called_once_with(a.args['password'], password_hash())
    a.calls['upsert_session'].assert_awaited_once_with(a.db, 7, digest(ticket), NOW, NOW + timedelta(hours=1))
    generation.assert_called_once_with(32)
    assert result == dict(user_id=7, ticket=ticket, end_time=NOW + timedelta(hours=1))
    assert a.db.events.count('commit') == 2 and a.db.released
    assert a.offloads == [a.calls['verify_password']]
    a.calls['insert_user'].assert_not_awaited()


@pytest.mark.parametrize('reason', ['unknown', 'mismatch'])
async def test_invalid_login_is_401_without_creating_or_replacing_session(account, reason):
    a = account
    if reason == 'unknown':
        a.calls['load_user_login'].return_value = None
    else:
        a.calls['verify_password'].return_value = False
    with pytest.raises(HTTPException) as raised:
        await a.module.handle_login_user(a.incoming)
    assert raised.value.status_code == 401 and isinstance(raised.value.detail, str)
    assert a.args['password'] not in raised.value.detail
    a.calls['upsert_session'].assert_not_awaited()
    if reason == 'unknown':
        a.calls['verify_password'].assert_not_called()


@pytest.mark.parametrize('state', ['valid', 'expired', 'missing', 'mismatch'])
async def test_logout_checks_and_deletes_only_matching_ticket(account, monkeypatch, state):
    a = account
    ticket = secrets.token_urlsafe(32)
    row = None if state == 'missing' else dict(
        ticket=digest('other') if state == 'mismatch' else digest(ticket),
        end_time=NOW + timedelta(seconds=-1 if state == 'expired' else 1),
    )
    lookup, delete = AsyncMock(return_value=row), AsyncMock(return_value=1)
    monkeypatch.setattr(a.module, 'load_session', lookup)
    monkeypatch.setattr(a.module, 'delete_session', delete)
    incoming = request({'user_id': 7, 'args': {}}, pool=a.db, ticket=ticket)
    if state == 'valid':
        response = await a.module.handle_logout_user(incoming)
        assert response.status_code == 204 and response.body == b''
    else:
        with pytest.raises(HTTPException) as raised:
            await a.module.handle_logout_user(incoming)
        assert raised.value.status_code == 401
        assert raised.value.detail == ('Session ticket is incorrect or replaced.' if state == 'mismatch'
                                       else 'User is already logged out.')
    lookup.assert_awaited_once_with(a.db, 7)
    a.calls['parse_api_request'].assert_not_awaited()
    if state in {'valid', 'expired'}:
        delete.assert_awaited_once_with(a.db, 7)
        assert a.db.committed and 'rollback' not in a.db.events
    else:
        delete.assert_not_awaited()


@pytest.mark.parametrize('body,authorization,status', [
    (b'{', '', 400), ([], '', 422),
    ({'user_id': True, 'args': {}}, '', 422),
    ({'user_id': 2**31, 'args': {}}, '', 422),
    ({'user_id': 7, 'args': []}, '', 422),
    ({'user_id': 7, 'args': {'unexpected': True}}, 'Bearer sample', 422),
    ({'user_id': 7, 'args': {}}, '', 401),
    ({'user_id': 7, 'args': {}}, 'Basic sample', 401),
])
async def test_logout_input_rejected_before_database(account, body, authorization, status):
    with pytest.raises(HTTPException) as raised:
        await account.module.handle_logout_user(request(body, pool=account.db, authorization=authorization))
    assert raised.value.status_code == status and not account.db.events
    if status == 401:
        assert raised.value.detail == 'User is already logged out.'


@pytest.mark.parametrize('handler', ['handle_create_user', 'handle_login_user', 'handle_logout_user'])
@pytest.mark.parametrize('failure', ['http', 'database', 'pool', 'unexpected', 'cancel'])
async def test_handlers_preserve_parser_errors_and_control_database_unavailability(account, handler, failure):
    a = account
    error = {'http': HTTPException(401, detail='Controlled rejection.'),
             'database': OperationalError('synthetic connection failure'), 'pool': PoolTimeout('synthetic pool failure'),
             'unexpected': RuntimeError('synthetic parser failure'), 'cancel': asyncio.CancelledError()}[failure]
    a.incoming.json.side_effect = error
    if failure in {'database', 'pool'}:
        with pytest.raises(HTTPException) as raised:
            await getattr(a.module, handler)(a.incoming)
        assert raised.value.status_code == 503
    else:
        with pytest.raises(type(error)) as raised:
            await getattr(a.module, handler)(a.incoming)
        assert raised.value is error
    assert not a.db.events and not a.offloads


@pytest.mark.parametrize('stage', ['hash_password', 'insert_user', 'verify_password', 'load_user_login', 'upsert_session'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_handler_work_failure_does_not_return_success_or_leave_lease(account, stage, cancel):
    a = account
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic account failure')
    a.calls[stage].side_effect = error
    handler = a.module.handle_create_user if stage in {'hash_password', 'insert_user'} else a.module.handle_login_user
    with pytest.raises(type(error)) as raised:
        await handler(a.incoming)
    assert raised.value is error
    assert a.db.events.count('lease_enter') == a.db.events.count('lease_exit')
    if stage in {'insert_user', 'load_user_login', 'upsert_session'}:
        assert 'rollback' in a.db.events


@pytest.mark.parametrize('handler', ['handle_create_user', 'handle_login_user'])
@pytest.mark.parametrize('phase', ['lease_enter', 'commit', 'lease_exit'])
async def test_account_connection_boundaries_cannot_report_success(account, handler, phase):
    a = account
    a.db.fail = phase
    with pytest.raises(RuntimeError):
        await getattr(a.module, handler)(a.incoming)
    if phase != 'lease_enter':
        assert a.db.released


@pytest.mark.parametrize('phase', ['lease_enter', 'commit', 'lease_exit'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_login_write_transaction_failure_does_not_return_new_ticket(account, phase, cancel):
    a = account
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic session save failure')
    def verified(*args):
        a.db.fail, a.db.error = phase, error
        return True
    a.calls['verify_password'].side_effect = verified
    with pytest.raises(type(error)) as raised:
        await a.module.handle_login_user(a.incoming)
    assert raised.value is error
    assert a.db.events.count('commit') == (1 if phase == 'lease_enter' else 2)
    if phase != 'lease_enter':
        assert a.db.released


@pytest.mark.parametrize('handler', ['handle_create_user', 'handle_login_user', 'handle_logout_user'])
async def test_handler_parser_non_connection_operational_error_propagates(account, handler):
    a = account
    class Failure(OperationalError):
        sqlstate = '40001'
    error = Failure('synthetic non-connection failure')
    a.incoming.json.side_effect = error
    with pytest.raises(Failure) as raised:
        await getattr(a.module, handler)(a.incoming)
    assert raised.value is error and not a.db.events


@pytest.mark.parametrize('connection_error', [True, False])
@pytest.mark.parametrize('stage', ['insert_user', 'upsert_session'])
async def test_only_connection_operational_errors_become_503(account, stage, connection_error):
    a = account
    class Failure(OperationalError):
        sqlstate = '08006' if connection_error else '40001'
    error = Failure('synthetic operational failure')
    a.calls[stage].side_effect = error
    handler = a.module.handle_create_user if stage == 'insert_user' else a.module.handle_login_user
    with pytest.raises(HTTPException if connection_error else Failure) as raised:
        await handler(a.incoming)
    if connection_error:
        assert raised.value.status_code == 503
    else:
        assert raised.value is error
    assert 'rollback' in a.db.events


@pytest.mark.parametrize('constraint', ['sessions_user_id_fkey', 'unrelated_constraint'])
async def test_login_deleted_account_is_401_but_other_foreign_key_failure_propagates(account, constraint):
    a = account
    class Failure(ForeignKeyViolation):
        @property
        def diag(self):
            return SimpleNamespace(constraint_name=constraint)
    error = Failure('synthetic foreign key failure')
    a.calls['upsert_session'].side_effect = error
    with pytest.raises(HTTPException if constraint == 'sessions_user_id_fkey' else Failure) as raised:
        await a.module.handle_login_user(a.incoming)
    if constraint == 'sessions_user_id_fkey':
        assert raised.value.status_code == 401
    else:
        assert raised.value is error
    assert 'rollback' in a.db.events


@pytest.mark.parametrize('route,handler,status', [('create', 'handle_create_user', 201),
                                               ('login', 'handle_login_user', 200), ('logout', 'handle_logout_user', 204)])
def test_account_routes_registered_explicitly_once(route, handler, status):
    main, users = load('main'), load('handlers.users')
    endpoint = function(users, handler)
    matches = [item for item in main.app.routes if getattr(item, 'path', None) == '/users/' + route]
    assert len(matches) == 1 and matches[0].endpoint is endpoint
    assert matches[0].methods == {'POST'} and matches[0].status_code == status


@pytest.fixture
def public_account(account):
    async def invoke(incoming, api):
        incoming.scope['app'] = account.incoming.app
        return await getattr(account.module, 'handle_create_user' if api == 'users/create' else 'handle_login_user')(incoming)
    return invoke, account.calls['parse_api_request']

@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('length', [8, 20])
async def test_public_handler_accepts_boundaries_without_identity_or_ticket(public_account, api, length, caplog):
    parse, validation = public_account
    password = secrets.token_hex(10)[:length]
    args = dict(user_name='', password=password, first_name='', last_name='')
    incoming = request({'args': args, 'user_id': {'untrusted': True}})
    with caplog.at_level(logging.INFO):
        await parse(incoming, api)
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
async def test_public_handler_rejects_bad_credentials_without_authentication(public_account, api, field, value):
    parse, validation = public_account
    args = dict(user_name='account', password=secrets.token_hex(8)) | {field: value}
    with pytest.raises(HTTPException) as raised:
        await parse(request({'args': args}), api)
    assert raised.value.status_code == 422 and isinstance(raised.value.detail, str)
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('field', ['user_name', 'password'])
async def test_public_handler_rejects_missing_credentials(public_account, api, field):
    parse, validation = public_account
    args = dict(user_name='account', password=secrets.token_hex(8))
    args.pop(field)
    with pytest.raises(HTTPException) as raised:
        await parse(request({'args': args}), api)
    assert raised.value.status_code == 422
    validation.assert_not_awaited()


@pytest.mark.parametrize('api', ['users/create', 'users/login'])
@pytest.mark.parametrize('body,status', [(b'{', 400), (b'\xff', 400), (None, 422), ([], 422),
                                        ({}, 422), ({'args':None}, 422), ({'args':[]}, 422)])
async def test_public_handler_rejects_malformed_body_and_args_without_database(public_account, api, body, status):
    parse, validation = public_account
    incoming = request(body)
    with pytest.raises(HTTPException) as raised:
        await parse(incoming, api)
    assert raised.value.status_code == status and UUID(incoming.state.request_id)
    validation.assert_not_awaited()


@pytest.mark.parametrize('name', ['', 'x' * 30, '\u0130' * 15])
async def test_public_username_limit_applies_after_lowercasing(public_account, name):
    parse, validation = public_account
    args = dict(user_name=name, password=secrets.token_hex(8))
    await parse(request({'args': args}), 'users/login')
    validation.assert_not_awaited()
