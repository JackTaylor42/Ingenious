import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from support import bind


@pytest.fixture
def lifetime(modules,monkeypatch,candidate):
    module=modules('main');events=[]
    controls=SimpleNamespace(open_error=None,runner_error=None)
    pool=SimpleNamespace()
    class Pool:
        def __init__(self,*args,**kwargs):
            self.arguments=(args,kwargs)
            events.append(('construct',args,kwargs))
        async def __aenter__(self):
            events.append('open')
            if controls.open_error:raise controls.open_error
            return pool
        async def __aexit__(self,*exc):events.append('close')
    def runner(*args,**kwargs):
        events.append(('runners',kwargs.get('reasoning_effort','low')))
        if controls.runner_error:raise controls.runner_error
        return dict(candidate,reasoning_effort=kwargs.get('reasoning_effort','low'))
    bind(monkeypatch,module,'AsyncConnectionPool',Pool)
    bind(monkeypatch,module,'load_runner',runner)
    monkeypatch.setenv('DATABASE_DSN','dbname=ingenious_test_not_connected')
    return SimpleNamespace(module=module,events=events,controls=controls,pool=pool)


async def test_lifespan_loads_chat_and_summary_runner_and_closes(lifetime,candidate):
    x=lifetime
    async with x.module.lifespan(x.module.app):
        assert x.module.app.state.pool is x.pool
        assert x.module.app.state.runner==dict(candidate,reasoning_effort='low')
        assert x.module.app.state.summary_runner==dict(candidate,reasoning_effort='high')
        assert x.module.app.state.chat_guards=={}
        client=x.module.app.state.zoom_client
        assert not client.is_closed
        assert 'close' not in x.events
    assert client.is_closed
    assert x.events.count(('runners','low'))==1 and x.events.count(('runners','high'))==1
    assert x.events.count('open')==1 and x.events[-1]=='close'
    args,kwargs=next(e[1:] for e in x.events if isinstance(e,tuple) and e[0]=='construct')
    assert 'dbname=ingenious_test_not_connected' in (*args,*kwargs.values())


@pytest.mark.parametrize('value',[None,'','   '])
async def test_missing_database_setting_fails_startup(lifetime,monkeypatch,value):
    if value is None:monkeypatch.delenv('DATABASE_DSN',raising=False)
    else:monkeypatch.setenv('DATABASE_DSN',value)
    with pytest.raises(Exception):
        async with lifetime.module.lifespan(lifetime.module.app):pytest.fail('Startup must fail')


@pytest.mark.parametrize('phase',['runner_error','open_error','cancel'])
async def test_lifespan_errors_and_cancellation(lifetime,phase):
    if phase!='cancel':setattr(lifetime.controls,phase,RuntimeError('startup'))
    with pytest.raises(asyncio.CancelledError if phase=='cancel' else RuntimeError):
        async with lifetime.module.lifespan(lifetime.module.app):
            if phase=='cancel':raise asyncio.CancelledError()
    if phase=='cancel':assert lifetime.events[-1]=='close'


def test_application_registration_is_direct(modules):
    from starlette.exceptions import HTTPException
    from fastapi.exceptions import RequestValidationError
    main=modules('main');app=main.app;chat=modules('chat')
    route=next(r for r in app.routes if getattr(r,'path',None)=='/chat')
    assert route.endpoint is chat.handle_chat and 'POST' in route.methods
    for error in [HTTPException,Exception]:
        assert app.exception_handlers[error] is main.process_api_http_error
    # Only manually parsed inputs belong to the application's error contract.
    from fastapi.exception_handlers import request_validation_exception_handler
    assert app.exception_handlers[RequestValidationError] is request_validation_exception_handler
