# Startup owns configuration and the database pool, never model or tool clients.
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
# All framework error paths reuse the chat handler's controlled HTTP response.
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool  # Native async pool lifetime and defaults.
from handlers.chat import handle_chat, process_api_http_error
from harness.runners import load_runners


# Resources are initialized once and remain attached to this single API process.
@asynccontextmanager
async def lifespan(app):
    dsn = os.environ.get('DATABASE_DSN')
    if not dsn or not dsn.strip():
        raise ValueError('DATABASE_DSN must be configured.')  # Never expose its value.
    runners = load_runners()
    async with AsyncConnectionPool(conninfo=dsn, open=False, kwargs={'row_factory': dict_row}) as pool:
        app.state.pool = pool
        app.state.runners = runners
        app.state.guards = {}  # One worker is required for this process-local guard.
        yield


# Direct registration preserves one endpoint and one controlled error path.
app = FastAPI(lifespan=lifespan)
app.add_api_route('/chat', handle_chat, methods=['POST'])
app.add_exception_handler(HTTPException, process_api_http_error)
app.add_exception_handler(RequestValidationError, process_api_http_error)
# Streaming functions own errors after the handler returns its response.
app.add_exception_handler(Exception, process_api_http_error)
