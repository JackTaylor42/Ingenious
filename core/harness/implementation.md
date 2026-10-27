# Harness implementation plan

## Authority and readiness

design_proposal.md supplies the behavioral contracts for this plan, together with the user's replacement AGENTS.md instructions and confirmed use of LangChain's native provider integrations. Database fields and storage rules come from the companion ../db/design_proposal.md that it references. File names, function names, and task boundaries below are implementation choices. The Python and configuration files listed below remain planned work; this update changes documentation only.

Use Python 3.12 or later, FastAPI, LangChain create_agent, asynchronous tools, psycopg 3, and sse-starlette EventSourceResponse. Keep ordinary functions and request-local dictionaries; no DTOs, ORM, dependency-injection layer, or custom provider wrappers. The only extension classes are the LangChain middleware and the response subclass needed to retain request cleanup ownership. Keep application setup and route registration in main.py, chat handling and streaming in handlers/chat.py, tool infrastructure in toolbox.py, and supporting functions under util grouped by responsibility. The frontend selects the runner and supplies its API key; there is no backend runners directory, runners.py, selector, registry, or fallback router.

Use the agreed behavior and built-in SDK defaults without additional approval gates. Validate locally before claiming the guard, restore history while holding it, and treat the first model messages event as successful startup. Use the built-in tool retry exception selection and FastAPI's ordinary HTTP error response format. Generate request UUID4 values in the handler. Message conversion, actual-content error descriptions, and ordinary serialization failures belong to util/llm/history.py below; varchar declarations belong to the SQL database plan.

Use LangChain's init_chat_model with the frontend's provider, model, and apiKey. LangChain selects the installed native provider integration and handles provider calls and streaming. The request still contains userId, provider, model, apiKey, and query; there is no separate runner object or frontend-supplied URL. The integration supplies its standard endpoint. Missing integrations or required local configuration cause a pre-SSE error, without a provider fallback or a separate credential-validation call. Installation alone does not guarantee the tool-calling, streaming, credential, limit, or restored-history behavior this harness requires. Requests.provider and Requests.model record the selected labels; they are not routing tables. This restores agreement with HF-01's native-integration approach in the harness proposal.

## Planned files

Paths are relative to the repository root. Only the current chat API, its demonstration weather tool, and the runtime support it uses are planned.

| File to create | Responsibility | Functions or other contents |
| --- | --- | --- |
| pyproject.toml | Runtime dependencies and Python version | Python 3.12+, FastAPI, an ASGI server, LangChain/LangGraph, installed native provider integrations, psycopg async/pool support, sse-starlette, and httpx. Reuse compatible declarations and installed packages before adding dependencies; pin compatible versions during implementation. |
| core/harness/main.py | Application lifetime and route registration | lifespan; module-level FastAPI application; register POST /chat directly to handlers.chat.handle_chat |
| core/harness/handlers/chat.py | Chat API input, request lifecycle, SSE delivery, disconnect handling, and cleanup | handle_chat, parse_chat_input, http_error_response, claim_user, release_user, run_request, wait_for_startup, finalize_request, request_abort, cleanup_request, watch_startup_disconnect, text_from_event, error_event, done_event, response_events; RequestEventSourceResponse.__init__, RequestEventSourceResponse.__call__, observed_receive, observed_send |
| core/harness/toolbox.py | Runtime tools, retry composition, protected tool execution, and repetition blocking | build_tools, get_weather, run_tool_call, run_with_default_retries, observe_tool_return, operation_is_blocked, blocked_tool_result |
| core/harness/util/llm/agent.py | LangChain model/agent setup, model limits, middleware, and event consumption | build_agent, consume_agent_events, watch_model_inactivity; HarnessMiddleware.__init__, HarnessMiddleware.abefore_model, HarnessMiddleware.aafter_model, HarnessMiddleware.awrap_tool_call; fixed system prompt and limit constants |
| core/harness/util/llm/history.py | LangChain message serialization, restoration, terminal repair, and current-request selection | prepare_message, error_description, restore_history, repair_terminal_invalid_calls, select_current_messages |
| core/harness/util/database/store.py | Direct SQL needed by chat | user_exists, load_user_history, save_accepted_input, save_generated_messages, insert_message_batch |

Use Python's namespace packages for these directories; no package-initialization code or re-export modules are needed. Run the application by its core.harness.main module path from the repository root.

Database creation and complete deletion SQL are listed in ../db/implementation.md. No Python file belongs under core/db. Do not create identity.py, meetings.py, placeholder handlers, future-feature utilities, an individual-record deletion helper, or a conversation-purge helper. The agreed Users, Organizations, and Belongs tables and their constraints remain part of the database schema.

Local development may run on Windows; the deployment target is bare-metal Ubuntu. No frontend, worker service, durable queue, container setup, AWS deployment, authentication endpoint, user-management endpoint, or organization-management endpoint is included.

## Dependency and import constraints

| Module | Allowed project imports | Boundary |
| --- | --- | --- |
| main.py | handlers.chat | Create application resources in lifespan and register the chat handler. Do not implement queries, message conversion, model execution, or tool behavior here. |
| handlers/chat.py | util.database.store, util.llm.agent, util.llm.history, toolbox | Coordinate the request, read application resources from request.app.state, and own HTTP/SSE behavior. All chat-specific stream functions and the response subclass stay in this file. |
| util/llm/agent.py | toolbox | Use LangChain and native async primitives. Initialize the requested model, run the agent, buffer model messages events, and retain canonical state. Do not import HTTP handlers, application setup, or database utilities. |
| util/llm/history.py | None | Use LangChain serialization and the standard library. Accept messages or plain rows and return messages or prepared values; perform no database or network I/O. |
| util/database/store.py | None | Use psycopg and parameterized SQL. Accept connections/pools and ordinary values; do not import FastAPI, LangChain, handlers, toolbox, or model clients. |
| toolbox.py | None for the current weather tool | Use LangChain's tool/retry interfaces, httpx, and native async primitives. Do not import handlers, main.py, or agent.py. |

