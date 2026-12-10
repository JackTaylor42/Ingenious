"""Guard-related tools."""

import asyncio
from contextlib import contextmanager
from fastapi import HTTPException


async def shield_operation(operation, *args, **kwargs):
    """Await blocking work to completion before releasing its guard and return its result."""
    async def execute():
        # Operation is sync. Use to-thread to run it in a different thread and wrap it to be a coroutine.
        try:
            return True, await asyncio.to_thread(operation, *args, **kwargs)
        # Do not immediately raise an error.
        except Exception as error:
            return False, error

    # Create a task from the coroutine to eagerly run it.
    task = asyncio.create_task(execute())
    try:
        # Prevent cascading cancellation to the task.
        await asyncio.shield(task)
    # Catch the CancelledError raised by the shield.
    except asyncio.CancelledError:
        # Now the previous shield is no longer usable.
        # Don't raise it back to the caller immediately.
        # This will cause the caller to proceed to the finally block.
        # Instead, repeat shielding to prevent following cancellations before task is done.
        # If a cancellation arrives, the shield is not usable and returns a CancelledError,
        # which will cause the loop to re-execute and generate another shield.
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                # go back to the loop instead of handling the error.
                pass
        # After the task is done, make sure it still raises CancelledError to the caller.
        raise
    # If it's not cancelled, check result, which stores the exception raised in operation.
    succeeded, result = task.result()
    if succeeded:
        return result
    raise result


@contextmanager
def claim_meeting_guard(request, meeting_id):
    """Hold a process-local claim through publication or transaction completion."""
    guards = request.app.state.meeting_guards
    if meeting_id in guards:
        raise HTTPException(409, detail='Meeting processing is already in progress.')
    owner = request.state.request_id
    guards[meeting_id] = owner
    try:
        yield
    finally:
        if guards.get(meeting_id) == owner:
            del guards[meeting_id]
