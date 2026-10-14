# Minimal agent harness system design

## Purpose and scope

This document records the agreed runtime design and ruled-out system approaches for the first local LangChain agent harness. It contains no implementation code. Tables, attributes, database outcomes, and stored message/result contracts are defined in [the database schema](../db/description.md).

Run locally first, with a later move to an AWS server. The harness accepts a query, loads the user's full chat history, invokes an LLM, executes requested tools, and streams assistant text. Transcript ingestion, task tracking, embeddings, and RAG are excluded.

Execution is attached to the HTTP request. There is one conversation per user across organization memberships. The frontend supplies user-owned LLM credentials on each request. These prototype decisions do not replace the larger meeting-to-task backend specification.

## Request contract and provider selection

The frontend supplies userId, provider, model, the actual apiKey, and a plain-text query. The earlier apiKeyId-only design is superseded. Missing credentials are an error. Trust the supplied userId for this prototype, but check that the user exists. Caller authentication is deferred.

No fixed initial provider list was selected. An installed LangChain integration and suitable model configuration must be available. Use that integration's standard API URL; the frontend does not supply baseUrl and there is no URL lookup table. Custom or deployment-specific endpoints are outside this milestone.

The backend supplies the fixed system prompt and full saved history. The frontend does not supply systemPrompt or replacement history. Ordinary preferences may appear in the new query. Reject empty or whitespace-only queries with a pre-stream error and save no Requests or Messages rows. Preserve valid query formatting. The exact request-body representation remains an implementation detail.

## Credentials and request concurrency

Keep apiKey only in memory for the current execution and pass it to that request's model instance. Do not change process-wide provider credentials for each user. Do not persist the key in message_data, err_msg, logs, or responses. Send credentials over HTTPS in a body or header, not a URL. Frontend credential entry and retention are outside the backend's scope.

Use local credential/configuration checks without a separate provider authentication preflight. The frontend is assumed to provide a correct key, but provider startup may still reject it.

One user may have only one active request. Reject another active request for that user; allow different users concurrently. One local API process can enforce this with an atomic in-memory guard. A shared guard is required if later deployment uses multiple API processes or servers. Database message outcomes do not replace this guard.

Execution is request-attached. A detected frontend disconnect stops the agent, model streams, tool tasks, and retry waits; no independent background generation continues.

## Acceptance and first-model startup

Before acceptance, parse and validate required attributes, check user existence and provider/model configuration, acquire the user's guard, and load their history.

Start the first actual upstream model stream far enough to expose startup authentication/model errors before opening frontend SSE. Early upstream output remains buffered. This is the generation call itself, not a separate preflight; do not invoke it again just to start frontend streaming.

Before frontend SSE starts, invalid input, unknown users, unsupported configuration, an already-active user request, or provider startup errors return ordinary HTTP errors with JSON and leave no Requests or Messages rows.

On successful startup, persist the accepted Requests metadata, one human message containing the query, and the initial assistant-message record before delivering output or executing tools. Generate a fresh request_uuid and capture request_ts for every incoming call; only accepted calls are recorded. Equal query text does not deduplicate calls.

After frontend SSE begins, failures cannot replace its HTTP status with a new error response. Preserve captured message data and record the applicable message error, then send an error event and done when the connection remains open.

Release the user's active-request guard on every rejected or terminated path after required cleanup.

## LangChain messages and frontend streaming

Messages is now the single canonical conversation table. It replaces Replies and ToolCalls; Requests holds only metadata. The human query, assistant text/non-text content, tool requests, tool results, and available message metadata are stored through the LangChain message representation, without retaining the former payload copies.

message_type is LangChain's serialized type, such as human, ai, or tool. message_data is the serializer's data body. Rebuild an ordered list of type/data dictionaries from the rows and use messages_from_dict. The database document defines request and message ordering.

