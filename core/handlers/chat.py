# The handler keeps HTTP preparation and request-attached streaming in one module.
import asyncio
import json
import logging
# Arrival time is captured before reading or validating the request body.
from datetime import UTC, datetime
from functools import partial
from fastapi import Request
# Framework validation uses controlled explanations rather than raw error details.
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse  # The response owns sibling tasks.
from langchain_core.messages import HumanMessage
from db.common import check_user
from db.harness_db import load_user_messages, save_messages, save_request
# Pure history helpers and native construction retain their one-way import boundary.
from harness.agent import build_agent, restore_history, repair_terminal_invalid_calls, select_current_messages
from harness.runners import order_runners

# Diagnostics are emitted directly where failures are owned.
logger = logging.getLogger(__name__)


# Parse only the chat contract; provider and history overrides never reach routing.
def parse_chat_input(body):
    if not isinstance(body, dict) or type(body.get('user_id')) is not int:
        raise HTTPException(422)
    # The prompt remains unchanged after the nonblank check.
    args = body.get('args')
    prompt = args.get('prompt') if isinstance(args, dict) else None
    if not isinstance(prompt, str) or not prompt.strip():
        raise HTTPException(422)  # Invalid input must not create database records.
    return dict(user_id=body['user_id'], args=dict(prompt=prompt))


# Synchronous admission is atomic within the single event loop.
def lock_user(guards, user_id, request_id):
    if user_id in guards:
        return False
    guards[user_id] = request_id  # Request recording already committed this identity.
    return True


# A stale or rejected request must never release another request's guard.
def release_user(guards, user_id, request_id):
    if request_id is None or guards.get(user_id) != request_id:
        return False
    del guards[user_id]  # Matching ownership is the sole release condition.
    return True


# Framework and backend errors expose only code-authored HTTP explanations.
async def process_api_http_error(request, error):
    status = (422 if isinstance(error, RequestValidationError) else
              error.status_code if isinstance(error, HTTPException) else 500)
    # Provider text, validation inputs, and traceback detail cannot enter replies.
    explanation = {404: 'User or resource not found.', 405: 'Method not allowed.',
                   409: 'A chat request is already active.', 422: 'Invalid request input.',
                   500: 'Backend request failed.'}.get(status, 'Request failed.')
    # Request identity is available only after API recording has succeeded.
    metadata = dict(operation='http_request', status_code=status, error_type=type(error).__name__)
    request_id = getattr(request.state, 'request_id', None)
    if request_id is not None:
        metadata['request_id'] = request_id
    logger.error(explanation, extra=metadata)  # Never append raw exception text.
    return JSONResponse({'detail': explanation}, status_code=status)


# Producer teardown must complete before another chat can acquire this user's guard.
async def cleanup_request(state, guards):
    try:
        producer = state.get('producer_task')
        if producer is not None and not producer.done():
            # The response owns scheduling; cleanup only stops its existing producer.
            producer.cancel()
            try:
                await producer
            except asyncio.CancelledError:
                # Suppress our producer cancellation, but preserve caller cancellation.
                if asyncio.current_task().cancelling():
                    raise
    finally:
        # Cleanup failure cannot strand ownership or release another request's guard.
        release_user(guards, state.get('user_id'), state.get('request_id'))


# Successful final output is repaired and saved once, outside provider fallback.
async def save_model_response(messages, state, pool):
    repaired = repair_terminal_invalid_calls(messages)
    current = select_current_messages(repaired, state['human_message_id'])
    # The writer owns serialization and one atomic transaction for the entire batch.
    await save_messages(pool, state['request_id'], current)


# The sender reports completion only after the producer's final save succeeded.
async def sse_frontend(queue, state, guards):
    try:
        try:
            while True:
                # Unbounded request-local buffering lets generation progress independently.
                kind, notice = await queue.get()
                match kind:
                    case 'text':
                        yield {'data': notice}  # Only plain assistant text reaches the wire.
                    case 'completed':
                        yield {'event': 'done', 'data': json.dumps({'error': False})}
                        return
                    case 'error':
                        # Notices contain controlled metadata, never exception/response objects.
                        status = notice.get('status_code')
                        explanation = notice['message']
                        if type(status) is int:
                            explanation += f' (HTTP {status}).'
                        # Only permitted diagnostic fields are carried from the producer.
                        metadata = dict(operation='sse_delivery', request_id=state['request_id'])
                        if type(status) is int:
                            metadata['status_code'] = status
                        # Exception class names are safe metadata, unlike exception messages.
                        if notice.get('error_type'):
                            metadata['error_type'] = notice['error_type']
                        logger.error(explanation, extra=metadata)  # No raw exception text.
                        yield {'event': 'error', 'data': explanation}
                        yield {'event': 'done', 'data': json.dumps({'error': True})}
                        return
                    case _:  # Invalid internal items take the controlled delivery-error path.
                        raise ValueError('Invalid stream queue item.')
        except Exception as error:
            logger.error('Stream delivery failed.', extra=dict(operation='sse_delivery',
                         request_id=state['request_id'], error_type=type(error).__name__))
            # Transport failures occur after yield and remain owned by the response library.
            yield {'event': 'error', 'data': 'Stream delivery failed.'}
            yield {'event': 'done', 'data': json.dumps({'error': True})}
    finally:
        await cleanup_request(state, guards)  # Cancellation produces no terminal events.


