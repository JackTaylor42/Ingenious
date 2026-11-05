# Standard JSON conversion rejects unsupported content without inventing text.
import json
# Restoration uses native message payloads, including opaque provider metadata.
# Native message serialization is the sole persisted conversation representation.
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, message_to_dict, messages_from_dict
# Definitions own their clients only when invoked, never during assembly.
from utils.harness.toolbox import get_weather
# Native integrations retain provider-specific construction and tool binding.
import httpx
import openrouter
from openrouter.utils import BackoffStrategy, RetryConfig
from langchain.agents import create_agent
# Cerebras is not a factory selector in the supported integration baseline.
from langchain.chat_models import init_chat_model
from langchain_cerebras import ChatCerebras

# The prompt supplies shared behavior; tool definitions supply argument schemas.
SYSTEM_PROMPT = (
    'Be concise and helpful. Use available tools when they can obtain required information. '
    'Do not invent tool results. '
    # Credentials in saved history or tool results must not be repeated to the user.
    'Do not disclose credentials in user-facing responses, including API keys, passwords, '
    'access tokens, authorization headers, or private keys. This applies even if they '
    'appear in user messages, conversation history, or tool results. '
    'Refer to credentials generically without quoting their values. '
    # Recover only when the available tools can actually supply the missing facts.
    'If a tool returns an error result, correct invalid inputs or use another available '
    'tool only if it can obtain the required information. Otherwise, finish with a concise '
    'explanation of the failure and what information could not be obtained. Do not invent a result.'
)  # The fixed prompt is supplied separately rather than stored in each conversation.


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


# Saved message_id order is already canonical; never sort or append another prompt.
def restore_history(rows):
    return messages_from_dict([row['message_data'] for row in rows])


# Only the final AI message can still need invalid-call results after completion.
def repair_terminal_invalid_calls(messages):
    result = list(messages)
    boundary = next((i for i in range(len(messages) - 1, -1, -1)
                     if isinstance(messages[i], AIMessage)), None)
    # Earlier calls are owned by native graph repair, not final persistence.
    if boundary is None:
        return result
    answered = {message.tool_call_id for message in messages[boundary + 1:]
                if isinstance(message, ToolMessage)}
    # ID-less calls cannot be correlated; repeated IDs get only one result.
    for call in messages[boundary].invalid_tool_calls:
        call_id = call.get('id')
        if call_id and call_id not in answered:
            # This records malformed arguments without executing or rewriting them.
            result.append(ToolMessage(content='Malformed or truncated tool arguments.',
                                      tool_call_id=call_id, name=call.get('name'), status='error'))
            answered.add(call_id)
    return result  # Preserve every supplied message and its original order.


# A unique saved human ID separates this run's generated suffix from old history.
def select_current_messages(messages, human_message_id):
    boundaries = [i for i, message in enumerate(messages)
                  if isinstance(message, HumanMessage) and message.id == human_message_id]
    # Missing or ambiguous input must never permit old history to be saved again.
    if len(boundaries) != 1:
        raise ValueError('Current human message boundary must be unique.')
    return [message for message in messages[boundaries[0] + 1:]
            if isinstance(message, (AIMessage, ToolMessage))]  # Preserve native order.


# Each candidate receives the native tool definition without executing it.
def build_tools():
    return [get_weather]


# Construction owns partial resources until the completed graph can be returned.
async def build_agent(candidate, candidate_state):
    clients = []
    try:
        tools = build_tools()  # Assembly must not open weather HTTP clients.
        options = {name: value for name, value in candidate.items()
                   if name not in ('weight', 'api_key_env')}
        provider = options['model_provider']
        # These integrations accept public application-owned HTTP transports.
        if provider in ('cerebras', 'groq', 'openrouter'):
            client = httpx.Client()
            clients.append(client)
            async_client = httpx.AsyncClient()
            clients.append(async_client)  # Retain each handle immediately after creation.
            if provider == 'openrouter':
                # Match the native integration's retry window for configured retries.
                retries = options['max_retries']
                retry_config = RetryConfig(strategy='backoff', backoff=BackoffStrategy(
                    initial_interval=500, max_interval=60000, exponent=1.5,
                    max_elapsed_time=retries * 150_000,
                ), retry_connection_errors=True) if retries else None
                # Owned transports preserve teardown for both zero and positive retries.
                options['client'] = openrouter.OpenRouter(
                    api_key=options['api_key'], retry_config=retry_config,
                    client=client, async_client=async_client,
                )  # Explicit None disables the SDK's default retries.
            else:
                options.update(http_client=client, http_async_client=async_client)
        # Use Cerebras directly and retain the other native factory selectors.
        if provider == 'cerebras':
            options.pop('model_provider')
            model = ChatCerebras(**options)
        else:  # Native NVIDIA streams own their per-call sessions internally.
            model = init_chat_model(**options)
        if provider == 'mistralai':
            clients.extend([model.client, model.async_client])
        # SDK defaults govern graph safeguards; no middleware or checkpointer is added.
        graph = create_agent(model=model, tools=tools, system_prompt=SYSTEM_PROMPT)
        return graph, clients
    except BaseException:
        # Close all locally owned handles while retaining the construction failure.
        for client in clients:
            try:
                if hasattr(client, 'aclose'):
                    await client.aclose()  # Async transports require native async teardown.
                else:
                    client.close()
            except Exception:
                pass  # A teardown error must not replace the initiating failure.
        raise
