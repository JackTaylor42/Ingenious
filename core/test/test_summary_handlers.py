"""Step 16: manual extraction handler units with real files and audited boundaries."""
import asyncio
import json
from copy import deepcopy
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from summary_support import Endpoint, MEETING_DATE, ROSTER, SOURCE, START, SUMMARY_KEYS, TASK_KEYS, TIMEZONE, proposed, submission

pytestmark = pytest.mark.zoom(16)


@pytest.mark.parametrize('value', [None, True, '31', 1.5, [], {}, -(2 ** 31) - 1, 2 ** 31])
async def test_summary_invalid_internal_id_stops_before_lookup(value, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    assert (await endpoint.invoke({'meeting_id': value, 'timezone': TIMEZONE}))[0] == 422
    assert [name for name, _, _ in endpoint.calls] == ['parse_api_request']


async def test_summary_missing_internal_id_is_rejected(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    assert (await endpoint.invoke({'timezone': TIMEZONE}))[0] == 422
    assert not endpoint.named('run_summary_agent')


@pytest.mark.parametrize('role', [None, 'Member'])
async def test_summary_requires_current_executive_authority(role, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.role = role
    assert (await endpoint.invoke())[0] == 422
    assert not endpoint.named('run_summary_agent')
    assert not endpoint.named('set_meeting_summary_status') and not endpoint.named('set_zoom_transcript_status')


async def test_summary_missing_meeting_stops_without_status_changes(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.meeting = None
    assert (await endpoint.invoke())[0] == 422
    assert not endpoint.named('run_summary_agent') and not endpoint.named('set_meeting_summary_status')


async def test_processed_summary_is_rejected_before_reading_source(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.meeting['summary_status'] = 'ready'
    (endpoint.paths.transcript / '31.md').unlink()
    status, body = await endpoint.invoke()
    assert (status, body) == (409, {'detail': 'Meeting has already been processed.'})
    assert not endpoint.named('run_summary_agent')
    assert not endpoint.named('set_zoom_transcript_status') and not endpoint.named('set_meeting_summary_status')


@pytest.mark.parametrize('status', ['pending', 'error'])
async def test_unready_transcript_rejects_without_changing_either_status(status, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.meeting['transcript_status'] = status
    await endpoint.failure()
    assert not endpoint.named('run_summary_agent')
    assert not endpoint.named('set_zoom_transcript_status') and not endpoint.named('set_meeting_summary_status')


@pytest.mark.parametrize('mode', ['missing', 'unreadable'])
async def test_unavailable_ready_transcript_marks_only_transcript_error(mode, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    source = endpoint.paths.transcript / '31.md'
    if mode == 'missing':
        source.unlink()
    else:
        original = Path.open
        def opened(path, *args, **kwargs):
            if path == source:
                raise PermissionError('synthetic source boundary')
            return original(path, *args, **kwargs)
        monkeypatch.setattr(Path, 'open', opened)
    await endpoint.failure()
    assert endpoint.statuses('set_zoom_transcript_status') == ['error']
    assert not endpoint.statuses() and not endpoint.named('run_summary_agent')
    assert 'commit' in endpoint.db.events and not endpoint.named('insert_task')


@pytest.mark.parametrize('role', ['Executive', 'Leader'])
@pytest.mark.parametrize('summary_status', ['pending', 'error'])
async def test_generation_inherits_backend_metadata_and_commits_after_final_file(role, summary_status, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.role = role
    endpoint.meeting['summary_status'] = summary_status
    endpoint.payload['tasks'].append(proposed(task_name='Review the outcome', assignees=[], due_date=None, to_dos=[]))
    before = deepcopy(endpoint.payload)
    async def verify_inputs():
        args, kwargs = endpoint.named('run_summary_agent')[0]
        values = [*args, *kwargs.values()]
        assert SOURCE in values and MEETING_DATE in values and 31 in values
        assert START not in values
        assert any(type(value) is date and value == MEETING_DATE for value in values)
        assert any(isinstance(value, list) and value and value[0].get('user_id') == 7 for value in values)
        assert endpoint.app.state.chat_guards == {7: 'unrelated-chat'}
    endpoint.model_hook = verify_inputs
    original = endpoint.operation('set_meeting_summary_status')
    async def status(*args, **kwargs):
        if args[-1] == 'ready':
            assert (endpoint.paths.summary / '31.json').exists()
            assert len(endpoint.named('insert_meeting_snapshot')) == 2
        return await original(*args, **kwargs)
    from information_support import patch_dependency
    patch_dependency(monkeypatch, endpoint.module, 'set_meeting_summary_status', status)
    result = await endpoint.invoke({'meeting_id': 31, 'org_id': 999, 'timezone': TIMEZONE, 'meeting_date': '1900-01-01',
                                    'prompt': 'ignored', 'transcript': 'ignored', 'members': []})
    assert result == (204, None) and endpoint.payload == before
    assert len(endpoint.named('insert_task')) == len(endpoint.named('insert_meeting_snapshot')) == 2
    assert all(args[1] == 11 for name in ('list_organization_members',)
               for args, _ in endpoint.named(name))
    for args, _ in endpoint.named('insert_task'):
        assert args == (endpoint.db, 11)
    histories = [args[-1] for args, _ in endpoint.named('insert_meeting_snapshot')]
    assert histories[0] == dict(task_name=before['tasks'][0]['task_name'], overview=before['tasks'][0]['overview'],
                               to_dos=before['tasks'][0]['to_dos'], assignees=[8],
                               due_date=date(2026, 11, 9), status='incomplete', task_visibility='all')
    assert histories[1]['due_date'] is None
    assert all(args[2] == 31 for args, _ in endpoint.named('insert_meeting_snapshot'))
    assert endpoint.statuses() == ['ready'] and endpoint.db.events[-2:] == ['commit', 'lease_exit']
    assert not (endpoint.paths.temporary / '31.json').exists()
    final = json.loads((endpoint.paths.summary / '31.json').read_text())
    assert set(final) == set(SUMMARY_KEYS)
    assert final['people_mentioned'] == [{key: ROSTER[1][key] for key in ('user_id', 'user_name', 'first_name', 'last_name')}]
    assert final['not_applied'] == []
    assert not {'tasks', 'error_reason', 'meeting_id'} & final.keys()


@pytest.mark.parametrize('visibility', ['all', 'executives'])
@pytest.mark.parametrize('tasks', [[], [proposed(assignees=[9])],
                                  [proposed(assignees=[8, 9]), proposed(task_name='Eligible', assignees=[7])],
                                  [proposed(assignees=[])]])
async def test_visibility_skips_whole_individual_task_without_failing_meeting(visibility, tasks, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.meeting['meeting_visibility'] = visibility
    endpoint.payload['tasks'] = deepcopy(tasks)
    assert await endpoint.invoke() == (204, None)
    skipped = [task for task in tasks if visibility == 'executives' and 9 in task['assignees']]
    assert len(endpoint.named('insert_task')) == len(tasks) - len(skipped)
    assert endpoint.statuses() == ['ready']
    final = json.loads((endpoint.paths.summary / '31.json').read_text())
    assert [task['task_name'] for task in final['not_applied']] == sorted(task['task_name'] for task in skipped)
    for task in final['not_applied']:
        assert set(task) == TASK_KEYS
        source = next(value for value in skipped if value['task_name'] == task['task_name'])
        assert task['overview'] == source['overview'] and task['to_dos'] == source['to_dos']
        assert {person['user_id'] for person in task['assignees']} == set(source['assignees'])
        assert all(set(person) == {'user_id', 'user_name', 'first_name', 'last_name'} for person in task['assignees'])
    assert all(args[-1]['task_visibility'] == visibility for args, _ in endpoint.named('insert_meeting_snapshot'))


BAD_RESULTS = [
    ('topics', 'wrong'), ('topics', [1]), ('decisions', {}), ('decisions', [False]),
    ('people_mentioned', [999]), ('people_mentioned', [True]), ('people_mentioned', ['8']),
    ('tasks', None), ('tasks', [None]), ('tasks', [{}]), ('tasks', [proposed(task_name=' \t')]),
    ('tasks', [proposed(overview=3)]), ('tasks', [proposed(to_dos='wrong')]),
    ('tasks', [proposed(to_dos=[1])]), ('tasks', [proposed(assignees=[999])]),
    ('tasks', [proposed(assignees=[True])]), ('tasks', [proposed(assignees=['8'])]),
    ('tasks', [proposed(due_date='2026-02-30')]), ('tasks', [proposed(due_date='2026-11-09T12:00:00Z')]),
    ('tasks', [proposed(due_date=4)]), ('tasks', [proposed(due_date='20261109')]),
]


@pytest.mark.parametrize('field,bad', BAD_RESULTS)
async def test_invalid_result_rejects_entire_batch_and_cleans_requested_file(field, bad, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.payload[field] = bad
    await endpoint.failure()
    assert not endpoint.named('insert_task') and not endpoint.named('insert_meeting_snapshot')
    assert endpoint.statuses() == ['error']
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_current_membership_is_reloaded_before_application(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.current_roster = [member for member in ROSTER if member['user_id'] != 8]
    await endpoint.failure()
    assert len(endpoint.named('list_organization_members')) >= 2
    assert not endpoint.named('insert_task') and endpoint.statuses() == ['error']


@pytest.mark.parametrize('mode', ['missing', 'wrong-id', 'invalid-json', 'invalid-root', 'missing-field', 'unreadable'])
async def test_missing_or_unusable_requested_submission_is_error(mode, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.write_submission = False
    target = endpoint.paths.temporary / '31.json'
    async def prepare():
        endpoint.paths.temporary.mkdir(parents=True, exist_ok=True)
        if mode == 'wrong-id':
            (endpoint.paths.temporary / '99.json').write_text(json.dumps(submission(meeting_id=99)))
        elif mode == 'invalid-json':
            target.write_text('{')
        elif mode == 'invalid-root':
            target.write_text('[]')
        elif mode == 'missing-field':
            value = submission()
            value.pop('decisions')
            target.write_text(json.dumps(value))
        elif mode == 'unreadable':
            target.write_text(json.dumps(submission()))
            original = Path.open
            def opened(path, *args, **kwargs):
                if path == target and 'r' in (args[0] if args else kwargs.get('mode', 'r')):
                    raise PermissionError('synthetic submission boundary')
                return original(path, *args, **kwargs)
            monkeypatch.setattr(Path, 'open', opened)
    endpoint.model_hook = prepare
    await endpoint.failure()
    assert endpoint.statuses() == ['error'] and not endpoint.named('insert_task')
    assert not target.exists()
    if mode == 'wrong-id':
        assert (endpoint.paths.temporary / '99.json').exists()


@pytest.mark.parametrize('file_written', [False, True])
@pytest.mark.parametrize('error', [RuntimeError('synthetic model failure'), ValueError('synthetic tool failure')])
async def test_model_or_tool_failure_cannot_be_recovered_by_a_file(file_written, error, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.write_submission = file_written
    endpoint.model_error = error
    await endpoint.failure()
    assert endpoint.statuses() == ['error'] and not endpoint.named('insert_task')
    assert not (endpoint.paths.temporary / '31.json').exists()


@pytest.mark.parametrize('failure', ['insert_task', 'insert_meeting_snapshot'])
async def test_task_database_failure_rolls_back_then_records_summary_error(failure, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.errors[failure] = RuntimeError('synthetic database boundary')
    await endpoint.failure()
    assert endpoint.statuses() == ['error'] and 'rollback' in endpoint.db.events
    assert endpoint.db.events.index('rollback') < endpoint.db.events.index('set_meeting_summary_status')
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_final_file_failure_rolls_back_and_records_summary_error(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    # A directory at the destination cannot be replaced as a regular summary file.
    (endpoint.paths.summary / '31.json').mkdir()
    await endpoint.failure()
    assert endpoint.statuses() == ['error'] and 'rollback' in endpoint.db.events
    assert not (endpoint.paths.temporary / '31.json').exists()


@pytest.mark.parametrize('phase', ['ready-status', 'commit'])
async def test_failed_ready_transaction_can_leave_final_file_and_retry(phase, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    original = endpoint.operation('set_meeting_summary_status')
    async def status(*args, **kwargs):
        if args[-1] == 'ready':
            if phase == 'ready-status':
                endpoint.calls.append(('set_meeting_summary_status', args, kwargs))
                raise RuntimeError('synthetic ready boundary')
            endpoint.db.fail = 'commit'
        else:
            endpoint.db.fail = None
        return await original(*args, **kwargs)
    from information_support import patch_dependency
    patch_dependency(monkeypatch, endpoint.module, 'set_meeting_summary_status', status)
    await endpoint.failure()
    assert endpoint.statuses() == ['ready', 'error']
    assert (endpoint.paths.summary / '31.json').exists()
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_error_recording_failure_preserves_original_model_failure(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    original = RuntimeError('original model boundary')
    endpoint.model_error = original
    endpoint.errors['set_meeting_summary_status'] = ValueError('secondary status boundary')
    try:
        result = await endpoint.invoke()
    except RuntimeError as caught:
        assert caught is original
    else:
        assert result[0] >= 400
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_cancellation_does_not_publish_ready_or_leave_partial_transaction(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.errors['insert_meeting_snapshot'] = asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        await endpoint.invoke()
    assert 'rollback' in endpoint.db.events and 'ready' not in endpoint.statuses()
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_core_relative_directories_are_independent_of_working_directory(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    monkeypatch.setenv('TRANSCRIPT_DIRECTORY', 'data/transcript')
    monkeypatch.setenv('SUMMARY_DIRECTORY', 'data/summary')
    monkeypatch.chdir(tmp_path)
    assert await endpoint.invoke() == (204, None)
    assert (endpoint.paths.summary / '31.json').exists()
    assert not (tmp_path / 'data/summary/31.json').exists()


@pytest.mark.parametrize('mode', ['unset', 'blank'])
async def test_missing_final_directory_configuration_is_summary_error(mode, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    if mode == 'unset':
        monkeypatch.delenv('SUMMARY_DIRECTORY', raising=False)
    else:
        monkeypatch.setenv('SUMMARY_DIRECTORY', '')
    await endpoint.failure()
    assert endpoint.statuses() == []
    assert not endpoint.named('run_summary_agent')
    assert not (endpoint.paths.temporary / '31.json').exists()


async def test_ready_update_affecting_no_meeting_is_not_success(tmp_path, monkeypatch):
    from information_support import patch_dependency
    endpoint = Endpoint(monkeypatch, tmp_path)
    original = endpoint.operation('set_meeting_summary_status')
    async def vanished(*args, **kwargs):
        if args[-1] == 'ready':
            endpoint.calls.append(('set_meeting_summary_status', args, kwargs))
            return 0
        return await original(*args, **kwargs)
    patch_dependency(monkeypatch, endpoint.module, 'set_meeting_summary_status', vanished)
    await endpoint.failure()
    assert endpoint.statuses() == ['ready', 'error'] and 'rollback' in endpoint.db.events


@pytest.mark.parametrize('directory', [None, '  '])
async def test_missing_source_configuration_stops_before_model_or_status_changes(directory, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    if directory is None:
        monkeypatch.delenv('TRANSCRIPT_DIRECTORY')
    else:
        monkeypatch.setenv('TRANSCRIPT_DIRECTORY', directory)
    assert (await endpoint.invoke())[0] == 500
    assert not endpoint.named('run_summary_agent') and not endpoint.statuses()
    assert not endpoint.statuses('set_zoom_transcript_status')


async def test_missing_source_status_target_is_not_success(tmp_path, monkeypatch):
    from information_support import patch_dependency
    endpoint = Endpoint(monkeypatch, tmp_path)
    (endpoint.paths.transcript / '31.md').unlink()
    original = endpoint.operation('set_zoom_transcript_status')
    async def vanished(*args, **kwargs):
        await original(*args, **kwargs)
        return 0
    patch_dependency(monkeypatch, endpoint.module, 'set_zoom_transcript_status', vanished)
    assert (await endpoint.invoke())[0] == 500
    assert not endpoint.statuses() and not endpoint.named('run_summary_agent')


async def test_absent_error_status_target_does_not_hide_model_failure(tmp_path, monkeypatch, caplog):
    from information_support import patch_dependency
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.model_error = RuntimeError('synthetic model boundary')
    original = endpoint.operation('set_meeting_summary_status')
    async def vanished(*args, **kwargs):
        await original(*args, **kwargs)
        return 0
    patch_dependency(monkeypatch, endpoint.module, 'set_meeting_summary_status', vanished)
    status, error = await endpoint.failure()
    assert status == 500 and error is endpoint.model_error
    assert endpoint.statuses() == ['error'] and not endpoint.named('insert_task')
    assert 'Meeting summary error status could not be saved.' in caplog.text


@pytest.mark.parametrize('failed', [False, True])
async def test_cleanup_failure_preserves_committed_success_or_initiating_failure(failed, tmp_path, monkeypatch, caplog):
    endpoint = Endpoint(monkeypatch, tmp_path)
    if failed:
        endpoint.model_error = RuntimeError('synthetic model boundary')
    target = endpoint.paths.temporary / '31.json'
    original = Path.unlink
    def unlink(path, *args, **kwargs):
        if path == target:
            raise PermissionError('synthetic cleanup boundary')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'unlink', unlink)
    if failed:
        status, error = await endpoint.failure()
        assert status == 500 and error is endpoint.model_error
    else:
        assert (await endpoint.invoke())[0] == 204
    assert endpoint.statuses() == (['error'] if failed else ['ready'])
    assert 'Meeting submission cleanup failed.' in caplog.text
    assert target.exists()


@pytest.mark.parametrize('timezone', [None, True, 1, [], {}, '', ' \t', 'Unknown/Timezone', '-05:00', 'UTC-05:00', '/UTC', '../UTC'])
async def test_invalid_timezone_rejects_before_model_files_or_status_mutations(timezone, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    before = deepcopy(endpoint.meeting)
    assert (await endpoint.invoke({'meeting_id': 31, 'timezone': timezone}))[0] == 422
    assert endpoint.meeting == before
    assert not endpoint.named('run_summary_agent')
    assert not endpoint.statuses() and not endpoint.statuses('set_zoom_transcript_status')
    assert not endpoint.named('insert_task')
    assert not (endpoint.paths.summary / '31.json').exists()
    assert not endpoint.paths.temporary.exists()


async def test_missing_timezone_has_no_utc_fallback(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    assert (await endpoint.invoke({'meeting_id': 31}))[0] == 422
    assert not endpoint.named('run_summary_agent')
    assert not endpoint.statuses() and not endpoint.statuses('set_zoom_transcript_status')
    assert not endpoint.named('insert_task')


@pytest.mark.parametrize('timezone,start,expected', [
    ('UTC', START, date(2026, 11, 8)),
    ('America/Detroit', START, date(2026, 11, 7)),
    ('Asia/Tokyo', datetime(2026, 11, 8, 23, 30, tzinfo=UTC), date(2026, 11, 9)),
    ('America/New_York', datetime(2026, 1, 1, 4, 30, tzinfo=UTC), date(2025, 12, 31)),
    ('America/New_York', datetime(2026, 7, 1, 4, 30, tzinfo=UTC), date(2026, 7, 1)),
])
async def test_handler_passes_only_meeting_date_in_requested_zone(timezone, start, expected, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.meeting['actual_time'] = start
    endpoint.meeting['scheduled_time'] = datetime(2000, 1, 1, tzinfo=UTC)
    before = deepcopy(endpoint.meeting)
    async def verify():
        args, kwargs = endpoint.named('run_summary_agent')[0]
        values = [*args, *kwargs.values()]
        assert [value for value in values if type(value) is date] == [expected]
        assert not any(isinstance(value, datetime) for value in values)
    endpoint.model_hook = verify
    assert await endpoint.invoke({'meeting_id': 31, 'timezone': timezone, 'meeting_date': '1900-01-01'}) == (204, None)
    assert endpoint.meeting == before
    assert not endpoint.statuses('set_zoom_transcript_status')


async def test_grouped_outcomes_keep_actions_and_combined_assignees_without_splitting(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    actions = ['Add a testing account', 'Implement meeting registration', 'Implement task extraction']
    endpoint.payload = submission(topics=['Skeletal product'], tasks=[
        proposed(task_name='Develop Zoom features', to_dos=actions, assignees=[7, 8], due_date=None),
        proposed(task_name='Code review', to_dos=['Review backend code', 'Review frontend code'],
                 assignees=[8, 7], due_date=None)])
    assert await endpoint.invoke() == (204, None)
    histories = [args[-1] for args, _ in endpoint.named('insert_meeting_snapshot')]
    assert len(endpoint.named('insert_task')) == len(histories) == 2
    assert histories[0]['task_name'] == 'Develop Zoom features' and histories[0]['to_dos'] == actions
    assert set(histories[0]['assignees']) == {7, 8} and histories[0]['due_date'] is None
    final = json.loads((endpoint.paths.summary / '31.json').read_text())
    assert final['topics'] == ['Skeletal product']


@pytest.mark.parametrize('owner', ['transcript-request', 'summary-request'])
async def test_summary_rejects_existing_meeting_guard_before_lookup(owner, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.app.state.meeting_guards[31] = owner
    status, body = await endpoint.invoke()
    assert (status, body) == (409, {'detail': 'Meeting processing is already in progress.'})
    assert not endpoint.named('load_zoom_meeting') and not endpoint.named('run_summary_agent')
    assert endpoint.app.state.meeting_guards == {31: owner}


async def test_summary_guard_blocks_overlap_until_cleanup(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    entered, release = asyncio.Event(), asyncio.Event()
    async def hold():
        assert endpoint.app.state.meeting_guards == {31: 'summary-request'}
        entered.set()
        await release.wait()
    endpoint.model_hook = hold
    first = asyncio.create_task(endpoint.invoke())
    try:
        await asyncio.wait_for(entered.wait(), 2)
        assert (await endpoint.invoke())[0] == 409
        assert len(endpoint.named('run_summary_agent')) == 1
    finally:
        release.set()
        await first
    assert first.result() == (204, None)
    assert endpoint.app.state.meeting_guards == {}
    assert not (endpoint.paths.temporary / '31.json').exists()


@pytest.mark.parametrize('cancellations', [1, 2])
@pytest.mark.parametrize('operation', ['write', 'cleanup'])
async def test_summary_cancellation_holds_guard_until_file_operation_finishes(
        operation, cancellations, tmp_path, monkeypatch):
    import threading
    endpoint = Endpoint(monkeypatch, tmp_path)
    started, release, finished = threading.Event(), threading.Event(), threading.Event()
    method = Path.write_text if operation == 'write' else Path.unlink
    target = (endpoint.paths.summary if operation == 'write' else endpoint.paths.temporary) / '31.json'

    def blocking(path, *args, **kwargs):
        if path != target:
            return method(path, *args, **kwargs)
        started.set()
        assert release.wait(3)
        try:
            return method(path, *args, **kwargs)
        finally:
            finished.set()

    monkeypatch.setattr(Path, 'write_text' if operation == 'write' else 'unlink', blocking)
    first = asyncio.create_task(endpoint.invoke())
    try:
        async with asyncio.timeout(3):
            while not started.is_set():
                assert not first.done()
                await asyncio.sleep(0)
        for _ in range(cancellations):
            first.cancel()
            await asyncio.sleep(0)
            assert not first.done()
            assert endpoint.app.state.meeting_guards == {31: 'summary-request'}
        assert (await endpoint.invoke())[0] == 409
    finally:
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await first
    assert finished.is_set()
    assert endpoint.app.state.meeting_guards == {}
    assert not (endpoint.paths.temporary / '31.json').exists()


@pytest.mark.parametrize('outcome', ['success', 'missing', 'model-error', 'cancel'])
async def test_summary_guard_released_on_every_exit(outcome, tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.app.state.meeting_guards[32] = 'other-meeting'
    if outcome == 'missing':
        endpoint.meeting = None
    elif outcome == 'model-error':
        endpoint.model_error = RuntimeError('synthetic model failure')
    elif outcome == 'cancel':
        endpoint.model_error = asyncio.CancelledError()
    if outcome == 'cancel':
        with pytest.raises(asyncio.CancelledError):
            await endpoint.invoke()
    elif outcome == 'model-error':
        with pytest.raises(RuntimeError) as caught:
            await endpoint.invoke()
        assert caught.value is endpoint.model_error
    else:
        assert (await endpoint.invoke())[0] == {'success': 204, 'missing': 422}[outcome]
    assert endpoint.app.state.meeting_guards == {32: 'other-meeting'}


async def test_summary_cleanup_preserves_replaced_guard_owner(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    async def replace():
        endpoint.app.state.meeting_guards[31] = 'replacement-request'
    endpoint.model_hook = replace
    assert await endpoint.invoke() == (204, None)
    assert endpoint.app.state.meeting_guards == {31: 'replacement-request'}


async def test_summary_locks_organization_only_for_final_application(tmp_path, monkeypatch):
    endpoint = Endpoint(monkeypatch, tmp_path)
    assert await endpoint.invoke() == (204, None)
    names = [name for name, _, _ in endpoint.calls]
    assert names.index('run_summary_agent') < names.index('lock_organization') < names.index('insert_task')
    assert endpoint.named('lock_organization') == [((endpoint.db, 11), {})]
    assert len([args for args, _ in endpoint.named('list_organization_members') if len(args) > 2]) == 1


async def test_summary_failure_is_logged_once_by_shared_boundary(tmp_path, monkeypatch, caplog):
    from main import handle_unexpected_error
    endpoint = Endpoint(monkeypatch, tmp_path)
    endpoint.app.middleware('http')(handle_unexpected_error)
    endpoint.model_error = RuntimeError('synthetic summary failure')
    assert await endpoint.invoke() == (500, {'detail': 'Internal server error.'})
    errors = [record for record in caplog.records if record.levelname == 'ERROR']
    assert len(errors) == 1 and errors[0].error_type == 'RuntimeError'
    assert errors[0].exc_info[1] is endpoint.model_error
    assert endpoint.statuses() == ['error']
    assert endpoint.app.state.meeting_guards == {}
    assert not (endpoint.paths.temporary / '31.json').exists()
