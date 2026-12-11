"""Own application resources, explicit routes, and controlled HTTP error responses."""

import asyncio
import logging
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from psycopg.rows import dict_row
from psycopg import OperationalError
from psycopg_pool import AsyncConnectionPool, PoolTimeout
from handlers.chat import handle_chat
from handlers.organizations import (handle_read_organization, handle_list_organizations,
                                     handle_search_organizations, handle_register_organization,
                                     handle_delete_organization)
from handlers.members import (handle_add_member, handle_preview_member_role, handle_change_member_role,
                             handle_remove_member, handle_leave_organization)
from handlers.roles import (get_org_role_list, handle_create_role, handle_update_role,
                            handle_set_default_role, handle_delete_role)
from handlers.tasks import (handle_list_tasks, handle_create_task, handle_read_task, handle_read_task_history,
                           handle_change_task_overview, handle_change_task_to_dos, handle_change_task_due_date,
                           handle_change_task_status, handle_change_task_visibility, handle_change_task_assignees,
                           handle_delete_task)
from handlers.meetings import (handle_list_meetings, handle_read_meeting, handle_preview_meeting_visibility,
                              handle_change_meeting_visibility, handle_delete_meeting, handle_generate_meeting_summary,
                              handle_read_proposed_task, handle_apply_proposed_tasks)
from handlers.users import handle_create_user, handle_login_user, handle_logout_user, handle_delete_user
from handlers.zoom import (handle_zoom_callback, handle_connect_zoom, handle_check_zoom_meeting,
                           handle_add_zoom_meeting, handle_zoom_meeting_sessions, handle_zoom_meeting_transcript)
from utils.common.settings import path_setting, setting
from utils.harness.runners import load_runner
from utils.harness.toolbox import build_tools, load_tool_call_limits
from utils.search.embedding import load_embedding_model
from utils.search.keyword import open_keyword_index


logging.basicConfig()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    """Own bounded optional search resources alongside the existing application resources."""
    dsn = setting('DATABASE_DSN')
    if not dsn or not dsn.strip():
        raise ValueError('DATABASE_DSN must be configured.')
    
    # Model instances are reused by requests in each application profile.
    runner = load_runner()
    summary_runner = load_runner(profile='summary')
    build_tools()
    load_tool_call_limits()

    # row_factory returns db cursor in dict
    async with AsyncConnectionPool(conninfo=dsn, open=False, kwargs={'row_factory': dict_row}) as pool, httpx.AsyncClient() as client:
        # Client for sending request to zoom
        app.state.zoom_client = client
        app.state.pool = pool
        app.state.runner = runner
        app.state.summary_runner = summary_runner
        # Prevent two simultaneous chat requests from the same user.
        app.state.chat_guards = {}
        # Prevent two simultaneous requests to modify the same meeting record.
        app.state.meeting_guards = {}
        # RAG search settings.
        search = dict(session=None, tokenizer=None,
                      index=None, writer=None, writer_lock=asyncio.Lock(), inference_lock=asyncio.Lock(),
                      transcript_directory=path_setting('TRANSCRIPT_DIRECTORY'))
        # The embedding model.
        model_directory = path_setting('EMBEDDING_MODEL_DIRECTORY')
        if model_directory is not None:
            try:
                search.update(await asyncio.to_thread(load_embedding_model, model_directory))
            except Exception as error:
                logger.warning('Embedding model unavailable', extra=dict(error_type=type(error).__name__))
        # The Tantivy BM25 keyword search indexing database.
        index_directory = path_setting('SEARCH_INDEX_DIRECTORY')
        if index_directory is not None:
            try:
                search.update(await asyncio.to_thread(open_keyword_index, index_directory))
            except Exception as error:
                logger.warning('Keyword index unavailable', extra=dict(error_type=type(error).__name__))
        app.state.search = search
        try:
            yield
        finally:
            search.clear()


app = FastAPI(lifespan=lifespan)


async def process_api_http_error(request, error):
    """Return controlled HTTP details and log safe metadata or one unexpected traceback."""
    http_error = isinstance(error, HTTPException)
    database_error = isinstance(error, PoolTimeout) or (
        isinstance(error, OperationalError) and (error.sqlstate is None or error.sqlstate.startswith('08')))
    status = error.status_code if http_error else 500

    explanation = error.detail if http_error else 'Internal server error.'
    headers = error.headers if http_error else None
    if database_error:
        status, explanation = 503, 'Database is unavailable.'

    metadata = dict(operation='http_request', status_code=status, error_type=type(error).__name__)
    request_id = getattr(request.state, 'request_id', None)
    if request_id is not None:
        metadata['request_id'] = request_id
    if http_error or database_error:
        logger.error('HTTP request failed.', extra=metadata)
    else:
        logger.error('Unexpected backend error.', exc_info=error, extra=metadata)
    return JSONResponse({'detail': explanation}, status_code=status, headers=headers)


# Return unexpected errors without re-raising them, so Granian does not log the same failure again.
# This catches errors while obtaining the response, not failures during later streaming or delivery.
@app.middleware('http')
async def handle_unexpected_error(request, call_next):
    """Format unexpected failures before response start while allowing cancellation to propagate."""
    try:
        return await call_next(request)
    except Exception as error:
        return await process_api_http_error(request, error)


