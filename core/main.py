# Startup owns configuration and the database pool, never model or tool clients.
import os
import logging
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI
# DEPRECATED: All framework error paths reuse the chat handler's controlled HTTP response.
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool  # Native async pool lifetime and defaults.
from handlers.chat import handle_chat
from handlers.organizations import (handle_read_organization, handle_list_organizations,
                                     handle_search_organizations, handle_register_organization,
                                     handle_delete_organization)
from handlers.members import (handle_add_member, handle_preview_member_role, handle_change_member_role,
                             handle_transfer_leadership, handle_remove_member, handle_leave_organization)
from handlers.tasks import (handle_list_tasks, handle_create_task, handle_read_task, handle_read_task_history,
                           handle_change_task_overview, handle_change_task_to_dos, handle_change_task_due_date,
                           handle_change_task_status, handle_change_task_visibility, handle_change_task_assignees,
                           handle_delete_task)
from handlers.meetings import (handle_list_meetings, handle_read_meeting, handle_preview_meeting_visibility,
                              handle_change_meeting_visibility, handle_delete_meeting)
from handlers.users import handle_delete_user
from handlers.zoom import handle_zoom_callback, handle_connect_zoom
from utils.harness.runners import load_runners

# Shared diagnostics remain independent of any particular API's error details.
logging.basicConfig()
logger = logging.getLogger(__name__)


# Resources are initialized once and remain attached to this single API process.
@asynccontextmanager
async def lifespan(app):
    dsn = os.environ.get('DATABASE_DSN')
    if not dsn or not dsn.strip():
        raise ValueError('DATABASE_DSN must be configured.')  # Never expose its value.
    runners = load_runners()
    async with AsyncConnectionPool(conninfo=dsn, open=False, kwargs={'row_factory': dict_row}) as pool, httpx.AsyncClient() as client:
        app.state.zoom_client = client
        app.state.pool = pool # Database pool.
        app.state.runners = runners # LLM runner configuration.
        app.state.guards = {}  # One user should only be making one chat api call at the same time.
        yield


# Framework and backend errors expose only code-authored HTTP explanations.
async def process_api_http_error(request, error):
    http_error = isinstance(error, HTTPException)
    status = error.status_code if http_error else 500
    # Provider text, validation inputs, and traceback detail cannot enter replies.
    explanation = error.detail if http_error else 'Internal server error.'
    headers = error.headers if http_error else None
    # DEPRECATED: Request identity is available only after API recording has succeeded.
    metadata = dict(operation='http_request', status_code=status, error_type=type(error).__name__)
    request_id = getattr(request.state, 'request_id', None)
    if request_id is not None:
        metadata['request_id'] = request_id
    if http_error:
        # Log fixed text even when the intentional HTTP reply has a specific detail.
        logger.error('HTTP request failed.', extra=metadata)  # Never append raw exception text.
    else:
        logger.error('Unexpected backend error.', exc_info=error, extra=metadata)
    return JSONResponse({'detail': explanation}, status_code=status, headers=headers)


# Direct registration preserves one endpoint and one controlled error path.
app = FastAPI(lifespan=lifespan)


@app.middleware('http')
async def handle_unexpected_error(request, call_next):
    try:
        return await call_next(request)
    except Exception as error:
        return await process_api_http_error(request, error)


app.add_api_route('/oauth/zoom/callback', handle_zoom_callback, methods=['GET'], status_code=302)
app.add_api_route('/zoom/connect', handle_connect_zoom, methods=['POST'], status_code=204)
app.add_api_route('/chat', handle_chat, methods=['POST'])
app.add_api_route('/organizations/read', handle_read_organization, methods=['POST'], status_code=200)
app.add_api_route('/organizations/list', handle_list_organizations, methods=['POST'], status_code=200)
app.add_api_route('/organizations/search', handle_search_organizations, methods=['POST'], status_code=200)
app.add_api_route('/organizations/register', handle_register_organization, methods=['POST'], status_code=201)
app.add_api_route('/organizations/delete', handle_delete_organization, methods=['POST'], status_code=204)
app.add_api_route('/organizations/add-member', handle_add_member, methods=['POST'], status_code=204)
app.add_api_route('/organizations/member-role-preview', handle_preview_member_role, methods=['POST'], status_code=200)
app.add_api_route('/organizations/member-role', handle_change_member_role, methods=['POST'], status_code=204)
app.add_api_route('/organizations/transfer-leadership', handle_transfer_leadership, methods=['POST'], status_code=204)
app.add_api_route('/organizations/remove-member', handle_remove_member, methods=['POST'], status_code=204)
app.add_api_route('/organizations/leave', handle_leave_organization, methods=['POST'], status_code=204)
app.add_api_route('/users/delete', handle_delete_user, methods=['POST'], status_code=204)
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
app.add_api_route('/meetings/visibility-preview', handle_preview_meeting_visibility, methods=['POST'], status_code=200)
app.add_api_route('/meetings/visibility', handle_change_meeting_visibility, methods=['POST'], status_code=204)
app.add_api_route('/meetings/delete', handle_delete_meeting, methods=['POST'], status_code=204)
app.add_exception_handler(HTTPException, process_api_http_error)
# Streaming functions own errors after the handler returns its response.
app.add_exception_handler(Exception, process_api_http_error)
