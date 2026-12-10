"""Read current organization memberships and rosters for chat."""

from typing import Annotated

from pydantic import Strict
from starlette.exceptions import HTTPException
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from utils.common.verify import validate_id
from utils.db.members import list_organization_members
from utils.db.organizations import list_user_organizations
from utils.information.members import validate_member


@tool
async def get_my_organizations(runtime: ToolRuntime) -> list | ToolMessage:
    """Read organization IDs and names the caller is in."""
    context = runtime.context
    try:
        async with context['pool'].connection() as connection:
            rows = await list_user_organizations(connection, context['user_id'])
    except HTTPException:
        return ToolMessage(content='Organizations are unavailable.', status='error',
                           name='get_my_organizations', tool_call_id=runtime.tool_call_id)
    return [{'Organization ID': row['org_id'], 'Organization name': row['org_name']} for row in rows]


@tool
async def get_organization_roster(org_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
    """Read all people in an organization the caller belongs to."""
    context = runtime.context
    try:
        validate_id(org_id, 'org_id')
        async with context['pool'].connection() as connection:
            await validate_member(connection, org_id, context['user_id'])
            members = await list_organization_members(connection, org_id)
    except HTTPException:
        return ToolMessage(content='Organization roster is unavailable.', status='error',
                           name='get_organization_roster', tool_call_id=runtime.tool_call_id)
    return {'Organization ID': org_id, 'Members': [
        {'User ID': member['user_id'], 'Username': member['user_name'],
         'First name': member['first_name'], 'Last name': member['last_name'],
         'Role ID': member['role_id'], 'Role name': member['role_name']}
        for member in members
    ]}
