"""Minimum-role checks retain actual roles and do not weaken duplicate-user requirements."""
from unittest.mock import AsyncMock

import pytest

from utils.information import members


@pytest.mark.parametrize('threshold', list(members.Role))
async def test_minimum_roles_include_actual_roles_and_missing_members(monkeypatch, threshold):
    query = AsyncMock(return_value=[{'user_id': int(role), 'position': role.name} for role in members.Role])
    monkeypatch.setattr(members, 'list_organization_members', query)
    connection = object()
    result = await members.require_member_roles(connection, 11, [1, 2, 3, 4], [threshold] * 4)
    assert result == {1: (members.Role.Member, members.Role.Member >= threshold),
                      2: (members.Role.Executive, members.Role.Executive >= threshold),
                      3: (members.Role.Leader, members.Role.Leader >= threshold), 4: (None, False)}
    query.assert_awaited_once_with(connection, 11, [1, 2, 3, 4])


@pytest.mark.parametrize('thresholds', [[members.Role.Leader, members.Role.Member],
                                      [members.Role.Member, members.Role.Leader]])
async def test_same_actor_and_target_preserves_stricter_requirement(monkeypatch, thresholds):
    query = AsyncMock(return_value=[{'user_id': 7, 'position': 'Executive'}])
    monkeypatch.setattr(members, 'list_organization_members', query)
    assert await members.require_member_roles(None, 11, [7, 7], thresholds) == {7: (members.Role.Executive, False)}
    query.assert_awaited_once_with(None, 11, [7])


async def test_mismatched_role_lists_reject_before_query(monkeypatch):
    query = AsyncMock()
    monkeypatch.setattr(members, 'list_organization_members', query)
    with pytest.raises(ValueError):
        await members.require_member_roles(None, 11, [7, 8], [members.Role.Member])
    query.assert_not_awaited()
