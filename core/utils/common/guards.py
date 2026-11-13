"""Guard-related tools."""

import asyncio


async def shield_operation(operation, *args, **kwargs):
    """Keep the caller to await for operation to end when caller receives cancellation."""
    async def execute():
        # Operation is sync. Use to-thread to run it in a different thread and wrap it to be a coroutine.
        try:
            await asyncio.to_thread(operation, *args, **kwargs)
        # Do not immediately raise an error.
        except Exception as error:
            return error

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
    if task.result() is not None:
        raise task.result()
