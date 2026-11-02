# Standard JSON conversion rejects unsupported content without inventing text.
import json
from datetime import UTC, datetime
# Native message serialization is the sole persisted conversation representation.
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, message_to_dict
from psycopg.types.json import Jsonb


# Database reads return stored messages without rewriting their native payloads.
async def load_user_messages(connection, user_id):
    # Message allocation under the user guard determines admitted chat order.
    cursor = await connection.execute(
        'SELECT messages.* FROM messages '
        'JOIN requests USING (request_id) '
        # Other APIs and request-only records cannot contribute chat history.
        'WHERE requests.user_id = %s AND requests.request_api_name = %s '
        'ORDER BY messages.message_id ASC', (user_id, 'chat'),
    )
    return await cursor.fetchall()  # The caller retains connection ownership.


# Error explanations preserve the actual tool result rather than guessing a cause.
def tool_error_description(content):
    if content is None or content == [] or content == {}:
        return None
    # Formatting in a supplied explanation remains part of the stored result.
    if isinstance(content, str):
        return content if content.strip() else None
    return json.dumps(content)  # Unsupported values must fail serialization.


# Conversion finishes before borrowing a database connection for a message batch.
def db_message(message, message_ts):
    if type(message) not in (HumanMessage, AIMessage, ToolMessage):
        raise ValueError('Only finalized conversation messages can be saved.')
    # Validate JSON now; never stringify or discard unsupported native metadata.
    data = message_to_dict(message)
    json.dumps(data)
    error = isinstance(message, ToolMessage) and message.status == 'error'
    # Only tool errors may carry an explanation alongside their native payload.
    return dict(message_type=data['type'], message_data=data, message_ts=message_ts,
                error=error, err_msg=tool_error_description(message.content) if error else None)


# API recording commits before the chat guard or any conversation write.
async def save_request(pool, user_id, request_api_name, request_args, request_ts):
    async with pool.connection() as connection:
        async with connection.transaction():
            # PostgreSQL owns identity allocation; routing metadata is excluded.
            cursor = await connection.execute(
                'INSERT INTO requests (user_id, request_api_name, request_args, request_ts) '
                'VALUES (%s, %s, %s, %s) RETURNING request_id',
                (user_id, request_api_name, Jsonb(request_args), request_ts),
            )  # A failed write propagates through normal transaction cleanup.
            request_id = (await cursor.fetchone())['request_id']
    return request_id  # Both transaction and connection exit before success.


# Initial input and finalized output use separate atomic calls to this writer.
async def save_messages(pool, request_id, messages):
    messages = messages if isinstance(messages, list) else [messages]
    message_ts = datetime.now(UTC)
    # A conversion failure must occur before a connection is borrowed.
    rows = [db_message(message, message_ts) for message in messages]
    message_ids = []
    async with pool.connection() as connection:
        # Even an empty final batch follows the same transaction boundary.
        async with connection.transaction():
            for row in rows:
                # Sequential allocation preserves canonical conversation order.
                cursor = await connection.execute(
                    'INSERT INTO messages '
                    '(request_id, message_type, message_data, message_ts, error, err_msg) '
                    'VALUES (%s, %s, %s, %s, %s, %s) RETURNING message_id',
                    # Native JSON is bound separately from SQL syntax.
                    (request_id, row['message_type'], Jsonb(row['message_data']),
                     row['message_ts'], row['error'], row['err_msg']),
                )
                message_ids.append((await cursor.fetchone())['message_id'])
    # Success includes commit and connection release, without retries or readback.
    return message_ids