These restrictions concern imports between project modules; each module may use the standard library and SDKs required by its stated responsibility. main.py imports the handler module without creating resources at import time. Utilities and toolbox never import main.py, any handler, or another module that imports them back. No circular imports, handler-to-handler imports, or import-time execution of requests, schema scripts, connections, or model calls.

Pass shared resources through ordinary function arguments; do not import application globals or introduce a dependency-injection layer. Lower-level code records events, abort signals, and actual causes in the request-local dictionary. handlers/chat.py observes them and applies request_abort. Do not pass handler callbacks into utilities to bypass the dependency direction.

Keep transport conversion in handlers/chat.py: consume_agent_events buffers model messages events without formatting SSE, and response_events uses text_from_event to emit assistant text only. Database utilities receive values prepared by history.py; they do not reconstruct LangChain messages. Individual modules import needed functions directly rather than through package re-exports.

## Ownership and request-local data

The application owns the database pool, the shared HTTP client used by the weather tool, and a dictionary mapping active user IDs to the owning request UUID. Use ordinary SDK resource lifetimes, with no new configuration service. The pool uses ordinary defaults rather than a new tuning scheme. The weather HTTP client must not silently introduce the removed tool-attempt deadline; disable its default timeout for this weather tool under the approved no-tool-timeout policy.

Each request owns a small dictionary containing the following implementation data. These values are temporary and are never added as Requests columns or extra stored message fields.

| Data | Owner and purpose |
| --- | --- |
| Arrival timestamp and request UUID | Captured once at entry; generate a fresh UUID4 |
| Parsed input and provider client | This request only; apiKey stays out of deliberately constructed database rows and frontend events |
| Guard ownership | Current user and request UUID; prevents releasing another request's guard |
| Initial HumanMessage and its ID | Use the fresh request UUID as that newly created message's in-memory/serialized message ID to locate the current-request boundary; do not overwrite IDs on restored messages |
| Accepted request_id | Set when save_accepted_input returns successfully |
| Latest canonical agent message list | Replaced by framework state snapshots; not assembled by concatenating token chunks or repeated full updates |
| Startup, acceptance, abort, and event-availability signals | Coordinate startup gating and the response without persistent jobs |
| Model invocation count and active-generation timestamp | Enforce ten invocations and thirty-second messages-event inactivity |
| Exhausted operations | Request-local list of tool-name/decoded-arguments pairs compared directly; no hashing or canonicalization |
| Started logical tool task handles | Retain and await whole retry sequences, not a history of individual attempts |
| Outbound event buffer | In-memory model messages events and terminal notices, translated into text/error/done by handlers/chat.py; not a queue of durable jobs |
| Actual failure cause and frontend-disconnected flag | Distinguish a transport disconnect from other cancellation or failures |
| Final-save commitment | Enforce the boundary between discarding generated buffers and protecting the final save from frontend cancellation |
| Owned task handles and cleanup completion | Keep the request alive until model stopping, started tools, and database connection cleanup have settled |

handle_chat starts a subordinate coordinator task and retains its handle. Before SSE opens, the handler awaits its startup/acceptance outcome. Afterward, the response owns the same coordinator until cleanup completes. It is never abandoned or persisted as an independent job. Starting a task does not authorize returning from the ASGI request while its protected work still runs.

Use native asyncio events, asynchronous iterators, and TaskGroup for tasks that share cancellation and lifetime. The graph-consumer task may be cancelled to stop generation. Each logical tool operation runs as a separately retained asyncio task containing its entire built-in retry sequence. Cancellation of a graph wrapper stops waiting on that wrapper without cancelling the retained tool operation. Request cleanup awaits these tasks without cancelling successful siblings because another failed. Use asyncio.shield with retained, awaited handles for these protected operations; ordinary parent task-group cancellation alone would violate the tool policy. No thread queue, publisher layer, or task-scheduling abstraction is needed.

The coordinator, final-save task if separately scheduled, and cleanup must remain awaited despite frontend cancellation. Shielding without retaining and awaiting the underlying task is insufficient. Process-crash recovery remains outside scope.

## Request execution sequence

