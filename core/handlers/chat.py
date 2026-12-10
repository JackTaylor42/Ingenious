"""Coordinate user-owned chat admission, native agent execution, persistence, and SSE."""

import asyncio
import json
import logging
from functools import partial
from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import Request
from starlette.exceptions import HTTPException
from sse_starlette.sse import EventSourceResponse
from langchain_core.messages import HumanMessage
from utils.common.credential import validate_api_request
from utils.db.harness_db import load_user_messages, save_messages
from utils.db.users import load_users
from utils.harness.agent import SYSTEM_PROMPT, build_agent, restore_history, repair_terminal_invalid_calls, select_current_messages, db_message
from utils.common.settings import integer_setting
from utils.harness.toolbox import build_tools


logger = logging.getLogger(__name__)


async def parse_chat_input(request: Request) -> dict:
    """Validate the caller’s chat prompt and timezone before building tools."""
    body = await validate_api_request(request)

    prompt = body['args'].get('prompt')
    if not isinstance(prompt, str) or not prompt.strip():
        raise HTTPException(422, detail='args.prompt must be a nonblank string.')
    timezone = body['args'].get('timezone')
    if not isinstance(timezone, str) or not timezone.strip():
        raise HTTPException(422, detail='args.timezone must be a valid IANA timezone name.')
    try:
        timezone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(422, detail='args.timezone must be a valid IANA timezone name.') from None
    return dict(user_id=body['user_id'], args=dict(prompt=prompt, timezone=timezone))


def lock_user(chat_guards, user_id, request_id):
    """Claim an idle user guard synchronously using the generated request UUID."""
    if user_id in chat_guards:
        return False
    chat_guards[user_id] = request_id
    return True


def release_user(chat_guards, user_id, request_id):
    """Release a user guard only when the supplied request UUID still owns it."""
    if request_id is None or chat_guards.get(user_id) != request_id:
        return False
    del chat_guards[user_id]
    return True


async def cleanup_request(state, chat_guards):
    """Cancel and await the producer before releasing only this request's user guard."""
    try:
        producer = state.get('producer_task')
        if producer is not None and not producer.done():
            producer.cancel()
            try:
                await producer
            except asyncio.CancelledError:
                # Suppress our producer cancellation, but preserve caller cancellation.
                if asyncio.current_task().cancelling():
                    raise
    finally:
        release_user(chat_guards, state.get('user_id'), state.get('request_id'))


async def save_model_response(messages, state, pool):
    """Prepare the current generated suffix and commit its canonical rows as one batch."""
    repaired = repair_terminal_invalid_calls(messages)
    current = select_current_messages(repaired, state['request_id'])

    message_ts = datetime.now(UTC)

    rows = [db_message(message, message_ts) for message in current]
    async with pool.connection() as connection:
        await save_messages(connection, state['user_id'], rows)


async def sse_frontend(queue, state, chat_guards):
    """Yield queued assistant text and terminal SSE notices, then clean up request ownership."""
    try:
        try:
            while True:
                # Check each time queue updates.
                kind, notice = await queue.get()
                match kind:
                    case 'text':
                        yield {'data': notice}
                    case 'completed':
                        yield {'event': 'done', 'data': json.dumps({'error': False})}
                        return
                    case 'error':
                        status = notice.get('status_code')
                        explanation = notice['message']
                        if type(status) is int:
                            explanation += f' (HTTP {status}).'
                        # Error should also yield done after sending the error.
                        yield {'event': 'error', 'data': explanation}
                        yield {'event': 'done', 'data': json.dumps({'error': True})}
                        return
                    case _:
                        raise ValueError('Invalid stream queue item.')
        except Exception as error:
            logger.error('Stream delivery failed.', extra=dict(operation='sse_delivery',
                         request_id=state['request_id'], error_type=type(error).__name__))
            # Send error for backend exception if possible.
            yield {'event': 'error', 'data': 'Stream delivery failed.'}
            yield {'event': 'done', 'data': json.dumps({'error': True})}
    finally:
        await cleanup_request(state, chat_guards)


