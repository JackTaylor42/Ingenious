"""Read accessible meeting source text for chat."""

from typing import Annotated

from pydantic import Strict
from starlette.exceptions import HTTPException
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import ToolMessage
from utils.common.verify import validate_id
from utils.information.meetings import load_meeting_markdown, validate_read_meeting


@tool
async def get_meeting_summary(meeting_id: Annotated[int, Strict()], runtime: ToolRuntime) -> dict | ToolMessage:
    """Read identifiers and complete Markdown for an accessible meeting."""
    context = runtime.context
    try:
        validate_id(meeting_id, 'meeting_id')
        async with context['pool'].connection() as connection:
            meeting, _ = await validate_read_meeting(connection, context['user_id'], meeting_id)
        if meeting['transcript_status'] != 'ready':
            raise HTTPException(422, detail='Meeting transcript is not ready.')
        try:
            markdown = await load_meeting_markdown(meeting_id, context['search'].get('transcript_directory'))
        except (OSError, ValueError):
            raise HTTPException(422, detail='Meeting summary could not be read.') from None
    except HTTPException:
        return ToolMessage(content='Meeting summary is unavailable.', status='error',
                           name='get_meeting_summary', tool_call_id=runtime.tool_call_id)
    return {'Meeting ID': meeting_id, 'Organization ID': meeting['org_id'], 'Zoom summary Markdown': markdown}
