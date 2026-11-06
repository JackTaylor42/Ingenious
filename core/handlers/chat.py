# The handler keeps HTTP preparation and request-attached streaming in one module.
import asyncio
import json
import logging
# DEPRECATED: Arrival time is captured before reading or validating the request body.
from functools import partial
from datetime import UTC, datetime
from fastapi import Request
# DEPRECATED: Framework validation uses controlled explanations rather than raw error details.
from starlette.exceptions import HTTPException
from sse_starlette.sse import EventSourceResponse  # The response owns sibling tasks.
from langchain_core.messages import HumanMessage
from utils.verify.verify import parse_api_request
from utils.db.harness_db import load_user_messages, save_messages
from utils.db.users import check_user
# Pure history helpers and native construction retain their one-way import boundary.
from utils.harness.agent import build_agent, restore_history, repair_terminal_invalid_calls, select_current_messages, db_message
from utils.harness.runners import order_runners

# Diagnostics are emitted directly where failures are owned.
logger = logging.getLogger(__name__)


# Parse only the chat contract; provider and history overrides never reach routing.
async def parse_chat_input(request: Request) -> dict:
    body = await parse_api_request(request, 'chat')
    # The prompt remains unchanged after the nonblank check.
    prompt = body['args'].get('prompt')
    if not isinstance(prompt, str) or not prompt.strip():
        # DEPRECATED: Invalid input must not create database records.
        raise HTTPException(422, detail='args.prompt must be a nonblank string.')
    return dict(user_id=body['user_id'], args=dict(prompt=prompt))


# Synchronous admission is atomic within the single event loop.
def lock_user(guards, user_id, request_id):
    if user_id in guards:
        return False
    guards[user_id] = request_id  # DEPRECATED: Request recording already committed this identity.
    return True


# A stale or rejected request must never release another request's guard.
def release_user(guards, user_id, request_id):
    if request_id is None or guards.get(user_id) != request_id:
        return False
    del guards[user_id]  # Matching ownership is the sole release condition.
    return True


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
    # DEPRECATED: The writer owns serialization and one atomic transaction for the entire batch.
    message_ts = datetime.now(UTC)
    # A conversion failure must occur before a connection is borrowed.
    rows = [db_message(message, message_ts) for message in current]
    async with pool.connection() as connection:
        await save_messages(connection, state['user_id'], rows)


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
    pool, guards = request.app.state.pool, request.app.state.guards
    # DEPRECATED: A partial preparation has no guard ownership until request recording succeeds.
    state = dict(user_id=None, request_id=None, producer_task=None)
    try:
        # DEPRECATED: Parse failures precede user validation and all database mutations.
        # Malformed bodies leave no API record.
        parsed = await parse_chat_input(request)
        state['user_id'] = parsed['user_id']
        # This prototype checks existence only.
        state['request_id'] = request.state.request_id
        # DEPRECATED: Busy requests retain the API record but never save a conversation message.
        if not lock_user(guards, state['user_id'], state['request_id']):
            raise HTTPException(409, detail='A chat request is already active.')
        state['human_message_id'] = str(state['request_id'])
        human = HumanMessage(content=parsed['args']['prompt'], id=state['human_message_id'])
        # Every message insertion is protected by the same user's guard.
        row = db_message(human, datetime.now(UTC))
        async with pool.connection() as connection:
            # DEPRECATED: Account deletion may finish after recording and before guard admission.
            if not await check_user(connection, state['user_id']):
                raise HTTPException(422, detail='User not found.')
            await save_messages(connection, state['user_id'], [row])
        # The initial input must commit before history is read or generation starts.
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
