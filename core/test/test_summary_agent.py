"""Step 14: model construction reuse and standalone runner with native graph execution."""
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from information_support import patch_dependency
from summary_support import MEETING_DATE, ROSTER, SOURCE, function, isolate, load, scripted_agent, submission
from test_build_agent import construction

pytestmark = pytest.mark.zoom(14)


def approved_prompt():
    source = (Path(__file__).resolve().parents[1] / 'implementation/zoom_description.md').read_text()
    return source.split('### Approved extraction prompt\n\n', 1)[1].split('\n## ', 1)[0].strip()


async def close_clients(clients):
    for client in clients:
        if hasattr(client, 'aclose'):
            await client.aclose()
        else:
            client.close()


@pytest.mark.parametrize('empty', [False, True])
@pytest.mark.parametrize('style', ['positional', 'named'])
async def test_build_agent_uses_explicit_prompt_and_tools(construction, candidate, monkeypatch, empty, style):
    c = construction
    captured = {}
    def create(**kwargs):
        captured.update(kwargs)
        return c.graph
    patch_dependency(monkeypatch, c.module, 'create_agent', create)
    selected = [] if empty else [object()]
    agent, clients = (await c.module.build_agent(candidate, 'Fixed extraction prompt', selected) if style=='positional'
                      else await c.module.build_agent(candidate=candidate, system_prompt='Fixed extraction prompt', tools=selected))
    assert captured['tools'] is selected and captured['system_prompt'] == 'Fixed extraction prompt'
    assert agent is c.graph
    await close_clients(c.made)


@pytest.mark.parametrize('stage', ['model', 'agent'])
async def test_summary_construction_failure_still_closes_owned_clients(construction, candidate, stage):
    c = construction
    c.controls.stage = stage
    with pytest.raises(RuntimeError) as caught:
        await c.module.build_agent(candidate, 'Fixed extraction prompt', [])
    assert caught.value is c.controls.error and all(client.closes == 1 for client in c.made)


def tool_call(messages, payload, name='summary_submission', identifier='submit'):
    return messages.AIMessageChunk(content='', tool_calls=[
        dict(name=name, args=payload, id=identifier, type='tool_call')])


@pytest.mark.integration
async def test_runner_uses_full_inputs_exact_prompt_and_only_submission_tool(tmp_path, monkeypatch, candidate, messages):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    seen = []
    client = SimpleNamespace(aclose=AsyncMock())
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        assert selected is candidate
        assert options['system_prompt'] == approved_prompt()
        assert [tool.name for tool in options['tools']] == ['summary_submission']
        graph, model = scripted_agent([tool_call(messages, submission()), messages.AIMessageChunk(content='Done')],
                                      options['tools'])
        seen.append(model)
        return graph, [client]
    ordered = Mock(return_value=[candidate])
    patch_dependency(monkeypatch, module, 'order_runners', ordered)
    patch_dependency(monkeypatch, module, 'build_agent', build)
    await function(module, 'run_summary_agent')([candidate], SOURCE, 31, MEETING_DATE, ROSTER)
    ordered.assert_called_once()
    client.aclose.assert_awaited_once()
    supplied = '\n'.join(str(message.content) for message in seen[0].inputs[0])
    assert SOURCE in supplied and '31' in supplied and '2026-11-08' in supplied
    assert '"meeting_weekday": "Sunday"' in supplied
    assert '"organization_roster": [' in supplied and '"members":' not in supplied
    for member in ROSTER:
        name = ' '.join(value for value in (member.get('first_name'), member.get('last_name')) if value)
        assert f'{member["user_id"]}: "{name or member["user_name"]}"' in supplied
    assert len([message for message in seen[0].inputs[0] if message.type == 'human']) == 1
    assert (paths.temporary / '31.json').exists()


@pytest.mark.integration
@pytest.mark.parametrize('failure', ['unknown-tool', 'invalid-arguments', 'malformed-call', 'provider-after-submit',
                                     'cancel-after-submit', 'tool-error-then-correction'])
async def test_runner_rejects_any_tool_or_later_model_failure_even_with_a_file(failure, tmp_path, monkeypatch,
                                                                              candidate, messages):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    client = SimpleNamespace(aclose=AsyncMock())
    end = messages.AIMessageChunk(content='Done')
    steps = [tool_call(messages, submission())]
    if failure == 'unknown-tool':
        steps += [tool_call(messages, {}, name='absent', identifier='bad'), end]
    elif failure == 'tool-error-then-correction':
        steps += [tool_call(messages, {}, name='absent', identifier='bad'),
                  tool_call(messages, submission(topics=['Corrected']), identifier='corrected'), end]
    elif failure == 'invalid-arguments':
        steps += [tool_call(messages, {'meeting_id': 31}, identifier='bad'), end]
    elif failure == 'malformed-call':
        steps += [messages.AIMessageChunk(content='', invalid_tool_calls=[
            dict(name='summary_submission', args='{', id='bad', error='invalid JSON', type='invalid_tool_call')])]
    else:
        steps += [asyncio.CancelledError() if failure == 'cancel-after-submit' else RuntimeError('synthetic provider')]
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        return scripted_agent(steps, options['tools'])[0], [client]
    patch_dependency(monkeypatch, module, 'build_agent', build)
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    expected = asyncio.CancelledError if failure == 'cancel-after-submit' else Exception
    run = function(module, 'run_summary_agent')
    with pytest.raises(expected):
        await run([candidate], SOURCE, 31, MEETING_DATE, ROSTER)
    assert (paths.temporary / '31.json').exists()
    client.aclose.assert_awaited_once()


