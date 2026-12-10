"""Role IDs control visibility without an ordering or an editor privilege bypass."""
import pytest

from utils.information.members import can_view


@pytest.mark.parametrize(('role_id', 'visibility', 'allowed'), [
    (None, None, False),
    (None, [2, 4], False),
    (1, [], True),
    (1, [4], True),
    (2, None, True),
    (2, [], False),
    (2, [2, 4], True),
    (3, [2, 4], False),
    (4, [2, 4], True),
    (5, [2, 4], False),
])
def test_can_view_uses_membership_and_exact_role_id(role_id, visibility, allowed):
    assert can_view(role_id, visibility) is allowed
