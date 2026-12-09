"""Check DeepSeek model construction and owned transport cleanup."""

import asyncio
import copy
from types import SimpleNamespace

import pytest

from support import bind


@pytest.fixture
def construction(modules, monkeypatch):
    import httpx
    module = modules('agent')
    made, calls = [], []
    controls = SimpleNamespace(stage=None, error=RuntimeError('construction failed'), close_error=False)

    class AsyncClient(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            if controls.stage == 'async_client':
                raise controls.error
            super().__init__(transport=httpx.MockTransport(lambda request: httpx.Response(200)), **kwargs)
            self.closes = 0
            made.append(self)

        async def aclose(self):
            self.closes += 1
            await super().aclose()
            if controls.close_error:
                raise RuntimeError('close failed')

    def model(**kwargs):
        calls.append(kwargs)
        if controls.stage == 'model':
            raise controls.error
        return SimpleNamespace()

    graph = object()

    def agent(**kwargs):
        if controls.stage == 'agent':
            raise controls.error
        return graph

    monkeypatch.setattr(httpx, 'AsyncClient', AsyncClient)
    bind(monkeypatch, module, 'init_chat_model', model)
    bind(monkeypatch, module, 'create_agent', agent)
    return SimpleNamespace(module=module, made=made, calls=calls, controls=controls, graph=graph)


@pytest.mark.parametrize('effort', ['low', 'high'])
async def test_configured_model_uses_owned_async_client(construction, candidate, effort):
    candidate.update(model_provider='openai', model='deepseek-flash',
                     base_url='https://api.deepseek.com', reasoning_effort=effort,
                     use_responses_api=True)
    before = copy.deepcopy(candidate)
    agent, client = await construction.module.build_agent(candidate, 'Fixed prompt', [])
    assert agent is construction.graph and candidate == before
    options = construction.calls[0]
    assert options['model_provider'] == 'openai' and options['model'] == 'deepseek-flash'
    assert options['base_url'] == 'https://api.deepseek.com'
    assert options['reasoning_effort'] == effort and options['use_responses_api'] is True
    assert options['http_async_client'] is client
    assert 'http_client' not in options
    assert 'weight' not in options and 'api_key_env' not in options
    await client.aclose()


@pytest.mark.parametrize('stage', ['model', 'agent'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_failed_construction_closes_clients(construction, candidate, stage, cancel):
    construction.controls.stage = stage
    error = asyncio.CancelledError() if cancel else RuntimeError('original failure')
    construction.controls.error = error
    with pytest.raises(type(error)) as raised:
        await construction.module.build_agent(candidate, 'Fixed prompt', [])
    assert raised.value is error
    assert all(client.closes == 1 for client in construction.made)


async def test_close_failure_does_not_hide_construction_failure(construction, candidate):
    construction.controls.stage = 'agent'
    construction.controls.close_error = True
    with pytest.raises(RuntimeError) as raised:
        await construction.module.build_agent(candidate, 'Fixed prompt', [])
    assert raised.value is construction.controls.error
    assert all(client.closes == 1 for client in construction.made)


async def test_async_client_construction_failure_propagates(construction, candidate):
    construction.controls.stage = 'async_client'
    with pytest.raises(RuntimeError) as raised:
        await construction.module.build_agent(candidate, 'Fixed prompt', [])
    assert raised.value is construction.controls.error
    assert all(client.closes == 1 for client in construction.made)


async def test_chat_retrieval_tools_have_independent_run_limits(construction, candidate, monkeypatch):
    captured = []

    def make_agent(**kwargs):
        captured.append(kwargs)
        return construction.graph

    monkeypatch.setattr(construction.module, 'create_agent', make_agent)
    names = ('search_information', 'get_task_history', 'get_meeting_summary')
    tools = [SimpleNamespace(name=name) for name in names]
    _, client = await construction.module.build_agent(candidate, 'Fixed chat prompt', tools)
    limits = captured[0]['middleware']
    assert {limit.tool_name: limit.run_limit for limit in limits} == dict.fromkeys(names, 10)
    assert all(limit.exit_behavior == 'continue' for limit in limits)
    await client.aclose()

    _, client = await construction.module.build_agent(
        candidate, 'Fixed summary prompt', [SimpleNamespace(name='summary_submission')])
    assert captured[1]['middleware'] == []
    await client.aclose()