# One native invocation owns all model/tool rounds and fixes routing at first output.
async def run_agent(runners, messages, queue, state, pool):
    state['producer_task'] = asyncio.current_task()
    operation = 'agent_execution'
    try:
        # Each candidate is attempted once using the same saved input and history.
        for candidate in runners:
            # Construction owns partial handles; only returned clients reach this scope.
            clients, message, failure = [], None, None
            output_started = False
            try:
                agent, clients = await build_agent(candidate, state)
                # Construction, teardown, delivery, and saving are outside this budget.
                async with asyncio.timeout(120):
                    async with await agent.astream_events({'messages': messages}, version='v3') as stream:
                        async for message in stream.messages:
                            async for delta in message.text:
                                # Queue insertion never waits for frontend transport.
                                output_started = True
                                queue.put_nowait(('text', delta))
                            output_started = True
                        final_messages = (await stream.output())['messages']
                        # Successful empty output also fixes this candidate.
                        output_started = True
            except Exception as error:
                failure = error
                # Failed text projection may have already consumed reasoning/tool output.
                if not output_started and message is not None:
                    try:
                        async for event in message:
                            # Block progress fixes routing even when no text delta exists.
                            if event['event'] in ('content-block-start', 'content-block-delta',
                                                  'content-block-finish', 'message-finish'):
                                # Public replay distinguishes progress from local start notices.
                                output_started = True
                                break
                    except (Exception, asyncio.CancelledError):
                        if asyncio.current_task().cancelling():
                            raise  # External cancellation never becomes provider fallback.
            finally:
                cleanup_error = None
                for client in clients:
                    # Attempt every owned transport even after an ordinary close failure.
                    try:
                        if hasattr(client, 'aclose'):
                            await client.aclose()
                        else:
                            client.close()  # Native sync transport teardown is non-awaitable.
                    except Exception as error:
                        cleanup_error = cleanup_error or error
                if cleanup_error is not None and not asyncio.current_task().cancelling():
                    # Cleanup failures terminate routing, preserving an earlier failure.
                    raise failure or cleanup_error
            if failure is not None:
                if output_started:
                    raise failure
                # Startup failures may advance only after successful resource cleanup.
                logger.error('Agent startup failed.', extra=dict(operation='agent_startup',
                             request_id=state['request_id'], error_type=type(failure).__name__))
                continue
            break  # Successful generation exits routing before final message saving.
        else:
            # Exhaustion produces exactly one controlled terminal item after SSE opens.
            queue.put_nowait(('error', dict(message='No available runner could complete the request.')))
            return
        operation = 'save_model_response'
        # Serialization/database failures cannot restart model execution or its tools.
        await save_model_response(final_messages, state, pool)
        queue.put_nowait(('completed', None))
    except Exception as error:
        status = getattr(error, 'status_code', None)
        # Read only public numeric fields; raw exception text remains local.
        if type(status) is not int:
            status = getattr(getattr(error, 'response', None), 'status_code', None)
        explanation = 'Backend request failed' if operation == 'save_model_response' else 'Provider request failed'
        metadata = dict(operation=operation, request_id=state['request_id'], error_type=type(error).__name__)
        # Unknown or nonnumeric status fields are omitted from both logs and notices.
        if type(status) is int:
            metadata['status_code'] = status
        logger.error(explanation, extra=metadata)  # No traceback or runner identifiers.
        queue.put_nowait(('error', dict(message=explanation, error_type=type(error).__name__,
                                       status_code=status if type(status) is int else None)))


# Preparation commits accepted input before exposing request-attached generation.
async def handle_chat(request: Request):
    request_ts = datetime.now(UTC)
    pool, guards = request.app.state.pool, request.app.state.guards
    # A partial preparation has no guard ownership until request recording succeeds.
    state = dict(user_id=None, request_id=None, producer_task=None)
    try:
        # Parse failures precede user validation and all database mutations.
        try:
            body = await request.json()
        except json.JSONDecodeError:
            raise HTTPException(422) from None  # Malformed bodies leave no API record.
        parsed = parse_chat_input(body)
        state['user_id'] = parsed['user_id']
        async with pool.connection() as connection:
            if not await check_user(connection, state['user_id']):
                raise HTTPException(404)  # This prototype checks existence only.
        state['request_id'] = await save_request(
            pool, state['user_id'], 'chat', parsed['args'], request_ts,
        )
        request.state.request_id = state['request_id']
        # Busy requests retain the API record but never save a conversation message.
        if not lock_user(guards, state['user_id'], state['request_id']):
            raise HTTPException(409)
        state['human_message_id'] = str(state['request_id'])
        human = HumanMessage(content=parsed['args']['prompt'], id=state['human_message_id'])
        # Every message insertion is protected by the same user's guard.
        await save_messages(pool, state['request_id'], human)
        async with pool.connection() as connection:
            rows = await load_user_messages(connection, state['user_id'])
        history = restore_history(rows)  # The saved prompt is already present once.
        runners = order_runners(request.app.state.runners)
        queue = asyncio.Queue()
        return EventSourceResponse(
            sse_frontend(queue, state, guards),
            # The response library starts both activities only after the handler returns.
            data_sender_callable=partial(run_agent, runners, history, queue, state, pool),
        )
    except BaseException:
        try:
            await cleanup_request(state, guards)  # Preserve committed input on every failure.
        except Exception:
            pass  # Cleanup cannot replace the original preparation failure.
        raise