# Deliberate HTTP errors keep their status and detail without reaching our middleware's except block.
app.add_exception_handler(HTTPException, process_api_http_error)
# Fallback for errors escaping our middleware, including failures during response delivery.
# Starlette calls this handler, then re-raises the error, so Granian may also log it.
# Once a response SSE has started, this handler can log the failure but cannot replace it with JSON.
app.add_exception_handler(Exception, process_api_http_error)


app.add_api_route('/oauth/zoom/callback', handle_zoom_callback, methods=['GET'], status_code=302)
app.add_api_route('/zoom/connect', handle_connect_zoom, methods=['POST'], status_code=204)
app.add_api_route('/zoom/meeting/check', handle_check_zoom_meeting, methods=['POST'], status_code=200)
app.add_api_route('/zoom/meeting/add', handle_add_zoom_meeting, methods=['POST'], status_code=201)
app.add_api_route('/zoom/meeting/sessions', handle_zoom_meeting_sessions, methods=['POST'], status_code=200)
app.add_api_route('/zoom/meeting/transcript', handle_zoom_meeting_transcript, methods=['POST'], status_code=204)
app.add_api_route('/chat', handle_chat, methods=['POST'])
app.add_api_route('/organizations/read', handle_read_organization, methods=['POST'], status_code=200)
app.add_api_route('/organizations/list', handle_list_organizations, methods=['POST'], status_code=200)
app.add_api_route('/organizations/search', handle_search_organizations, methods=['POST'], status_code=200)
app.add_api_route('/organizations/register', handle_register_organization, methods=['POST'], status_code=201)
app.add_api_route('/organizations/delete', handle_delete_organization, methods=['POST'], status_code=204)
app.add_api_route('/organizations/add-member', handle_add_member, methods=['POST'], status_code=204)
app.add_api_route('/organizations/member-role-preview', handle_preview_member_role, methods=['POST'], status_code=200)
app.add_api_route('/organizations/member-role', handle_change_member_role, methods=['POST'], status_code=204)
app.add_api_route('/organizations/roles/list', get_org_role_list, methods=['POST'], status_code=200)
app.add_api_route('/organizations/roles/create', handle_create_role, methods=['POST'], status_code=201)
app.add_api_route('/organizations/roles/update', handle_update_role, methods=['POST'], status_code=204)
app.add_api_route('/organizations/roles/set-default', handle_set_default_role, methods=['POST'], status_code=204)
app.add_api_route('/organizations/roles/delete', handle_delete_role, methods=['POST'], status_code=204)
app.add_api_route('/organizations/remove-member', handle_remove_member, methods=['POST'], status_code=204)
app.add_api_route('/organizations/leave', handle_leave_organization, methods=['POST'], status_code=204)
app.add_api_route('/users/delete', handle_delete_user, methods=['POST'], status_code=204)
app.add_api_route('/users/create', handle_create_user, methods=['POST'], status_code=201)
app.add_api_route('/users/login', handle_login_user, methods=['POST'], status_code=200)
app.add_api_route('/users/logout', handle_logout_user, methods=['POST'], status_code=204)
app.add_api_route('/tasks/list', handle_list_tasks, methods=['POST'], status_code=200)
app.add_api_route('/tasks/create', handle_create_task, methods=['POST'], status_code=201)
app.add_api_route('/tasks/read', handle_read_task, methods=['POST'], status_code=200)
app.add_api_route('/tasks/history', handle_read_task_history, methods=['POST'], status_code=200)
app.add_api_route('/tasks/overview', handle_change_task_overview, methods=['POST'], status_code=204)
app.add_api_route('/tasks/to-dos', handle_change_task_to_dos, methods=['POST'], status_code=204)
app.add_api_route('/tasks/due-date', handle_change_task_due_date, methods=['POST'], status_code=204)
app.add_api_route('/tasks/status', handle_change_task_status, methods=['POST'], status_code=204)
app.add_api_route('/tasks/visibility', handle_change_task_visibility, methods=['POST'], status_code=204)
app.add_api_route('/tasks/assignees', handle_change_task_assignees, methods=['POST'], status_code=204)
app.add_api_route('/tasks/delete', handle_delete_task, methods=['POST'], status_code=204)
app.add_api_route('/meetings/list', handle_list_meetings, methods=['POST'], status_code=200)
app.add_api_route('/meetings/read', handle_read_meeting, methods=['POST'], status_code=200)
app.add_api_route('/meetings/summary', handle_generate_meeting_summary, methods=['POST'], status_code=204)
app.add_api_route('/meetings/visibility-preview', handle_preview_meeting_visibility, methods=['POST'], status_code=200)
app.add_api_route('/meetings/visibility', handle_change_meeting_visibility, methods=['POST'], status_code=204)
app.add_api_route('/meetings/delete', handle_delete_meeting, methods=['POST'], status_code=204)
app.add_api_route('/meetings/proposed-task', handle_read_proposed_task, methods=['POST'], status_code=200)
app.add_api_route('/meetings/apply-tasks', handle_apply_proposed_tasks, methods=['POST'], status_code=201)