Use LangChain's messages stream as the only source of frontend assistant content. From model message events, forward only text content blocks. Do not forward thinking/reasoning blocks, signatures, tool-call argument chunks, ToolMessage result content, raw metadata, or other non-text blocks. Updates events remain internal and can provide completed model/tool messages for persistence and loop bookkeeping; they are not forwarded as frontend content.

Buffer the full model message in memory while immediately forwarding its text. Preserve structured content and available metadata in the saved canonical message_data. Hidden frontend content is not discarded from the live agent state or stored message solely because the frontend receives only text.

Store one ai message per model invocation, including a tool-only response, rather than one row per streamed AIMessageChunk. Save at completion, failure, or interruption. Partial captured output is retained on interruption; reaching the output-token allowance alone is not an error.

LangChain automatically adds middleware-returned ToolMessages to the live state before the next model call. Do not append them a second time. Completed/interrupted message bodies are persisted once, updating their reserved rows where applicable.

Retrieve all of the user's history, including finalized interrupted assistant messages and tool errors. Do not silently trim or summarize it or perform local context-size counting. Let the provider validate the submitted history with the 4,192-token output allowance. A rejection follows the pre-stream or post-stream error path according to when frontend SSE began. Context condensation is deferred.

For provider/model switches, pass the restored LangChain messages to the selected integration and rely entirely on LangChain's built-in conversion. Do not add custom compatibility checks, strip or rewrite provider-native content, or implement special cross-provider history handling. Any resulting integration/provider exception follows the ordinary error path. Required provider-native reasoning blocks and signatures remain unchanged within the live loop.

## Tool execution and recovery

The initial test-only tool is getWeather through Open-Meteo. It accepts lat and lon and returns current weather in Celsius. Keep it simple: no city lookup, geocoding, or location-disambiguation workflow. It is excluded from actual deployment. Look up tools by name through the runtime registry; no Tools table is used.

Supply tool definitions through create_agent's tools argument. LangChain derives a tool's name and description from its definition and its input schema from the declared argument types/schema, then sends the definitions through the selected model integration's native tool-calling interface. A function docstring can provide the description. Do not duplicate the full getWeather description or argument schema in the system prompt; that prompt holds general assistant behavior and shared recovery policy. Models receive tool descriptions alongside the conversation through the API's tool definitions.

A logical call receives one initial execution and at most two retries for an ordinary failure. Wait exactly two seconds after each failed attempt before retrying; use no backoff or jitter. Each execution attempt has its own timeout. Aggregate errors and eventual data into one model-visible result. Handle raised exceptions and explicitly returned failures consistently. Cancellation is interruption, not a retry instruction.

Tools requested in the same completed assistant message execute concurrently with asynchronous tasks. Retries of one call remain sequential and have an independent budget. An exhausted failure becomes an error result without cancelling siblings. Collect all results before the next normal model invocation.

Persist the completed assistant message before tools execute. Reserve pending tool-result message rows in the assistant's original call order, then update them as executions finish. This preserves history ordering independent of completion order. Keep original tool-call IDs when producing each ToolMessage; the database's integer message_id is not its provider correlation ID.

After three failures, middleware returns the agreed TOOL_RETRIES_EXHAUSTED result. The result's instruction is: "Do not repeat this tool call with the same arguments during this request. Use another available tool only if it can obtain the required information. Otherwise, finish with a concise explanation of the failure and what information could not be obtained. Do not invent a result."

This instruction is tool-result content, not a system-role message. Put the corresponding policy in the actual backend-controlled system prompt as well.

The request-scoped exhausted-call block is approved. Decode JSON arguments and compare argument objects directly for the same tool. Object key order does not affect equality; numbers such as 40 and 40.0 compare equal. Do not compare raw JSON strings, add a canonicalization scheme, or coerce strings into numbers for this comparison.

If the model requests that exhausted operation again within the same request, do not execute it. Keep its request in the assistant message and return a matching ToolMessage containing TOOL_CALL_BLOCKED with zero attempts. It receives its own result-message row. A new user request resets the block.