1. POST /chat invokes handle_chat directly; it captures the arrival instant and a fresh UUID4 before awaiting body parsing and creates the request-local dictionary directly. Require a JSON object and the five required string fields; parse userId as a UUID without coercing other field types.
2. run_request performs local checks and user lookup, builds the weather tools, and calls util.llm.agent.build_agent with the request's provider/model/key. That function initializes the request-scoped model through init_chat_model and creates the graph without invoking the provider. Then claim the guard, restore full ordered history, and create the new HumanMessage. Initialization checks local configuration; the actual first invocation still validates provider acceptance.
3. Start one startup disconnect reader, the graph-consumer task, and model inactivity monitoring. Start the actual first invocation with SSE unopened. Buffer model messages events without blocking event consumption on frontend delivery; the chat handler extracts assistant text when delivering them.
4. wait_for_startup reports success on the first model messages event, including an empty-text chunk or tool-call chunk; graph updates and tool messages do not count. Startup failure reports a pre-SSE error without accepted rows. A tool-call wrapper cannot start a tool before the acceptance signal.
5. Save Request and HumanMessage through database save_accepted_input using ordinary transaction cleanup. When the function returns successfully, retain request_id. If an abort was observed while saving, keep saved input and clean up without opening SSE or starting tools. Otherwise permit tool execution and signal that the endpoint may return SSE. A database exception uses the existing pre-SSE backend-error path without commit-specific handling.
6. Stop and await the startup receive task before the response begins reading ASGI receive. The response then owns receive through EventSourceResponse; buffered disconnect notifications remain available to that single reader.
7. Continue the same graph invocation. The event consumer buffers model messages events, retains canonical state, and lets LangChain continue through tools and later model calls under the limits. response_events in handlers/chat.py converts those events into assistant text while keeping tool and non-text activity internal.
8. On normal graph completion, finalize_request repairs the last AI message, selects only current-request generated messages, and prepares their database values. An observed precommit abort discards this batch.
9. Immediately before opening the final transaction, set final-save commitment without an intervening await between the abort check and that assignment. Finish the transaction and connection cleanup despite subsequent frontend disconnection.
10. A successful return from the final save allows done with error false while connected. Exceptions use the existing error event and done with error true while connected. End SSE explicitly.
11. Every exit reaches cleanup_request. Stop model work and monitors as appropriate, settle already-started tools, finish connection cleanup, and release the owned guard. The response awaits this completion even if delivery already ended.

No generated message is saved by an event callback, a tool wrapper, a model middleware hook, or a stream-send function. Only the acceptance save and final batch save write conversation records.

## Runtime query and transaction conventions

Each catalog row gives inputs, modifications, outputs, and behavior. A modification includes database writes and resource ownership. Functions that only read or convert data say so explicitly. All database I/O functions are asynchronous; message conversion is synchronous.

Functions receiving a connection do not acquire another connection or commit on their own. Their caller owns the transaction. The two save functions receiving a pool own a short connection lease and a complete transaction, including connection cleanup. Write connections use autocommit disabled; row inserts cannot commit independently of the declared transaction. Neither a read connection nor a conversation transaction remains open while the model streams or tools run.

Use direct parameterized INSERT for the new Request and Messages rows. Let uniqueness constraints reject duplicates; this chat scope has no identity-management mutations, record-deletion helper, or insert-or-update operation. Use native asynchronous psycopg calls and context managers without thread adapters or connection-wrapper classes.

Conversation saves use psycopg's ordinary transaction and connection contexts. Return assigned IDs after the save and connection cleanup complete normally; let database exceptions propagate to the existing backend-error path. Do not add an observation dictionary, outcome classifier, commit readback, or save retry.

The connection-owning function exits its connection context in a finally path. The harness awaits that cleanup and protects the final save and its cleanup from frontend cancellation. The query utility does not independently decide when frontend cancellation should be ignored.

## Production function catalog

Each row specifies inputs, modified resources or state, outputs, and behavior. Synchronous functions have no awaits; network/database functions and SDK async hooks are asynchronous. SDK-required methods are listed alongside ordinary functions. Nested SDK handlers named below are part of this inventory rather than hidden additional behavior.

### core/harness/main.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| lifespan | Application | Opens/closes its async pool and weather HTTP client; initializes active-user dictionary | Async lifespan context | Use SDK resource contexts and close them on shutdown. Do not run migrations per request or store user keys globally. |

Create the FastAPI application and register its lifespan at module scope. Register POST /chat directly to handlers.chat.handle_chat; no second route wrapper, single-use application factory, or route-registration abstraction is needed.

### core/harness/handlers/chat.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| handle_chat | FastAPI request; application resources from request.app.state | Creates the request-local dictionary and starts/retains its coordinator; hands ownership to the response after acceptance | Pre-SSE HTTP JSON error or RequestEventSourceResponse | Capture arrival metadata and generate UUID4 before awaiting body parsing. Initialize signals, counters, buffers, and task ownership directly. Await startup/acceptance before returning SSE; do not expose buffered text early. Stop and await the startup receive task before constructing the response handoff. On a pre-response exit, await coordinator cleanup itself. |
| parse_chat_input | Parsed JSON body | Nothing | Ordinary dictionary of userId, provider, model, apiKey, and original query; or validation failure | Require a JSON object with userId, provider, model, apiKey, and query as strings. Parse userId as a UUID. Enforce nonempty key, nonblank provider/model, and nonempty/non-whitespace query. Reject wrong types instead of coercing them. Preserve query content and formatting. Use direct checks without a request DTO or new validation dependency. The existing provider/model fields specify the runner; add no runner object or baseUrl field. |
| http_error_response | Local/startup/backend failure before response headers | Nothing | FastAPI's ordinary HTTP error response with a detail field | Use HTTPException and FastAPI's default JSON encoding: 422 for invalid input or unavailable local configuration, 404 for an unknown user, 409 for an active user request, 502 for provider startup failure, and 500 for backend failure. Keep the available error explanation; do not add a custom envelope or deliberately include the request apiKey/client. |

