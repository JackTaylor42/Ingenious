"""Step 16: explicit endpoint registration and real common request parsing."""
import secrets
from unittest.mock import AsyncMock

import pytest

from information_support import patch_dependency, response
from summary_support import TIMEZONE, function, load
from support import Database, asgi_call

pytestmark = pytest.mark.zoom(16)


def test_manual_summary_is_registered_once_as_post_with_empty_204():
    main = load('main')
    handler = function(load('handlers.meetings'), 'handle_generate_meeting_summary')
    matches = [route for route in main.app.routes if getattr(route, 'path', None) == '/meetings/summary']
    assert len(matches) == 1 and matches[0].endpoint is handler
    assert matches[0].methods == {'POST'} and matches[0].status_code == 204


@pytest.mark.parametrize('body,status', [
    (b'{', 400), ({}, 422), ({'user_id': True, 'args': {'meeting_id': 31, 'timezone': TIMEZONE}}, 422),
    ({'user_id': 7, 'args': []}, 422), ({'user_id': 7, 'args': {'timezone': TIMEZONE}}, 422),
    ({'user_id': 7, 'args': {'meeting_id': True, 'timezone': TIMEZONE}}, 422),
    ({'user_id': 7, 'args': {'meeting_id': 31}}, 422),
    ({'user_id': 7, 'args': {'meeting_id': 31, 'timezone': None}}, 422),
    ({'user_id': 7, 'args': {'meeting_id': 31, 'timezone': 'Unknown/Timezone'}}, 422),
])
async def test_registered_summary_uses_real_parser_and_rejects_before_model(body, status, monkeypatch):
    handler = load('handlers.meetings')
    function(handler, 'handle_generate_meeting_summary')
    main = load('main')
    pool = Database()
    monkeypatch.setattr(main.app.state, 'pool', pool, raising=False)
    verify = load('utils.common.credential')
    function(verify, 'validate_session')
    patch_dependency(monkeypatch, verify, 'validate_session', AsyncMock())
    runner = AsyncMock(side_effect=AssertionError('Invalid request reached the model'))
    patch_dependency(monkeypatch, handler, 'run_summary_agent', runner)
    actual, reply = response(await asgi_call(main.app, body, path='/meetings/summary',
                                                 headers={'Authorization':'Bearer '+secrets.token_urlsafe(32)}))
    assert actual == status and set(reply) == {'detail'}
    runner.assert_not_awaited()
    assert not any('insert into tasks' in sql.lower() or 'insert into messages' in sql.lower() for sql, _ in pool.calls)


@pytest.mark.parametrize('method,expected', [('GET', 405), ('PUT', 405)])
async def test_registered_summary_preserves_method_errors(method, expected):
    function(load('handlers.meetings'), 'handle_generate_meeting_summary')
    main = load('main')
    assert response(await asgi_call(main.app, {}, path='/meetings/summary', method=method))[0] == expected