Tool result content uses the successful, exhausted, blocked, or interrupted JSON envelope defined in the database document. Store the same JSON string supplied to the model inside the serialized ToolMessage; preserve earlier failures even after eventual success. Keep the framework ToolMessage status and the Messages.error attribute consistent with the final outcome.

Interruption during the third execution after two failures retains those two reports and identifies the third as interrupted, rather than declaring three ordinary failures exhausted retries. Use the appropriate interruption code, including REQUEST_DISCONNECTED for frontend disconnection. A retry wait cancelled before the next execution does not create a fictitious attempt.

## Disconnect detection and cleanup

After reading the request body, monitor ASGI receive notifications independently of model/tool events, including first-model startup before SSE. A disconnect may be indicated by http.disconnect or a response-send failure. Record the actual cancellation cause; CancelledError alone does not prove client disconnection.

During SSE, use sse-starlette EventSourceResponse's disconnect-aware lifecycle to cancel the generator and agent work. Hand off receive-channel ownership from startup monitoring; do not let two listeners compete for the same channel.

Stop outstanding model streams, tool attempts, and retry waits. Allow one separate five-second, cancellation-protected persistence deadline to save all accumulated assistant content and finalize pending tool-result messages using the agreed error rules. This is a total deadline for the cleanup batch, not five seconds per message or another generation/retry allowance. Release the user guard when cleanup finishes or the deadline expires. If persistence cannot finish, record the internal persistence failure; do not claim the buffered data was saved. Do not retry cancellation or deliver error/done over a disconnected connection.

Already finalized assistant messages and successful tool results remain unchanged. An assistant message interrupted during generation has error true; pending tool-result messages interrupted during tool work have error true. Save each captured body or interruption ToolMessage in its existing row.

Disconnection before frontend acceptance leaves no conversation rows. Retry history and model chunks may remain buffered until finalization; automatic recovery of unsaved data after a process crash is explicitly deferred.

## Completion and persistence boundaries

The frontend receives assistant text, errors, and terminal done for a delivered success or error outcome. Tool activity remains internal. A disconnected client cannot receive done.

Persist a normal terminal assistant message before reporting successful completion. A persistence failure must not be presented as a successfully saved conversation. Finalization writes message_data, error, and err_msg consistently.

A tool failure returned to the LLM does not necessarily end the overall request. The model may recover or explain the failure, within the invocation and request limits. Its tool-result message still records the tool error. The tool-recovery system prompt wording remains to be finalized.

## Agreed execution limits

| Limit | Agreed value |
| --- | --- |
| Model stream inactivity timeout | 30 seconds without a new LLM messages-stream event, including the wait for the first event. Each new event resets the timer. |
| Tool execution attempt timeout | 15 seconds. |
| Overall request deadline | 120 seconds. |
| Post-cancellation persistence cleanup deadline | Five seconds total for saving buffered messages and interrupted tool outcomes. |
| Maximum logical model invocations in one request | 10. |
| Maximum output-token allowance per model invocation | 4,192 tokens. |
| Delay before each tool retry | Two seconds after the previous failure; fixed, without jitter. |
| Tools requested in one assistant response | Concurrent asynchronous execution, with independent retry budgets. |

The overall deadline includes model calls, tool execution, and tool retry waits. It can stop execution before the maximum call count is reached. The model inactivity timer applies only while awaiting a model response, not while tools execute. Text chunks and tool-call argument chunks are LLM message events even when tool activity is hidden from the frontend; graph updates, frontend heartbeats, and tool execution do not reset this timer.

The five-second persistence cleanup allowance starts after cancellation or expiry of active execution and is separate from the 120-second request-work deadline. A deadline-ended request can therefore retain its guard for up to approximately 125 seconds while final persistence runs. No model generation or tool execution continues during that additional cleanup allowance.

Keep the configured output-token allowance, but implement no special handling when generation reaches it. Forward the returned assistant content through the agreed frontend stream and persist the captured response normally. This does not disable ordinary tool execution or the safeguards for invalid tool requests; those are separate from detecting token-limit truncation.

