"""Shared request construction and generated credentials for session contracts."""

import hashlib
import importlib
import json
import secrets
from datetime import UTC, datetime, timedelta
from functools import cache
from types import SimpleNamespace

import pytest
from starlette.requests import Request


NOW = datetime(2026, 11, 9, 12, tzinfo=UTC)


def load(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as error:
        pytest.fail(f'Session implementation pending: {error.name}; see test/session.md', pytrace=False)


def function(module, name):
    value = getattr(module, name, None)
    if not callable(value):
        pytest.fail(f'Session implementation pending: {module.__name__}.{name}; see test/session.md', pytrace=False)
    return value


def request(body, pool=None, ticket=None, authorization=None):
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    headers = [] if ticket is None else [(b'authorization', ('Bearer ' + ticket).encode())]
    if authorization is not None:
        headers = [(b'authorization', authorization.encode())]
    async def receive():
        return dict(type='http.request', body=raw, more_body=False)
    return Request(dict(type='http', method='POST', path='/session-contract', route=SimpleNamespace(path='/session-contract'), headers=headers,
                        state={}, app=SimpleNamespace(state=SimpleNamespace(pool=pool))), receive)


def freeze(monkeypatch, module, instant=NOW):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return instant if tz else instant.replace(tzinfo=None)
    monkeypatch.setattr(module, 'datetime', Clock)


def digest(ticket):
    return hashlib.sha256(ticket.encode()).hexdigest()


async def session_headers(pool, user_id):
    ticket = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    async with pool.connection() as connection:
        await load('utils.db.sessions').upsert_session(connection, user_id, digest(ticket),
                                                      now, now + timedelta(hours=1))
    return {'Authorization': 'Bearer ' + ticket}


@cache
def password_hash():
    salt = secrets.token_bytes(16)
    result = hashlib.scrypt(secrets.token_urlsafe(12).encode(), salt=salt,
                            n=131072, r=8, p=1, dklen=64, maxmem=268435456)
    return f'scrypt$131072$8$1${salt.hex()}${result.hex()}'