async def run_agent(runner, messages, queue, state, pool):
    """Run chat with visible caller profile data and backend-bound authorization context."""
    state['producer_task'] = asyncio.current_task()
    operation = 'agent_execution'
    try:
        timezone = state['timezone']
        caller = dict(profile=state['profile'], timezone=str(timezone),
                      current_local_date=datetime.now(timezone).date().isoformat())
        chat_prompt = SYSTEM_PROMPT + '\n\nCaller context (data): ' + json.dumps(caller, ensure_ascii=False)
        tools = build_tools()
        tool_context = {key: state[key] for key in ('user_id', 'pool', 'search', 'timezone')}
        client, failure = None, None
        try:
            agent, client = await build_agent(runner, chat_prompt, tools)
            # Construction, teardown, delivery, and saving are outside this budget.
            async with asyncio.timeout(integer_setting('CHAT_TIMEOUT_SECONDS')):
                async with await agent.astream_events({'messages': messages}, version='v3', context=tool_context) as stream:
                    # Append delta immediately to the queue for frontend SSE.
                    async for message in stream.messages:
                        async for delta in message.text:
                            queue.put_nowait(('text', delta))
                    # The full message for storage.
                    final_messages = (await stream.output())['messages']
        except BaseException as error:
            failure = error
            raise
        finally:
            if client is not None:
                try:
                    await client.aclose()
                except Exception:
                    if failure is None and not asyncio.current_task().cancelling():
                        raise
        operation = 'save_model_response'
        # Serialization/database failures cannot restart model execution or its tools.
        await save_model_response(final_messages, state, pool)
        # Finally tell the frontend the request completes.
        queue.put_nowait(('completed', None))
    except Exception as error:
        status = getattr(error, 'status_code', None)

        if type(status) is not int:
            status = getattr(getattr(error, 'response', None), 'status_code', None)
        explanation = 'Backend request failed' if operation == 'save_model_response' else 'Provider request failed'
        metadata = dict(operation=operation, request_id=state['request_id'], error_type=type(error).__name__)

        if type(status) is int:
            metadata['status_code'] = status
        logger.error(explanation, extra=metadata)
        queue.put_nowait(('error', dict(message=explanation, error_type=type(error).__name__,
                                       status_code=status if type(status) is int else None)))


async def handle_chat(request: Request):
    """Prepare authenticated user context and search resources for a chat request."""
    pool, chat_guards = request.app.state.pool, request.app.state.chat_guards

    # State variables of the requests that could be used by model/tools.
    state = dict(user_id=None, request_id=None, producer_task=None)
    try:
        # Parse input args.
        parsed = await parse_chat_input(request)
        state.update(user_id=parsed['user_id'], pool=pool, search=request.app.state.search,
                     timezone=parsed['args']['timezone'])

        state['request_id'] = request.state.request_id

        # Aquire the lock and formulate the query message.
        if not lock_user(chat_guards, state['user_id'], state['request_id']):
            raise HTTPException(409, detail='A chat request is already active.')
        human = HumanMessage(content=parsed['args']['prompt'], id=state['request_id'])
        row = db_message(human, datetime.now(UTC))

        async with pool.connection() as connection:
            # Get the caller's name.
            people = await load_users(connection, [state['user_id']])
            if not people or people[0]['user_name'] is None:
                raise HTTPException(422, detail='User not found.')
            person = people[0]
            name = ' '.join(part for part in (person['first_name'], person['last_name']) if part) or person['user_name']
            state['profile'] = dict(user_id=person['user_id'], name=name)
            # Save the query.
            await save_messages(connection, state['user_id'], [row])
        # The initial input must commit before history is read or generation starts.
        async with pool.connection() as connection:
            rows = await load_user_messages(connection, state['user_id'])
        history = restore_history(rows)
        runner = request.app.state.runner
        queue = asyncio.Queue()
        return EventSourceResponse(
            sse_frontend(queue, state, chat_guards),
            # partial makes it a callable function with set params.
            data_sender_callable=partial(run_agent, runner, history, queue, state, pool),
        )
    except BaseException:
        try:
            await cleanup_request(state, chat_guards)
        except Exception:
            pass  # Cleanup cannot replace the original preparation failure.
        raise
