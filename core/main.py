# Startup owns configuration and the database pool, never model or tool clients.
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
# DEPRECATED: All framework error paths reuse the chat handler's controlled HTTP response.
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool  # Native async pool lifetime and defaults.
from handlers.chat import handle_chat
from utils.harness.runners import load_runners

# Shared diagnostics remain independent of any particular API's error details.
logger = logging.getLogger(__name__)


# Resources are initialized once and remain attached to this single API process.
@asynccontextmanager
async def lifespan(app):
    dsn = os.environ.get('DATABASE_DSN')
    if not dsn or not dsn.strip():
        raise ValueError('DATABASE_DSN must be configured.')  # Never expose its value.
    runners = load_runners()
    async with AsyncConnectionPool(conninfo=dsn, open=False, kwargs={'row_factory': dict_row}) as pool:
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
    # Request identity is available only after API recording has succeeded.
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


app.add_api_route('/chat', handle_chat, methods=['POST'])
app.add_exception_handler(HTTPException, process_api_http_error)
# Streaming functions own errors after the handler returns its response.
app.add_exception_handler(Exception, process_api_http_error)
