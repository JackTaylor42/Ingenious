"""Check that each graph uses its supplied model and tool settings."""

import asyncio
from types import SimpleNamespace

import pytest

from support import bind


@pytest.fixture
def construction(modules, monkeypatch):
    module = modules('agent')
    calls = []
    controls = SimpleNamespace(error=None)
    graph = object()

    def agent(**kwargs):
        calls.append(kwargs)
        if controls.error is not None:
            raise controls.error
        return graph

    bind(monkeypatch, module, 'create_agent', agent)
    return SimpleNamespace(module=module, calls=calls, controls=controls, graph=graph)


async def test_agent_reuses_configured_model(construction):
    model = object()
    for _ in range(2):
        agent, client = await construction.module.build_agent(model, 'Fixed prompt', [])
        assert agent is construction.graph and client is None
    assert [call['model'] for call in construction.calls] == [model, model]


@pytest.mark.parametrize('cancel', [False, True])
async def test_graph_construction_propagates_failure(construction, cancel):
    error = asyncio.CancelledError() if cancel else RuntimeError('original failure')
    construction.controls.error = error
    with pytest.raises(type(error)) as raised:
        await construction.module.build_agent(object(), 'Fixed prompt', [])
    assert raised.value is error


async def test_chat_retrieval_tools_have_independent_run_limits(construction):
    names = ('search_information', 'get_task_history', 'get_meeting_summary')
    tools = [SimpleNamespace(name=name) for name in names]
    await construction.module.build_agent(object(), 'Fixed chat prompt', tools)
    limits = construction.calls[0]['middleware']
    assert {limit.tool_name: limit.run_limit for limit in limits} == dict.fromkeys(names, 10)
    assert all(limit.exit_behavior == 'continue' for limit in limits)

    await construction.module.build_agent(
        object(), 'Fixed summary prompt', [SimpleNamespace(name='summary_submission')])
    assert construction.calls[1]['middleware'] == []


async def test_agent_applies_configured_limits_only_to_its_own_tools(construction, monkeypatch, tmp_path):
    from utils.harness.toolbox import load_tool_call_limits

    path = tmp_path / 'toolbox.toml'
    path.write_text('[call_limits]\nnew_chat_tool = 3\nsummary_submission = 2\n', encoding='utf-8')
    monkeypatch.setattr(construction.module, 'load_tool_call_limits', lambda: load_tool_call_limits(path))

    model = object()
    await construction.module.build_agent(
        model, 'Chat', [SimpleNamespace(name='new_chat_tool'), SimpleNamespace(name='search_information')])
    await construction.module.build_agent(model, 'Summary', [SimpleNamespace(name='summary_submission')])

    for call, expected in zip(construction.calls, [{'new_chat_tool': 3}, {'summary_submission': 2}], strict=True):
        assert {limit.tool_name: limit.run_limit for limit in call['middleware']} == expected


@pytest.mark.parametrize('value', ['0', '-1', 'true', '1.5', '"3"'])
def test_tool_call_limit_must_be_positive_integer(tmp_path, value):
    from utils.harness.toolbox import load_tool_call_limits

    path = tmp_path / 'toolbox.toml'
    path.write_text(f'[call_limits]\nnew_chat_tool = {value}\n', encoding='utf-8')
    with pytest.raises(ValueError, match='positive integer'):
        load_tool_call_limits(path)
