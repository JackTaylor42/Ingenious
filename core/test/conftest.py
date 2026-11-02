import importlib
import secrets
import socket
from types import SimpleNamespace

import pytest

from support import Database, state


def pytest_addoption(parser):
    parser.addoption('--database', action='store_true', help='Use dedicated TEST_DATABASE_DSN')


def pytest_collection_modifyitems(config, items):
    if not config.getoption('--database'):
        for item in items:
            if 'database' in item.keywords:
                item.add_marker(pytest.mark.skip(reason='Requires --database and TEST_DATABASE_DSN'))


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch, request):
    if 'database' not in request.keywords:
        def forbidden(*args, **kwargs):
            raise AssertionError('Unexpected real network access in an offline contract test')
        monkeypatch.setattr(socket.socket, 'connect', forbidden)
        monkeypatch.setattr(socket.socket, 'connect_ex', forbidden)


@pytest.fixture
def modules():
    names = dict(chat='handlers.chat', agent='harness.agent', runners='harness.runners',
                 toolbox='harness.toolbox', db='db.harness_db', common='db.common', main='main')
    def load(name):
        try:
            return importlib.import_module(names[name])
        except ModuleNotFoundError as error:
            pytest.fail(f'Missing implementation or dependency: {error.name}; see test/plan.md', pytrace=False)
    return load


@pytest.fixture
def chat(modules):
    return modules('chat')


@pytest.fixture
def messages():
    return importlib.import_module('langchain_core.messages')


@pytest.fixture
def canary():
    return secrets.token_urlsafe(24)


@pytest.fixture
def candidate(canary):
    return dict(model_provider='groq', model='test-model', max_tokens=4192,
                max_retries=0, weight=0.1, api_key_env='INGENIOUS_TEST_KEY', api_key=canary)


@pytest.fixture
def request_state():
    return state()


@pytest.fixture
def database():
    return Database()
