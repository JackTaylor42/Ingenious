"""Exercise stored-organization reads and locked, organization-matched writes."""
import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from information_support import load, meeting, snapshot

pytestmark = pytest.mark.information(4)


@pytest.mark.parametrize('kind', ['task', 'meeting'])
@pytest.mark.parametrize(('role', 'visibility', 'allowed'), [
    (None, None, False), (1, [3], True), (2, None, True), (2, [3], False), (3, [3], True),
])
async def test_read_access_uses_stored_org_and_current_visibility(kind, role, visibility, allowed, monkeypatch):
    module = load('utils.information.' + ('tasks' if kind == 'task' else 'meetings'))
    row = snapshot(org_id=22, task_visibility=visibility) if kind == 'task' else meeting(org_id=22, meeting_visibility=visibility)
    query = AsyncMock(return_value=row)
    monkeypatch.setattr(module, 'load_' + kind + '_detail', query)
    members = AsyncMock(return_value=[] if role is None else [dict(user_id=7, role_id=role, can_edit_task=True, can_edit_meeting=True)])
    monkeypatch.setattr(load('utils.information.members'), 'list_organization_members', members)
    lock = AsyncMock()
    monkeypatch.setattr(module, 'lock_organization', lock)
    connection = object()
    operation = getattr(module, 'validate_read_' + kind)
    if not allowed:
        with pytest.raises(HTTPException) as error:
            await operation(connection, 7, 21)
        assert (error.value.status_code, error.value.detail) == (422, 'Requested item is unavailable.')
    else:
        result, _ = await operation(connection, 7, 21)
        assert result is row
    query.assert_awaited_once_with(connection, 21)
    members.assert_awaited_once_with(connection, 22, [7])
    lock.assert_not_awaited()


@pytest.mark.parametrize('kind', ['task', 'meeting'])
async def test_read_missing_item_rejects_before_membership_lookup(kind, monkeypatch):
    module = load('utils.information.' + ('tasks' if kind == 'task' else 'meetings'))
    monkeypatch.setattr(module, 'load_' + kind + '_detail', AsyncMock(return_value=None))
    members = AsyncMock()
    monkeypatch.setattr(load('utils.information.members'), 'list_organization_members', members)
    with pytest.raises(HTTPException) as error:
        await getattr(module, 'validate_read_' + kind)(object(), 7, 21)
    assert error.value.status_code == 422
    members.assert_not_awaited()


@pytest.mark.parametrize('kind', ['task', 'meeting'])
@pytest.mark.parametrize(('role', 'can_edit', 'visibility', 'allowed'), [
    (None, True, None, False), (2, False, None, False), (3, True, [2], False),
    (3, True, [3], True), (1, True, [3], True),
])
async def test_change_access_locks_before_matching_and_authorizing(kind, role, can_edit, visibility, allowed, monkeypatch):
    module = load('utils.information.' + ('tasks' if kind == 'task' else 'meetings'))
    connection = object()
    events = []
    row = snapshot(task_visibility=visibility) if kind == 'task' else meeting(meeting_visibility=visibility)
    async def lock(*args):
        assert args == (connection, 11)
        events.append('lock')
    async def read(*args):
        assert args == (connection, 21)
        events.append('row')
        return row
    async def members(*args):
        assert args == (connection, 11, [7])
        events.append('authority')
        return [] if role is None else [dict(user_id=7, role_id=role, can_edit_task=can_edit, can_edit_meeting=can_edit)]
    monkeypatch.setattr(module, 'lock_organization', lock)
    monkeypatch.setattr(module, 'load_' + kind + '_row', read)
    monkeypatch.setattr(load('utils.information.members'), 'list_organization_members', members)
    if kind == 'task':
        async def detail(*args):
            assert args == (connection, 21)
            events.append('detail')
            return row
        monkeypatch.setattr(module, 'load_task_detail', detail)
    if not allowed:
        with pytest.raises(HTTPException) as error:
            await getattr(module, 'validate_change_' + kind)(connection, 7, 11, 21)
        assert error.value.status_code == 422
        assert events[:2] == ['lock', 'row'] and events.count('authority') == 1
    else:
        result = await getattr(module, 'validate_change_' + kind)(connection, 7, 11, 21)
        if kind == 'meeting':
            result, member = result
            assert member['role_id'] == role
        assert result is row
        assert events[:2] == ['lock', 'row'] and events.count('authority') == 1


@pytest.mark.parametrize('kind', ['task', 'meeting'])
@pytest.mark.parametrize('row_org', [None, 22])
async def test_change_missing_or_wrong_org_rejects_before_authority(kind, row_org, monkeypatch):
    module = load('utils.information.' + ('tasks' if kind == 'task' else 'meetings'))
    lock = AsyncMock()
    monkeypatch.setattr(module, 'lock_organization', lock)
    monkeypatch.setattr(module, 'load_' + kind + '_row', AsyncMock(return_value=None if row_org is None else dict(org_id=row_org)))
    authority = AsyncMock()
    monkeypatch.setattr(load('utils.information.members'), 'list_organization_members', authority)
    connection = object()
    with pytest.raises(HTTPException) as error:
        await getattr(module, 'validate_change_' + kind)(connection, 7, 11, 21)
    assert (error.value.status_code, error.value.detail) == (422, 'Requested item is unavailable.')
    lock.assert_awaited_once_with(connection, 11)
    authority.assert_not_awaited()


async def test_change_task_without_snapshot_is_unavailable(monkeypatch):
    module = load('utils.information.tasks')
    monkeypatch.setattr(module, 'lock_organization', AsyncMock())
    monkeypatch.setattr(module, 'load_task_row', AsyncMock(return_value=dict(task_id=21, org_id=11)))
    monkeypatch.setattr(load('utils.information.members'), 'list_organization_members',
                        AsyncMock(return_value=[dict(user_id=7, role_id=1, can_edit_task=True, can_edit_meeting=True)]))
    monkeypatch.setattr(module, 'load_task_detail', AsyncMock(return_value=None))
    with pytest.raises(HTTPException) as error:
        await module.validate_change_task(object(), 7, 11, 21)
    assert error.value.status_code == 422


@pytest.mark.parametrize('kind', ['task', 'meeting'])
@pytest.mark.parametrize('mode', ['read', 'change'])
@pytest.mark.parametrize('cancel', [False, True])
async def test_access_helpers_preserve_query_errors(kind, mode, cancel, monkeypatch):
    module = load('utils.information.' + ('tasks' if kind == 'task' else 'meetings'))
    error = asyncio.CancelledError() if cancel else RuntimeError('synthetic lookup failure')
    query = AsyncMock(side_effect=error)
    monkeypatch.setattr(module, 'load_' + kind + ('_detail' if mode == 'read' else '_row'), query)
    monkeypatch.setattr(module, 'lock_organization', AsyncMock())
    args = (object(), 7, 21) if mode == 'read' else (object(), 7, 11, 21)
    with pytest.raises(type(error)) as raised:
        await getattr(module, 'validate_' + mode + '_' + kind)(*args)
    assert raised.value is error
