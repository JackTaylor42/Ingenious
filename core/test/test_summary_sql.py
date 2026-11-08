"""Step 15: caller-owned summary status and meeting-source history SQL."""
import asyncio
from copy import deepcopy
from datetime import date

import pytest

from information_support import changing, snapshot
from summary_support import function, load
from support import Database

pytestmark = pytest.mark.zoom(15)


@pytest.mark.parametrize('name,args,phase', [
    ('set_meeting_summary_status', (31, 'ready'), 'execute'),
    ('insert_meeting_snapshot', (21, 31, changing(snapshot(due_date=date(2026, 11, 9)))), 'execute'),
    ('insert_meeting_snapshot', (21, 31, changing(snapshot(due_date=date(2026, 11, 9)))), 'fetch'),
])
@pytest.mark.parametrize('cancel', [False, True])
async def test_summary_sql_failure_keeps_transaction_caller_owned(name, args, phase, cancel):
    module = load('utils.db.meetings' if name.startswith('set_') else 'utils.db.tasks')
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic SQL boundary')
    db = Database(fail=phase, error=error)
    db.rowcount = 1
    with pytest.raises(type(error)) as caught:
        await function(module, name)(db, *args)
    assert caught.value is error
    assert not {'commit', 'rollback', 'lease_enter', 'transaction_enter'} & set(db.events)


@pytest.mark.parametrize('status', ['pending', 'ready', 'error'])
@pytest.mark.parametrize('count', [0, 1])
async def test_summary_status_only_targets_selected_meeting_and_returns_count(status, count):
    db = Database()
    db.rowcount = count
    call = function(load('utils.db.meetings'), 'set_meeting_summary_status')
    assert await call(db, 31, status) == count
    assert len(db.calls) == 1
    query, params = db.calls[0]
    assert 31 in params and status in params
    assert not {'commit', 'lease_enter', 'transaction_enter'} & set(db.events)


async def test_meeting_snapshot_copies_complete_state_and_uses_meeting_provenance():
    db = Database()
    db.row = {'task_history_id': 103}
    value = snapshot(task_history_id=999, meeting_id=888, editor=7,
                     due_date=date(2026, 11, 9), to_dos=['Second', 'First'], assignees=[8, 7])
    before = deepcopy(value)
    result = await function(load('utils.db.tasks'), 'insert_meeting_snapshot')(db, 21, 31, value)
    assert result == 103 and value == before
    assert len(db.calls) == 1
    query, params = db.calls[0]
    assert 21 in params and 31 in params
    assert 999 not in params and 888 not in params and 7 not in [v for v in params if type(v) is int and v not in (21, 31)]
    assert value['due_date'] in params and value['to_dos'] in params and value['assignees'] in params
    assert 'task_history_ts' not in query.lower().split('values', 1)[0]
    assert not {'commit', 'lease_enter', 'transaction_enter'} & set(db.events)