@pytest.mark.integration
async def test_repeated_native_submissions_are_not_rejected(tmp_path, monkeypatch, candidate, messages):
    import json
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        steps = [tool_call(messages, submission(topics=['First']), identifier='first'),
                 tool_call(messages, submission(topics=['Last']), identifier='second'),
                 messages.AIMessageChunk(content='Done')]
        return scripted_agent(steps, options['tools'])[0], []
    patch_dependency(monkeypatch, module, 'build_agent', build)
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    await function(module, 'run_summary_agent')([candidate], SOURCE, 31, MEETING_DATE, ROSTER)
    assert json.loads((paths.temporary / '31.json').read_text())['topics'] == ['Last']


@pytest.mark.parametrize('all_failed', [False, True])
async def test_runner_startup_fallback_and_exhaustion(monkeypatch, tmp_path, candidate, messages, all_failed):
    module = load('utils.harness.summary')
    isolate(monkeypatch, tmp_path, module)
    second = candidate | {'model': 'second'}
    calls = []
    client = SimpleNamespace(aclose=AsyncMock())
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        calls.append(selected)
        if selected is candidate or all_failed:
            raise RuntimeError('synthetic construction failure')
        return scripted_agent([messages.AIMessageChunk(content='No extracted items')], options['tools'])[0], [client]
    patch_dependency(monkeypatch, module, 'build_agent', build)
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    call = function(module, 'run_summary_agent')
    if all_failed:
        with pytest.raises(Exception):
            await call([candidate, second], SOURCE, 31, MEETING_DATE, ROSTER)
    else:
        await call([candidate, second], SOURCE, 31, MEETING_DATE, ROSTER)
        client.aclose.assert_awaited_once()
    assert calls == [candidate, second]


@pytest.mark.integration
async def test_no_fallback_after_tool_effect_and_all_clients_close(tmp_path, monkeypatch, candidate, messages):
    module = load('utils.harness.summary')
    isolate(monkeypatch, tmp_path, module)
    builds = []
    first = SimpleNamespace(close=Mock())
    second = SimpleNamespace(aclose=AsyncMock())
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        builds.append(selected)
        return scripted_agent([tool_call(messages, submission()), RuntimeError('later failure')],
                              options['tools'])[0], [first, second]
    patch_dependency(monkeypatch, module, 'build_agent', build)
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    run = function(module, 'run_summary_agent')
    with pytest.raises(Exception):
        await run([candidate, candidate | {'model': 'unused'}], SOURCE, 31, MEETING_DATE, ROSTER)
    assert len(builds) == 1
    first.close.assert_called_once()
    second.aclose.assert_awaited_once()


@pytest.mark.integration
async def test_runner_close_failure_does_not_prevent_other_client_cleanup(tmp_path, monkeypatch, candidate, messages):
    module = load('utils.harness.summary')
    isolate(monkeypatch, tmp_path, module)
    first = SimpleNamespace(close=Mock(side_effect=RuntimeError('synthetic close failure')))
    second = SimpleNamespace(aclose=AsyncMock())
    async def build(selected, system_prompt, tools):
        options = dict(system_prompt=system_prompt, tools=tools)
        return scripted_agent([messages.AIMessageChunk(content='Done')], options['tools'])[0], [first, second]
    patch_dependency(monkeypatch, module, 'build_agent', build)
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    run = function(module, 'run_summary_agent')
    with pytest.raises(Exception):
        await run([candidate], SOURCE, 31, MEETING_DATE, ROSTER)
    first.close.assert_called_once()
    second.aclose.assert_awaited_once()


async def test_runner_timeout_closes_returned_clients(tmp_path, monkeypatch, candidate):
    module = load('utils.harness.summary')
    isolate(monkeypatch, tmp_path, module)
    client = SimpleNamespace(aclose=AsyncMock())
    patch_dependency(monkeypatch, module, 'build_agent', AsyncMock(return_value=(object(), [client])))
    patch_dependency(monkeypatch, module, 'order_runners', lambda values: values)
    class Expired:
        async def __aenter__(self):
            raise TimeoutError('synthetic invocation budget')
        async def __aexit__(self, *args):
            return False
    patch_dependency(monkeypatch, module, 'timeout', lambda *args: Expired())
    run = function(module, 'run_summary_agent')
    with pytest.raises(Exception):
        await run([candidate], SOURCE, 31, MEETING_DATE, ROSTER)
    client.aclose.assert_awaited_once()
