"""Search passages visible to the authenticated chat user."""

from langchain.tools import ToolRuntime, tool
from utils.search.retrieval import search_chunks


@tool
async def search_information(
    query: str,
    runtime: ToolRuntime,
    org_id: int | None = None,
    creation_start_date: str | None = None,
    creation_end_date: str | None = None,
    due_start_date: str | None = None,
    due_end_date: str | None = None,
    assignee_ids: list[int] | None = None,
) -> list | str:
    """Search accessible query-related passages with optional organization, date, and assignment filters."""
    context = runtime.context
    passages = await search_chunks(
        context['pool'], context['search'], context['user_id'], query,
        caller_timezone=context['timezone'], org_id=org_id,
        creation_start_date=creation_start_date, creation_end_date=creation_end_date,
        due_start_date=due_start_date, due_end_date=due_end_date, assignee_ids=assignee_ids,
    )
    # LangChain treats an empty list as content blocks, which some providers reject in tool messages.
    return passages or '[]'