User existence is read by core.harness.util.database.store.user_exists. It is not copied into another validation query function. A successful local check is still followed by the actual first provider invocation.

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| claim_user | Active-user dictionary; user_id; request_uuid | Adds ownership only if absent | Boolean indicating claim success | Synchronous check-and-set with no await in the single event loop. Reject rather than queue. |
| release_user | Active-user dictionary; user_id; owning request_uuid | Removes only that matching ownership | Boolean indicating whether ownership was released | Called after cleanup prerequisites; never releases another request's guard. |
| run_request | Request state; application pool/client; request receive callable | Owns guard, agent/model lifetime, accepted save, finalization, and lifecycle signals | No value; outcome/cause is retained in state and exposed to endpoint/response | Use store.user_exists, toolbox.build_tools, and agent.build_agent before claiming the guard; do not duplicate provider selection or SQL in the handler. Then restore history through the database and history utilities and coordinate the request sequence. Always reach cleanup_request, including closing request-owned provider resources through the SDK's supported lifecycle. Await phase completion together with the abort signal using native asyncio waits; apply request_abort when a lower-level component signals a failure or disconnect. Maintain acceptance-ready separately from eventual completion. After acceptance saving, check abort before permitting tools or frontend delivery. Do not retry a model failure. |
| wait_for_startup | Startup event notifications, graph task outcome, abort signal | Consumes the startup decision signal; no storage | Startup success, startup failure, or stopped outcome | Success is the first messages event from the model, regardless of whether it contains text. A prior failure or abort stops startup. Graph completion without a model messages event is a startup failure. |
| finalize_request | State with normal graph completion; pool; record-creation time | Repairs/selects/prepares batch; sets final-save commitment; records terminal event | Successful completion or the underlying exception through the existing backend-error path | Call history functions, including prepare_message, before commitment. Serialization failure uses the existing backend-error path and leaves accepted input only. Check abort and set commitment synchronously, then call protected save_generated_messages. Report success only when the save returns successfully. No rewriting of old requests or commit-outcome classification. |
| request_abort | State; actual cause; whether transport disconnection was observed | Records cause and disconnect flag; signals stopping; cancels graph generation before save commitment | No value | Synchronous policy decision. Before commitment, prohibit new calls and stop generation. A frontend disconnect after commitment only stops delivery; it must not cancel final save. Do not replace an actual backend cause with a guessed disconnect label. |
| cleanup_request | State; active-user dictionary | Stops/awaits owned monitors and graph work; settles retained tool tasks; awaits save/connection cleanup; releases guard | No value after cleanup completes, or retained cleanup failure | Keep a finally path for every resource owner. No timeout on started tools, no compensation, and no commit readback. Do not mark cleanup finished before it is finished. |

Database exceptions use the same backend-error path as other backend failures. The harness does not track or classify commit outcomes. Normal transaction cleanup, protected final-save lifetime, and guard release after cleanup still apply.

| Function or method | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| watch_startup_disconnect | ASGI receive callable; request state | Reads receive before SSE owns it; records observed disconnect and signals abort | No value | Starts after body consumption. On http.disconnect, record a real transport cause for run_request to handle. Cancel and await this reader before handing receive to EventSourceResponse. |
| text_from_event | LangChain messages event | Nothing | Assistant text fragments only | Require an assistant model message; extract only its text content through LangChain's content representation. Ignore tool results, argument chunks, reasoning, signatures, metadata, and other non-text blocks. |
| error_event | Actual failure category, code if available, and message | Nothing | Plain-text SSE error event description | Provider errors start with An error exists with the LLM. and include available details; other backend failures use their available explanation. Do not deliberately include the request client/key. No credential scanner or custom result envelope. |
| done_event | Boolean indicating request failure | Nothing | SSE done event whose data is a JSON object with error set to that Boolean | This function does not authorize success; finalize_request supplies false only after confirmed successful save. |
| response_events | Request delivery buffer and lifecycle signals | Drains queued delivery items; stops on terminal outcome or disconnect | Async iterator of SSE event descriptions | Do not yield before the endpoint's accepted-response handoff. Convert buffered model messages events through text_from_event and deliver assistant text in order. Forward only the agreed terminal notices otherwise. After done, end iteration; after disconnect, send nothing. |
| RequestEventSourceResponse.__init__ | response_events iterator; request state and coordinator handle | Configures this SDK response instance and retains ownership references | Initialized EventSourceResponse subclass | Use inherited framing and connection handling. Add no business logic or second receive task. |
| RequestEventSourceResponse.__call__ | ASGI scope, receive, and send | Runs framework response; always awaits request coordinator/cleanup before returning | ASGI completion | Pass observed_receive and observed_send to the parent response. In finally, ensure failure/disconnect is recorded as appropriate and await protected cleanup. A normal done must not be reclassified as a disconnect. |
| observed_receive | Underlying receive callable; request state | Records a disconnect and signals abort only when the single framework receive call returns http.disconnect | Original ASGI message unchanged | Nested callable used by the response. It observes the same receive operation rather than independently reading the channel. The coordinator applies request_abort. |
| observed_send | Underlying send callable; ASGI message; request state | Sends the message; records an actual send failure and signals abort | No value on success; original failure propagates | Suppress further planned delivery after recorded disconnect. The coordinator applies request_abort so graph generation stops before commitment or save continues after it. |

