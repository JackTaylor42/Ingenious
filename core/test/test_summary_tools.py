"""Step 14: real native submission schema and temporary-file effects."""
import asyncio
import json
from copy import deepcopy
from pathlib import Path

import pytest

from summary_support import function, isolate, load, proposed, submission

pytestmark = pytest.mark.zoom(14)


async def test_submission_writes_all_fields_and_returns_no_source_content(tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    tool = function(module, 'summary_submission')
    paths = isolate(monkeypatch, tmp_path, module)
    payload = submission()
    before = deepcopy(payload)
    result = await tool.ainvoke(payload)
    assert json.loads((paths.temporary / '31.json').read_text()) == payload
    assert payload == before
    assert payload['tasks'][0]['overview'] not in str(result)
    assert tool.name == 'summary_submission'


@pytest.mark.parametrize('payload', [
    submission(topics=[], decisions=[], people_mentioned=[], tasks=[]),
    submission(tasks=[proposed(overview='', to_dos=[], assignees=[], due_date=None)]),
    submission(tasks=[proposed(to_dos=['Review pricing', 'Check security'])]),
])
async def test_submission_allows_empty_lists_and_ordered_string_steps(payload, tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    await function(module, 'summary_submission').ainvoke(payload)
    assert json.loads((paths.temporary / '31.json').read_text()) == payload


async def test_repeated_calls_overwrite_and_wrong_meeting_id_is_accepted(tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    tool = function(module, 'summary_submission')
    await tool.ainvoke(submission(meeting_id=99))
    await tool.ainvoke(submission(topics=['First']))
    await tool.ainvoke(submission(topics=['Last'], tasks=[]))
    assert json.loads((paths.temporary / '31.json').read_text())['topics'] == ['Last']
    assert (paths.temporary / '99.json').exists()
    assert {path.name for path in paths.temporary.iterdir()} == {'31.json', '99.json'}


@pytest.mark.parametrize('field,value', [
    ('topics', 'not a list'), ('topics', [1]), ('decisions', [False]),
    ('people_mentioned', {}), ('tasks', {}), ('tasks', [{'task_name': 'Missing fields'}]),
    ('tasks', [proposed(to_dos='not a list')]), ('tasks', [proposed(to_dos=[{}])]),
    ('tasks', [proposed(assignees={})]),
])
async def test_invalid_native_tool_arguments_do_not_write_a_submission(field, value, tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    tool = function(module, 'summary_submission')
    with pytest.raises(Exception):
        await tool.ainvoke(submission(**{field: value}))
    assert not (paths.temporary / '31.json').exists()


@pytest.mark.parametrize('error', [PermissionError('synthetic file boundary'), asyncio.CancelledError()])
async def test_submission_file_failure_is_not_success(error, tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    isolate(monkeypatch, tmp_path, module)
    def failed(*args, **kwargs):
        raise error
    monkeypatch.setattr(Path, 'open', failed)
    with pytest.raises(type(error)):
        await function(module, 'summary_submission').ainvoke(submission())


@pytest.mark.parametrize('cancellations', [1, 2])
async def test_submission_cancellation_waits_for_started_write(cancellations, tmp_path, monkeypatch):
    import threading
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    write = Path.write_text

    def blocking(path, *args, **kwargs):
        started.set()
        assert release.wait(3)
        try:
            return write(path, *args, **kwargs)
        finally:
            finished.set()

    monkeypatch.setattr(Path, 'write_text', blocking)
    task = asyncio.create_task(function(module, 'summary_submission').ainvoke(submission()))
    try:
        async with asyncio.timeout(3):
            while not started.is_set():
                assert not task.done()
                await asyncio.sleep(0)
        for _ in range(cancellations):
            task.cancel()
            await asyncio.sleep(0)
            assert not task.done()
    finally:
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert finished.is_set()
    assert json.loads((paths.temporary / '31.json').read_text()) == submission()


def test_tool_schema_exposes_only_extracted_fields():
    tool = function(load('utils.harness.summary'), 'summary_submission')
    schema = tool.get_input_schema().model_json_schema()
    assert set(schema['properties']) == {'meeting_id', 'topics', 'decisions', 'people_mentioned', 'tasks'}
    for field in ('topics', 'decisions'):
        assert schema['properties'][field]['type'] == 'array'
        assert schema['properties'][field]['items']['type'] == 'string'
    tasks = schema['properties']['tasks']['items']
    if '$ref' in tasks:
        tasks = schema['$defs'][tasks['$ref'].rsplit('/', 1)[-1]]
    assert set(tasks['properties']) == {'task_name', 'overview', 'to_dos', 'assignees', 'due_date'}
    assert tasks['properties']['to_dos']['type'] == 'array'
    assert tasks['properties']['to_dos']['items']['type'] == 'string'


async def test_submission_uses_configured_temporary_directory(tmp_path, monkeypatch):
    module = load('utils.harness.summary')
    paths = isolate(monkeypatch, tmp_path, module)
    from utils.common import settings
    monkeypatch.setattr(settings, 'CORE_DIRECTORY', paths.core)
    monkeypatch.setenv('TMP_DATA_DIRECTORY', 'custom/tmp')
    await function(module, 'summary_submission').ainvoke(submission())
    target = paths.core / 'custom/tmp/summary/31.json'
    assert json.loads(target.read_text()) == submission()
    assert not (paths.temporary / '31.json').exists()
