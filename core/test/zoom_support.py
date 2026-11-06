import importlib
import json
import secrets
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from starlette.requests import Request

from support import Database

NOW = datetime(2026, 11, 6, tzinfo=UTC)


def load(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as error:
        pytest.fail(f'Missing Zoom implementation or dependency: {error.name}; see test/zoom.md', pytrace=False)


def function(module, name):
    value = getattr(module, name, None)
    assert callable(value), f'Missing implementation: {module.__name__}.{name}; see test/zoom.md'
    return value


def tokens(seconds=3600):
    return dict(access_token=secrets.token_urlsafe(24), refresh_token=secrets.token_urlsafe(24),
                access_token_expires_at=NOW + timedelta(seconds=seconds))


def credential(user_id=7, issuer='zoom', issuer_user_id='shared', seconds=3600):
    return dict(user_id=user_id, issuer=issuer, issuer_user_id=issuer_user_id,
                created_at=NOW - timedelta(days=1), **tokens(seconds))


def request(body=None, *, query=b'', app=None, method='POST'):
    raw = json.dumps(body).encode()
    async def receive():
        return dict(type='http.request', body=raw, more_body=False)
    scope = dict(type='http', method=method, path='/zoom/connect' if method=='POST' else '/oauth/zoom/callback',
                 query_string=query, headers=[], app=app or SimpleNamespace(state=SimpleNamespace()))
    return Request(scope, receive)


def freeze(monkeypatch, module):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW if tz else NOW.replace(tzinfo=None)
    monkeypatch.setattr(module, 'datetime', Clock)


def database():
    value = Database()
    value.rowcount = 1
    return value
