import asyncio
import copy
import inspect
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from support import assert_controlled


@pytest.mark.parametrize('args', [{}, *[{'prompt':x} for x in [None,1,False,[],{},'', ' \n\t']]])
async def test_parse_rejects_invalid_prompt(chat, args, monkeypatch):
    # Prompt validation follows the shared parser's already-recorded envelope.
    parser=AsyncMock(return_value={'user_id':7,'args':args})
    monkeypatch.setattr(chat,'validate_api_request',parser)
    with pytest.raises(Exception):
        await chat.parse_chat_input(None)
    parser.assert_awaited_once_with(None)


async def test_parse_preserves_prompt_ignores_frontend_overrides(chat, monkeypatch):
    body = {'user_id':7,'request_id':999,'model':'ignored','apiKey':'ignored',
            'args':{'prompt':'  hello 世界\n','timezone':'UTC','provider':'ignored','systemPrompt':'ignored'}}
    before = copy.deepcopy(body)
    monkeypatch.setattr(chat,'validate_api_request',AsyncMock(return_value=body))
    parsed = await chat.parse_chat_input(None)
    assert parsed['user_id']==7 and parsed['args']['prompt']=='  hello 世界\n'
    assert str(parsed['args']['timezone'])=='UTC' and set(parsed['args'])=={'prompt','timezone'}
    assert body == before


def test_lock_is_synchronous_and_does_not_replace_owner(chat):
    guards = {}
    assert not inspect.iscoroutinefunction(chat.lock_user)
    assert chat.lock_user(guards,7,41) is True
    assert chat.lock_user(guards,7,42) is False
    assert chat.lock_user(guards,8,43) is True
    assert guards == {7:41,8:43}


@pytest.mark.parametrize('guards,user,owner,expected', [({7:41},7,41,True),
    ({7:41},7,42,False), ({7:41},7,None,False), ({},7,41,False)])
def test_release_only_matching_owner(chat, guards, user, owner, expected):
    before = dict(guards)
    assert not inspect.iscoroutinefunction(chat.release_user)
    assert chat.release_user(guards,user,owner) is expected
    assert guards == ({} if expected else before)


@pytest.mark.parametrize('status', [400,404,405,409,422,500])
@pytest.mark.parametrize('recorded', [False,True])
@pytest.mark.parametrize('detail', ['First controlled explanation.', 'Another controlled explanation.'])
async def test_http_errors_preserve_status_detail_headers(modules, caplog, status, recorded, detail):
    from starlette.exceptions import HTTPException
    from starlette.requests import Request
    request = Request({'type':'http','method':'POST','path':'/chat','headers':[], 'state':{}})
    if recorded:
        request.state.request_id = 41
    headers = {'Allow':'POST'} if status == 405 else None
    # One status can describe different API failures without changing global routing.
    error = HTTPException(status, detail=detail, headers=headers)
    with caplog.at_level('ERROR'):
        response = await modules('main').process_api_http_error(request,error)
    assert response.status_code == status and json.loads(response.body) == {'detail':detail}
    if headers:
        assert response.headers['allow'] == 'POST'
    # Diagnostics use fixed text rather than arbitrary HTTP detail content.
    assert detail not in caplog.text and caplog.records
    record = caplog.records[-1]
    assert record.status_code == status and record.exc_info is None
    assert getattr(record,'request_id',None) == (41 if recorded else None)


@pytest.mark.parametrize('recorded', [False,True])
async def test_unexpected_errors_are_controlled_500(modules, canary, caplog, recorded):
    from starlette.requests import Request
    request = Request({'type':'http','method':'POST','path':'/chat','headers':[], 'state':{}})
    if recorded:
        request.state.request_id = 41
    with caplog.at_level('ERROR'):
        response = await modules('main').process_api_http_error(request,RuntimeError(canary))
    assert response.status_code == 500
    assert json.loads(response.body) == {'detail':'Internal server error.'}
    assert_controlled(response.body,canary)
    assert canary in caplog.text
    record = caplog.records[-1]
    assert record.status_code == 500 and record.exc_info[0] is RuntimeError
    assert getattr(record,'request_id',None) == (41 if recorded else None)


@pytest.mark.parametrize('failure', ['pool', 'connection', 'unknown-state', 'other-state'])
async def test_database_error_boundary_preserves_class_and_controls_response(modules, caplog, canary, failure):
    from psycopg import OperationalError
    from psycopg.errors import ConnectionFailure, SerializationFailure
    from psycopg_pool import PoolTimeout
    from starlette.requests import Request
    error = {'pool': PoolTimeout, 'connection': ConnectionFailure,
             'unknown-state': OperationalError, 'other-state': SerializationFailure}[failure](canary)
    request = Request({'type':'http','method':'POST','path':'/tasks/list','headers':[], 'state':{'request_id':41}})
    response = await modules('main').process_api_http_error(request, error)
    unavailable = failure != 'other-state'
    assert response.status_code == (503 if unavailable else 500)
    assert json.loads(response.body) == {'detail':'Database is unavailable.' if unavailable else 'Internal server error.'}
    assert_controlled(response.body, canary)
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.error_type == type(error).__name__ and record.request_id == 41
    if unavailable:
        assert record.exc_info is None
        assert_controlled(caplog.text, canary)