No automatic model re-invocation is performed after provider failure or model inactivity timeout, whether or not response content has already arrived. Disable provider-client retries and omit model-retry middleware so lower layers do not silently resend the call. Normal model invocations after completed tool results remain part of the agent loop and are permitted up to the ten-invocation limit.

When a model call fails after frontend streaming begins, preserve the accumulated assistant message in message_data, finalize the assistant message with error true, and save the error code and sanitized message in err_msg. Stream the user-facing message "An error exists with the LLM. {error code and message}" in the SSE error event, followed by done with an error outcome, then terminate the request. The error notice is separate from the provider-generated message content; it is not invented assistant output. If the frontend has disconnected, save the applicable interrupted outcome but do not attempt to deliver terminal events over the closed connection.

Model failures before frontend streaming begins use the pre-stream HTTP-error path and are not saved as call records. There is no automatic model recovery re-invocation. Tool failures retain their separate two-retry policy and fixed two-second retry delays. The graph-step safeguard remains to be clarified.

## Choices not used, and why

| Alternative | Decision and reasoning |
| --- | --- |
| Independent background generation after disconnect | Request-attached execution stops when disconnection is detected. |
| Tool activity in frontend SSE | The frontend receives text, errors, and the terminal done indicator; tool activity remains internal. |
| Separate provider authentication preflight | Use local checks and first actual model-stream startup. Startup rejection before frontend SSE leaves no database call record. |
| Automatic context condensation in this milestone | Return an error when full history does not fit; condensation comes later. |
| Local context-size checking | Submit the full history and let the provider enforce its context limit. Avoid a local model-specific token-counting workflow. |
| Leaving repeated exhausted calls entirely to the LLM | Enforce the same-tool/same-arguments block within the current request. |
| Automatic model retries or recovery re-invocation | Not handled in this milestone. Provider failures and model inactivity timeouts terminate the request; normal agent calls after tool results still proceed. |
| Output-limit detection and provider stop-reason normalization | Not used. Reaching the output-token allowance does not mark a reply as an error or trigger a warning or continuation call. Preserve available raw metadata without interpreting it for this purpose. |
| A fixed 15-second total model-response deadline | Superseded by a 30-second model-message inactivity timeout. The request still has its 120-second overall deadline. |
| Exponential backoff or jitter for tool retries | Use a fixed two-second wait before each retry. |
| Sequential execution of separate tools in one assistant response | Execute these tools concurrently. Only retries of the same logical call are sequential. |
| Opening SSE for validation and acceptance errors | Use ordinary HTTP errors with JSON before streaming starts. Only failures after SSE starts use error and done events. |
| City-name input and geocoding for getWeather | Accept lat and lon directly. The weather tool is test-only and returns Celsius. |
| Frontend-supplied system prompt or replacement history | The backend controls the fixed prompt and loads the user's saved history. |
| Sending all content blocks to the frontend | Stream only assistant text, errors, and done; keep reasoning, tools, and metadata internal. |
| Treating task cancellation alone as frontend disconnection | Preserve the cancellation cause so shutdown and other interruptions are not mislabeled. |
| A 30-second persistence cleanup deadline | Superseded by the user's selected five-second deadline for saving the entire buffered/interrupted batch. |
| Duplicating each tool's full description and schema in the system prompt | Send tool definitions through LangChain's tools interface; keep the system prompt for general behavior and shared recovery rules. |
| Custom cross-provider history conversion, compatibility checks, or content rewriting | Rely on LangChain's built-in conversion and ordinary error handling. |

## Decisions still open

- The graph-step safeguard, in addition to the agreed model-invocation and time limits.
- Exact wording of the fixed backend-controlled system prompt, including tool-recovery policy.
- The exact disconnect receive-channel handoff implementation. The persistence cleanup deadline is fixed at five seconds.
- A shared active-request guard if later deployment uses multiple API processes or servers.

The confirmed database schema is Requests plus Messages for the conversation, with Users, Organizations, and Belongs retained. This document creates no code, migrations, tools, or running services.