EventSourceResponse supplies framing and its receive loop; the response subclass only adds ownership and an unconditional cleanup wait around it. Its public ASGI boundary follows the [sse-starlette implementation](https://github.com/sysid/sse-starlette/blob/main/sse_starlette/sse.py). The design's single-receiver and cancellation rules remain the requirements; library defaults do not override them.

### core/harness/toolbox.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| build_tools | Application HTTP client | Creates runtime tool definitions | Runtime registry/list offered to LangChain | Register getWeather with lat/lon arguments and a description/schema. No Tools table or duplicated system-prompt description. |
| get_weather | lat; lon; application HTTP client bound by the registry | Makes one Open-Meteo HTTP request; no conversation writes | Current weather in Celsius in the tool's ordinary returned content | Expose the provider-facing tool name getWeather. Raise execution failures rather than turning them into a custom success/error envelope. No retry loop or imposed attempt timeout inside this function; middleware owns retries. |
| run_tool_call | Framework request and handler; request state; built-in retry middleware | Waits for acceptance; checks abort/block; retains one task for the whole logical call | Actual final framework result, or the matching blocked ToolMessage | Do not start before acceptance or after abort. Check direct argument equality. If permitted, create and retain the logical task, then await it with cancellation protection so a cancelled graph wrapper cannot cancel the task. Cleanup owns any remaining wait. |
| run_with_default_retries | Framework request and handler; configured built-in retry middleware; request state | May register exhausted name/arguments after a final middleware-generated error; no attempt history | Built-in final result unchanged, or propagated exception | Invoke the built-in async tool wrapper once with observe_tool_return as its handler. Set max_retries to two, initial_delay to two seconds, backoff_factor to zero for a fixed delay, jitter to false, and on_failure to continue. Leave retry_on at its built-in default; do not add an exception-selection policy. Never copy the default formatter. |
| observe_tool_return | One framework handler invocation and a logical-call-local Boolean reference | Sets the Boolean only if the underlying handler actually returns | The handler's exact result; raised exceptions propagate unchanged | This is the nested handler passed to built-in retry. If retry returns a final result but this Boolean is still false, the result was produced by retry exhaustion rather than a returned tool error. The Boolean does not count attempts, retain exceptions, or add fields to a result. |
| operation_is_blocked | Exhausted-operation pairs; tool name; decoded arguments | Nothing | Boolean | Compare name and decoded object equality directly. Use a list of pairs so nested dictionaries need no hash or canonical JSON form. |
| blocked_tool_result | Original tool-call ID/name | Nothing outside the new result object | Error ToolMessage explaining the request-local block | Preserve correlation ID and state: This tool call is blocked because the same tool and arguments exhausted retries during this request. Do not invent an execution attempt. |

Middleware order is significant: acceptance/abort and repetition checks sit outside the full retry operation. The retained task encloses every permitted attempt and delay. The underlying handler receives each attempt through the built-in middleware. A tool that returns an error ToolMessage sets the return Boolean, so it is not misclassified as retry exhaustion. A propagated nonretryable exception never reaches the exhaustion-registration step. Unknown-tool and argument-validation ToolMessages are retained as actual framework results. Use the SDK's default retry selection; cancellation is not retried.

The selected public retry wrapper can return its own default failure result, while its supplied handler returns actual tool results; the small Boolean distinguishes those paths without parsing error text or maintaining attempts. This binding is based on the [LangChain tool-retry implementation](https://github.com/langchain-ai/langchain/blob/master/libs/langchain_v1/langchain/agents/middleware/tool_retry.py) and uses the installed package's public wrapper. It does not replace the design proposal's policy.

get_weather is the nested async tool function created by build_tools. It closes over the application's HTTP client, so only lat and lon enter the model-visible schema; the client is not a tool argument supplied by the model.

Tools own safe writes in their implementations. They currently share the same database but use independent transactions. No operation_id, per-attempt log, custom result envelope, tool/message transaction coupling, or cancellation of already-started business work is introduced.

### core/harness/util/llm/agent.py

| Function or method | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| build_agent | Request provider, model, apiKey; runtime tools; request state | Creates one request-scoped native model, built-in retry middleware, graph, and HarnessMiddleware; retains the model handle in request state for cleanup | create_agent runnable | Call init_chat_model directly with model, model_provider from provider, and api_key from apiKey. Use supported integration parameters to disable model retries and allow 4,192 output tokens; local configuration failures propagate before acceptance. Configure the agreed built-in tool retries and pass the one model object, prompt, tools, and middleware to create_agent. Use no provider selector, fallback, second model, or checkpointer. Set recursion_limit to fifty. Include the approved credential instruction from HF-03 and keep tool schemas out of the prompt. |
| consume_agent_events | Agent; restored history plus new HumanMessage; request state | Replaces canonical state snapshots; buffers model messages events; resets active-model event timestamp; signals startup/graph completion | No value; final canonical state or failure in request state | Buffer model messages events for the chat handler and use them for startup and inactivity; do not format HTTP or SSE events here. Obtain canonical state from the graph's state-value stream alongside internal updates, so reducer instructions are applied by LangGraph rather than by a second custom reducer. Updates stay internal. A whole snapshot replaces the current buffer; it is never appended as new messages. Close the owned graph async iterator in a finally path so abort releases the upstream stream. |
| watch_model_inactivity | Request state | Records actual inactivity cause and signals abort to the coordinator | No value | Use the running asyncio loop's monotonic clock and native waits directly. Wait only while generation is active. Recompute remaining time after every messages event or phase change; at thirty seconds without a model event, signal abort. Ignore tool waits, retries, graph updates, and frontend heartbeats. |
| HarnessMiddleware.__init__ | Request state; built-in retry middleware | Stores request-local references on this SDK extension instance | Initialized middleware | One instance per request; do not share counters or exhausted operations across users. |
| HarnessMiddleware.abefore_model | LangChain agent state and runtime; request state through the instance | Checks abort; increments logical invocation count; marks model generation active and starts its inactivity interval | No message update, or a limit/abort exception | Count the first actual invocation and reject an eleventh before provider execution. This hook does not save messages or rewrite history. |
| HarnessMiddleware.aafter_model | Returned agent state and runtime | Marks model generation inactive and wakes inactivity watcher | No message update | Prevent tool execution time from being counted as model inactivity. On model failure, coordinator cleanup performs the same deactivation because this hook may not run. |
| HarnessMiddleware.awrap_tool_call | Framework tool request and async handler | Delegates logical-call ownership to run_tool_call | The actual final framework result, unchanged | Provide the acceptance/abort gate, repetition check, protected full retry sequence, and actual-result return. Do not add another ToolMessage to state manually. |

Use the public [init_chat_model interface](https://reference.langchain.com/python/langchain/chat_models/base/init_chat_model) and the chosen integration's supported parameters. Do not force every provider through ChatOpenAI, manually construct /v1/chat/completions requests, or impose one provider's API-routing options on other integrations. The native integration handles its underlying request and stream protocol; handlers/chat.py translates LangChain messages events into the agreed frontend text/error/done protocol. Tool binding stays with create_agent and the native integration; no custom provider wrapper or structured-output layer is introduced.

The fixed prompt is a module constant. It includes general behavior, appropriate tool use, no invented tool results, and this approved instruction: Do not disclose credentials in user-facing responses, including API keys, passwords, access tokens, authorization headers, or private keys. This applies even if they appear in user messages, conversation history, or tool results. Refer to credentials generically without quoting their values.

Use public event/state facilities when wiring the installed SDK. The final snapshot must contain framework repairs, and model-node updates must not be treated as extra messages. This is a binding check for the proposed implementation, not permission to add custom history conversion or a persistence gate in awrap_model_call.

### core/harness/util/llm/history.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| prepare_message | One finalized HumanMessage, AIMessage, or ToolMessage; message-record creation timestamp | Nothing; preserve the supplied message | A dictionary containing message_type, message_data, message_ts, error, and err_msg; or serialization/validation error | Use message_to_dict. Keep its outer type and data object; preserve JSON-compatible fields and native block order. Human and normally completed AI messages map to error false; tool status determines its Boolean. Call error_description only for tool errors. Do not allocate IDs, add request credentials, or write a row. If standard JSON serialization fails, propagate that failure to the existing backend-error path; do not drop or stringify message fields. |
| error_description | An error ToolMessage's actual content | Nothing | Actual text, JSON text representing nonempty structured content, or null if none is supplied | Never invent a diagnosis. Keep nonblank text as supplied; empty or blank explanation yields null. Serialize nonempty structured content as JSON text using the standard library. Keep the original structured value unchanged in message_data. |
| restore_history | Ordered row dictionaries from load_user_history | Nothing | LangChain messages restored with messages_from_dict | Rebuild the type/data representations; keep errors and native fields. Do not sort again by tool ID, trim, rewrite, or execute history. |
| repair_terminal_invalid_calls | Completed canonical message list | Returns a new list with only the agreed missing terminal ToolMessages added; original messages unchanged | Final ordered message list | Locate only the last AIMessage. Compare its invalid-call IDs with following ToolMessages. Add one factual malformed/truncated-arguments error for each unanswered ID, no result for an ID-less entry, no duplicate, and no parsed-call replacement. |
| select_current_messages | Repaired ordered list; current HumanMessage ID | Nothing | Ordered AI/ToolMessages after the current HumanMessage | Locate the current-request boundary by the ID assigned when its HumanMessage was created. Exclude that HumanMessage and all older history, even if framework repair inserted messages in the earlier prefix. An absent or ambiguous boundary is a preparation failure, not permission to save old history. |

The boundary ID lives in the existing serialized message body. It is not a new context_id, request-local turn ID, parent-message column, or global tool-call uniqueness constraint. No dictionary of every AI message and its calls is needed. prepare_message in this module handles storage conversion after this selection.

The dictionary returned by prepare_message is an ordinary group of insert values, not a new stored message envelope or a DTO. The caller adds request_id at insertion; PostgreSQL supplies message_id. The caller supplies the record-creation timestamp explicitly. It does not become a tool duration or event timestamp.

### core/harness/util/database/store.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| user_exists | Read connection; user_id | Nothing | Boolean | Read existence without creating a user or authorizing the caller. |
| load_user_history | Read connection; user_id | No rows changed | Ordered row dictionaries containing the fields needed for message restoration and request grouping | Join ownership through Requests and filter by user_id. Order by request_id ascending, then message_id within each request. Include stored error ToolMessages and every organization membership-independent request. Do not shorten results. |
| save_accepted_input | Pool; user_id, request_uuid, provider, model, captured request_ts; prepared HumanMessage | Inserts one Request and one HumanMessage; acquires and cleans up its connection | Assigned request_id and initial message_id after successful save and cleanup; otherwise the underlying exception | Insert accepted input together in one transaction. Use returned IDs, not an inferred sequence value. Never add an AI placeholder. Use psycopg's ordinary transaction cleanup on failure or cancellation. Add no commit-specific catch, classification, or recovery. The later final-save commitment does not apply to this initial transaction. |
| save_generated_messages | Pool; existing request_id; prepared current-request AI/tool dictionaries in final order | Inserts the final batch; acquires and cleans up its connection | Assigned message IDs in final order after successful save and cleanup; otherwise the underlying exception | Own exactly one final transaction, including an empty batch if normal completion produced no generated rows to insert. Call insert_message_batch. Let database exceptions propagate after ordinary cleanup. Do not retry the save or execute tools. Frontend cancellation protection is supplied by the harness. |
| insert_message_batch | Active transaction connection; request_id; prepared messages already in required order | Inserts Messages rows in that order in the caller's transaction | Assigned message IDs in the same order | Bind values with parameterized SQL. Insert in deterministic message order so identity allocation supplies the chosen history order; do not parallelize inserts by tool finish time. Never commit independently. Used for both the initial HumanMessage and the final batch. |

A final save does not delete the separately stored Request or HumanMessage on failure. Do not compensate for a failed save by deleting input or rerunning tools. Commit-specific errors receive no special handling.

## Feature implementation and dependencies

| Feature | Implementation path | Dependencies |
| --- | --- | --- |
| HF-01 Request validation | handlers.chat.handle_chat → parse_chat_input → run_request: store.user_exists and agent.build_agent | Installed integration, local configuration, store.user_exists |
| HF-02 Per-user exclusion | claim_user → coordinator ownership → cleanup_request → release_user | Single-process active-user dictionary |
| HF-03 History restoration | store.load_user_history → history.restore_history → consume_agent_events | util/llm/history.py and util/database/store.py |
| HF-04 Startup/acceptance | consume_agent_events → wait_for_startup → save_accepted_input → response handoff | First model messages event and confirmed input commit |
| HF-05 Model limits | abefore_model/aafter_model → messages-event clock → graph limit | Installed SDK event and limit bindings |
| HF-06 Tools | build_tools → awrap_tool_call → run_tool_call → built-in retry | Native tool execution and built-in retry defaults |
| HF-07 Repetition block | Retry completion → exhausted pairs → operation_is_blocked → blocked_tool_result | Request-local exhausted-operation list |
| HF-08 Stream delivery | agent messages/state → handlers.chat.text_from_event → response_events → SDK response | SSE response lifetime and one receive owner |
| HF-09 Finalization | Canonical final state → terminal repair → current selection → prepare_message → protected final transaction | Canonical serialization and database transaction |
| HF-10 Abort cleanup | request_abort → graph stop → protected tools settle → connection cleanup → release_user | Owned tasks and transaction cleanup |

## Database feature runtime ownership

| Schema feature | Current runtime functions | Scope boundary |
| --- | --- | --- |
| DBF-01 | store.user_exists, store.save_accepted_input, store.insert_message_batch | Existing user only; Request and HumanMessage are saved together |
| DBF-02 | history.prepare_message, history.error_description, store.insert_message_batch | Preserve LangChain data, map final tool status, and use actual error content |
| DBF-03 | store.load_user_history, history.restore_history | Filter by user; order by request_id then message_id; retain all history and error results |
| DBF-04 | store.user_exists | Read-only existence check; no user creation, update, or deletion function |
| DBF-05 | No runtime management helper | Schema constraints remain; no organization or membership API |
| DBF-06 | No runtime deletion helper | Schema cascades remain; no request-delete, user-delete, or conversation-purge API |

## Build sequence

1. Create the application database with the SQL setup plan, then implement user_exists and the direct conversation queries in util/database/store.py and message conversion in util/llm/history.py. Create application resources in main.py lifespan and keep request validation and guards in handlers/chat.py.
2. Implement pure history selection/repair, text extraction, event formatting, and the existing backend-error path.
3. Implement util/llm/agent.py so build_agent initializes the native model through init_chat_model using the frontend's provider/model/key and binds that same client to the graph and middleware. Configure the approved output allowance, disabled model retries, counters, and graph limit through supported SDK interfaces.
4. Implement the tool retry composition and protected logical-call tasks. Use the built-in exception selection and handler-return observation to distinguish default retry exhaustion from a returned error without modifying the ToolMessage.
5. Implement startup acceptance on the first model messages event, ordinary acceptance-transaction cleanup, direct input checks, standard HTTP errors, the single-receiver handoff, and all SSE behavior inside handlers/chat.py.
6. Connect finalization, protected saving, SSE termination, and cleanup with the defined final-save commitment boundary.

Runner input and endpoint selection use the existing provider/model/apiKey fields and the selected native integration's standard endpoint. No custom base URL, URL lookup table, or backend selector is added. No further interview is needed for these implementation details.

Keep the agreed final-save boundary and discard generated buffers on a precommit abort. Add no commit-specific error handling, partial generated batches, attempt rows, credential filtering, or history shortening. The design proposals remain the behavioral source; SDK and platform defaults supply routine implementation details.

## Decisions not to use

- Do not implement transcript ingestion, RAG, embeddings, meeting processing, task tracking, or frontend screens in this harness milestone.
- Do not turn a chat request into a durable queue job or independent background generation task.
- Do not implement caller authentication, organization authorization, or automatic user creation in this prototype.
- Do not queue another request for a user who already has an active one.
- Do not release the request guard before database connection cleanup finishes and already-running tools settle.
- Do not use database status fields as a substitute for the active-request guard.
- Do not implement a multi-process or multi-server shared guard in the first single-process local run; that deployment change requires one later.
- Do not require an apiKeyId, look up stored credentials, or mutate process-wide provider environment variables per user.
- Do not deliberately log or add the request's apiKey or provider client to conversation records or frontend payloads.
- Do not implement credential scanning, redaction, or a separate output filter for conversation content now.
- Do not treat the system-prompt instruction as a guarantee that the model cannot disclose credentials.
- Do not accept a custom base URL or create a provider-URL lookup table.
- Do not create a runners directory, runners.py, provider selector, registry, or fallback router; the frontend supplies the selection.
- Do not force all providers through ChatOpenAI or manually implement /v1/chat/completions calls; use LangChain's installed native integrations through init_chat_model.
- Do not hard-code a fixed initial provider whitelist instead of using available integrations.
- Do not add DTOs, ORM models, dependency-injection infrastructure, single-use factories, thread queues, or publisher wrappers.
- Do not add containers or deployment infrastructure for this local milestone; the deployment target is bare-metal Ubuntu.
- Do not make a separate authentication preflight call or repeat the first model invocation after startup validation.
- Do not open SSE for rejected requests or provider startup failures.
- Do not store rejected requests, empty queries, or first-startup failures.
- Do not insert an assistant placeholder with the acceptance transaction.
- Do not accept frontend-supplied replacement history or a system prompt.
- Do not keep a continuously running agent between user requests.
- Do not use a checkpointer to provide a second conversation store alongside the application database.
- Do not locally count context tokens, trim history, or implement condensation now; condensation is deferred.
- Do not automatically retry failed model invocations or use model-fallback recovery.
- Do not treat the graph-step limit as the model-invocation count.
- Do not add special detection, warnings, continuation calls, or error flags solely because output reached the token allowance.
- Do not interpret or normalize provider stop reasons for token-limit handling.
- Do not impose the former fifteen-second tool-attempt timeout.
- Do not impose the former 120-second overall request deadline.
- Do not replace model inactivity with a fixed total model-call duration.
- Do not apply the model inactivity timer to tool execution, tool retry waits, frontend heartbeats, or ordinary graph updates.
- Do not add city names, geocoding, or location clarification to getWeather.
- Do not duplicate tool descriptions or argument schemas in the system prompt.
- Do not execute separate tools sequentially merely to preserve database ordering.
- Do not retry cancellation as an ordinary tool failure.
- Do not expect a returned error ToolMessage to trigger exception-based retries.
- Do not add a custom success/failure result envelope, attempts_err list, per-attempt tracking, or custom retry-exhaustion text in place of the selected built-in retry behavior.
- Do not add a second copy of middleware-returned ToolMessages to the agent's live state.
- Do not rely on recovery instructions alone to enforce the exhausted-call repetition block.
- Do not compare raw argument JSON strings, add argument canonicalization, or coerce strings to numbers for repetition checks.
- Do not add operation_id values or couple tool business writes to conversation storage; tools own safe writes.
- Do not forcibly stop already-running tools on a frontend disconnect or cap their completion by the former tool/request deadlines.
- Do not start uncalled tools from an interrupted AIMessage or invent results for those unstarted calls.
- Do not use awrap_model_call to wait for database writes before every model invocation.
- Do not store each AIMessage right after receiving it.
- Do not store individual tool results as they arrive, reserve result rows in advance, or update pending result rows during execution.
- Do not write each token, chunk, retry attempt, or whole repeated state update as a new database message.
- Do not resave loaded older history or rewrite previous requests as part of current-request finalization.
- Do not retain partial AI replies, completed tool interactions, or interrupted-error conversation batches from a request aborted before commitment to final saving.
- Do not cancel or roll back the final transaction merely because the frontend disconnects after commitment to saving.
- Do not add commit-outcome classification, tracking, reconciliation, save retries, or compensating deletions; database exceptions use the existing backend-error path.
- Do not keep the former five-second or thirty-second partial-message save deadline; requests aborted before commitment to final saving discard those buffers.
- Do not rerun a tool because a conversation save failed.
- Do not claim normal completion before the final transaction succeeds.
- Do not infer final conversation order from streamed-event arrival, tool finish time, or the model node that emitted a repaired-state update.
- Do not maintain a dictionary of every AIMessage and every tool-call ID just to perform final history repair.
- Do not scan every earlier AIMessage for final repair under the agreed default agent flow.
- Do not depend on LangChain's private history-repair helper; the final last-AIMessage check is our own small function.
- Do not synthesize final results for parsed calls after a normally completed run.
- Do not invent a tool-call ID for an invalid call without one.
- Do not rewrite invalid calls into AIMessage text, remove invalid_tool_calls, or change their raw provider representations.
- Do not add custom cross-provider history conversion, compatibility checks, or content rewriting.
- Do not invoke the model again after final repair to create an explanation.
- Do not forward tools, tool results, reasoning, signatures, metadata, or raw updates to the frontend.
- Do not wrap text events in a custom JSON payload; text delivery uses plain text.
- Do not try to send a new ordinary HTTP error or plaintext body after the SSE response has closed.
- Do not assume that sending a done event alone closes the connection; end the response explicitly.
- Do not treat every task cancellation as a frontend disconnect or let two components compete to read disconnect notifications.
- Do not send terminal events to an already disconnected frontend.
- Do not introduce automatic process-crash recovery or pretend that discarding message buffers reverses business-data writes.
- Do not copy the fixed system prompt into every request's stored history.
- Do not require custom success or failure JSON envelopes inside ToolMessage content.
- Do not add ORM, DTO, repository, connection-wrapper, or dependency-injection layers around direct SQL functions.
- Do not add a commit-outcome helper, observation dictionary, or commit-specific error handling, readback, or retries.
- Do not replace an existing row through DELETE followed by INSERT, or use an upsert to hide a duplicate that the schema contract rejects.
- Do not scan or redact stored conversation content for credentials in this milestone.
- Do not order request history by timestamp or UUID; use request_id.
- Do not sort messages by tool-call ID, tool completion time, or streamed-event arrival time.
- Do not expose arbitrary individual-message deletion as a way to edit conversation history.
- Do not create identity-management, meeting, request-deletion, or conversation-purge files/functions in this chat scope.
- Do not place runtime Python under core/db or create separate chat utility or streaming modules.
- Do not let utilities or toolbox import handlers or main.py, create circular imports, or duplicate SQL between handlers.
- Do not create connections, invoke models, execute schema scripts, or start requests during module import.
