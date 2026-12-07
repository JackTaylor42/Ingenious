import importlib
import secrets
import socket
from types import SimpleNamespace
from pathlib import Path

import pytest

from support import Database, state


def pytest_addoption(parser):
    parser.addoption('--zoom-step', type=int, choices=range(18), default=0,
                     help='Include Zoom/summary contracts through step 17; all runtime stages implemented')
    parser.addoption('--database', action='store_true', help='Use dedicated TEST_DATABASE_DSN')
    parser.addoption('--information-step', type=int, choices=range(13), default=0,
                     help='Include Information contracts through implementation step 1–12 (default: Server and Chat only)')


def pytest_collection_modifyitems(config, items):
    selected=[]; deferred=[]
    for item in items:
        zoom=item.get_closest_marker('zoom')
        if zoom and zoom.args[0]>config.getoption('--zoom-step'):
            deferred.append(item)
            continue
        stage=item.get_closest_marker('information')
        (deferred if stage and stage.args[0]>config.getoption('--information-step') else selected).append(item)
    if deferred:
        config.hook.pytest_deselected(items=deferred)
        items[:]=selected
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
def modules(request):
    names = dict(chat='handlers.chat', agent='utils.harness.agent', runners='utils.harness.runners',
                 toolbox='utils.harness.toolbox', db='utils.db.harness_db', main='main',
                 verify='utils.common.credential')
    names['users']='utils.db.users' if request.config.getoption('--information-step') or (Path(__file__).resolve().parents[1]/'utils/db/users.py').is_file() else 'utils.db.common'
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
    from zoneinfo import ZoneInfo
    return state() | dict(profile={'user_id':7,'name':'Example User'},timezone=ZoneInfo('UTC'),pool=Database(),search={})


@pytest.fixture
def database():
    return Database()
