# Harness implementation plan

## Authority and readiness

description.md supplies the behavioral contracts for this plan, together with the user-approved local chat prototype exceptions in ../../AGENTS.md and confirmed use of LangChain's native provider integrations. Database storage contracts come from ../db/description.md and fields/constraints from ../db/implementation.md. Frontend APIs use user_id and args. Each handler records Request after parsing and existing-user validation; chat then claims its guard using request_id, saves HumanMessage, and later saves one final generated-message batch. Request recording and both chat saves are separate transactions. File names, function names, and task boundaries below are implementation choices. The backend Python and SQL files remain planned work. core/pyproject.toml, core/uv.lock, the shared core/.venv, core/bin/source.sh, core/bin/start.sh, and the backend runner configuration now exist. core/.env is local and Git-ignored; its populated contents must remain uninspected by the coding agent.

Use Python 3.12 or later, FastAPI, LangChain create_agent, asynchronous tools, psycopg 3, and ordinary sse-starlette EventSourceResponse. Keep ordinary functions and request-local dictionaries; no DTOs, ORM, dependency-injection layer, custom provider wrappers, or response subclass. Use native SDK execution without custom model or tool middleware. Each invocation of a successfully built agent has a 120-second budget and no application-imposed model-call count. Keep application setup and route registration in main.py, chat handling and streaming in handlers/chat.py, tool infrastructure in toolbox.py, and supporting functions under harness/ and db/; core/ is the backend root. Backend TOML and environment variables supply runner configuration and keys. Keep selection in one flat runners.py module; no runner classes, custom provider wrappers, database routing tables, or raw HTTP forwarding.

Use the agreed behavior and built-in SDK defaults without additional approval gates. Parse the envelope and API-specific arguments, validate the existing user, and call save_request before performing the action. For chat, use the returned request_id to claim the guard, create and save HumanMessage, then load history before calling any provider. The loaded history already contains the prompt. Observe first model output only to decide whether fallback remains allowed; do not wait for it before opening SSE. Use native SDK tool execution without retries and FastAPI's ordinary HTTP error response format. Capture request_ts at handler entry; PostgreSQL generates request_id, with no request UUID. Message conversion and tool-error descriptions belong to db/harness_db.py; schema fields/constraints belong to the database plan.

Use the selected native constructor with the current candidate’s configured provider, model, and resolved backend key: init_chat_model for the supported factory entries, and direct ChatCerebras for Cerebras. Native integrations continue to own provider calls, tools, and streaming at their standard endpoints. The frontend sends only user_id/args.prompt. Resolve a weighted random candidate order once, then attempt each entry at most once until actual model output; initialization or startup failure closes that candidate before trying the next. After first output, pin the same agent/model for the whole remaining call. No later failover, same-entry retry, separate credential preflight, or local fallback. Installation alone does not guarantee a configured model supports streaming, tools, or restored history. Requests no longer stores provider/model labels or keys.

Keep broad candidate-construction/startup failure handling without provider-specific exception lists. A LangChain error before output may advance routing. Log directly in existing handlers with only request_id when available, a fixed operation label, numeric HTTP status when exposed, exception class name, and a fixed explanation. Do not log runner/provider/model identifiers, str(error), repr(error), raw exception detail, bodies, headers, clients, prompts, or credentials. Do not use logger.exception or exc_info=True because they append exception text. Read status from supported numeric exception/response fields only; never parse text or invent a code. Tool code logs available fields without adding request-context plumbing solely for logging; the outer producer can log its request_id. Frontend HTTP/SSE replies use fixed explanations and optional numeric status. No new logging helper, middleware, sanitizer, provider-error list, or output filter. All-runner exhaustion uses a fixed generic frontend explanation.

## Initial provider support and dependency baseline

The supported hosted providers are Cerebras, Groq, Mistral, NVIDIA, and OpenRouter. The user removed Gemini from both configuration and supported integrations. Retain the tutorial’s [runner-selection behavior](https://reactive.eecs.umich.edu/asns/llmprompt-py.html), without its optional local fallback. This is a bounded initial provider target, not a promise that arbitrary installed integrations or model IDs work.

| Provider | model_provider | Native package/class | Backend key variable |
| --- | --- | --- | --- |
| Cerebras | cerebras | langchain-cerebras / ChatCerebras | CEREBRAS_API_KEY |
| Groq | groq | langchain-groq / ChatGroq | GROQ_API_KEY |
| Mistral | mistralai | langchain-mistralai / ChatMistralAI | MISTRAL_API_KEY |
| NVIDIA | nvidia | langchain-nvidia-ai-endpoints / ChatNVIDIA | NVIDIA_API_KEY |
| OpenRouter | openrouter | langchain-openrouter / ChatOpenRouter | OPENROUTER_API_KEY |

Native constructor source baseline: the [current public factory registry](https://github.com/langchain-ai/langchain/blob/master/libs/langchain_v1/langchain/chat_models/base.py) covers Groq/Mistral/NVIDIA/OpenRouter, while [Cerebras documents its native ChatCerebras constructor](https://docs.langchain.com/oss/python/integrations/chat/cerebras). build_agent uses init_chat_model for registry-supported entries and a direct ChatCerebras construction branch for cerebras. Keep that branch in build_agent; no wrapper, registration monkey patch, OpenAI-compatible forwarding, or new factory function.

Follow AGENTS.md: select the newest stable Python release compatible with the dependencies and at least Python 3.12, and the newest stable releases of LangChain/Core/LangGraph, the five native integrations, their required SDKs, FastAPI/ASGI, sse-starlette, httpx, and psycopg/pool. Use an older release only for a demonstrated dependency or required-API incompatibility, and record that reason beside the dependency requirement. Do not freeze older versions merely to match this document. Declare dependencies in core/pyproject.toml and retain the resolved compatible versions in core/uv.lock; check the required native async/tool/v3/final-output behavior against that environment. Exact pins are an implementation result rather than a separate prerequisite for this design. Runtime dependencies are installed in core/.venv and import checks have passed. Constructor choices below are source-checked; live models and the complete backend have not been exercised.

## User-supplied deployment runners

The user has supplied the following eleven entries. Preserve model strings and weights exactly. Translate the tutorial's api field to LangChain's model_provider field, including mistral to mistralai. api_key_env refers to the named backend environment variable, never its value. Gemini is excluded from both the supported set and configuration.

| model_provider | Model | Weight | api_key_env |
| --- | --- | --- | --- |
| cerebras | qwen-3.8-27b | 0.1 | CEREBRAS_API_KEY |
| groq | qwen/qwen3.6-27b | 0.1 | GROQ_API_KEY |
| mistralai | ministral-14b-latest | 0.8 | MISTRAL_API_KEY |
| mistralai | ministral-8b-latest | 0.8 | MISTRAL_API_KEY |
| nvidia | mistralai/mistral-nemotron | 0.3 | NVIDIA_API_KEY |
| nvidia | nvidia/nemotron-3.5-lightning-30b-a3b | 0.1 | NVIDIA_API_KEY |
| nvidia | deepseek-ai/deepseek-v4-pro-0813 | 0.1 | NVIDIA_API_KEY |
| nvidia | deepseek-ai/deepseek-v4-flash-0731 | 0.1 | NVIDIA_API_KEY |
| nvidia | meta/muse-glimmer-30b | 0.1 | NVIDIA_API_KEY |
| nvidia | moonshotai/kimi-k3 | 0.1 | NVIDIA_API_KEY |
| openrouter | openrouter/auto | 0.2 | OPENROUTER_API_KEY |

These are user-selected deployment values, not verified claims of model availability, account access, or streaming/tool compatibility. Verify the required behavior during implementation without silently replacing the supplied models. Missing/empty key variables leave the corresponding entries inactive under the existing rule. Weights are relative per-entry preferences, not percentages; repeated provider entries remain separate candidates.

The user will provision real keys at implementation time. Keep runners.toml free of key values and any keys array; the runtime reads only the backend environment. The user maintains core/.env. The coding agent may load it through core/bin/source.sh or core/bin/start.sh for authorized backend commands and tests. This execution-only loading does not permit inspecting, searching, diffing, or displaying the file's contents or resolved secret values. Do not collect keys through chat, expose them through environment dumps, or enable shell tracing while loading credentials. Presence checks may report set/empty status only. Dependency provisioning, database creation, and an existing user remain deployment prerequisites rather than extra chat functions.

## Native constructor parameters and resource ownership

[runners.toml](runners.toml) is the executable configuration shape, not a second custom model schema. model_provider is the init_chat_model selector; the other constructor fields below retain their native names. Use one resolved backend api_key per candidate. Do not translate max_tokens to the same spelling across all providers or add retry flags that the integration does not accept.

| model_provider | Constructor path | Configured native options | Owned resources and teardown |
| --- | --- | --- | --- |
| cerebras | Direct ChatCerebras after removing model_provider | model, api_key, max_tokens=4192, max_retries=0 | Create request-local httpx.Client/httpx.AsyncClient and supply http_client/http_async_client. Close the owned transports with client.close() and await async_client.aclose(). |
| groq | init_chat_model with model_provider=groq | model, api_key, max_tokens=4192, max_retries=0 | Supply the same public http_client/http_async_client options with request-local transports; close those owned transports directly. |
| mistralai | init_chat_model with model_provider=mistralai | model, api_key, max_tokens=4192, max_retries=0 | After successful construction, retain model.client and model.async_client, both public httpx handles; call close() and await aclose() respectively. |
| nvidia | init_chat_model with model_provider=nvidia | model, api_key, max_completion_tokens=4192; omit max_retries | The native asynchronous request/stream owns its per-call session and closes it in finally. Keep stream context ownership; no application client handle or model.aclose() is needed. |
| openrouter | init_chat_model with model_provider=openrouter and an injected native SDK client | model, api_key, max_tokens=4192, max_retries=0 | Build native openrouter.OpenRouter(api_key=key, retry_config=None, client=owned_sync_http, async_client=owned_async_http) and pass it through the public LangChain client parameter. Close the owned HTTP transports directly. |

Source checks: [Cerebras native constructor](https://github.com/langchain-ai/langchain-cerebras/blob/main/libs/cerebras/langchain_cerebras/chat_models.py), [Groq parameters](https://github.com/langchain-ai/langchain/blob/master/libs/partners/groq/langchain_groq/chat_models.py), [Mistral parameters and public clients](https://github.com/langchain-ai/langchain/blob/master/libs/partners/mistralai/langchain_mistralai/chat_models.py), [NVIDIA constructor](https://github.com/langchain-ai/langchain-nvidia/blob/main/libs/ai-endpoints/langchain_nvidia_ai_endpoints/chat_models.py), and [NVIDIA native session lifetime](https://github.com/langchain-ai/langchain-nvidia/blob/main/libs/ai-endpoints/langchain_nvidia_ai_endpoints/_common.py).

The current [OpenRouter integration source](https://github.com/langchain-ai/langchain/blob/master/libs/partners/openrouter/langchain_openrouter/chat_models.py) omits SDK retry_config when max_retries is zero. Explicit retry_config=None through the [native SDK constructor](https://github.com/OpenRouterTeam/python-sdk/blob/main/src/openrouter/sdk.py) prevents the SDK default retry policy while preserving the LangChain native integration. These Python objects are created in build_agent, never serialized into TOML. Keep this inline branch until a resolved release is verified to disable retries correctly on its own; do not patch SDK internals or introduce a wrapper.

build_agent retains every resource it creates locally until create_agent succeeds. On failure/cancellation, close locally owned handles and re-raise; on success return the completed agent with those owned handles to run_agent, whose finally closes them before saving or fallback. Close each transport once and attempt remaining closes if one raises; preserve the original failure. Native SDK-internal partial construction remains the SDK's responsibility; do not recover hidden handles through private fields. No new cleanup helper, startup tool clients, or SDK-specific retry middleware is introduced. Native NVIDIA construction may itself resolve model metadata; that is not a separate application credential preflight.

## Planned files

Paths are relative to the repository root. Only the current chat API, its demonstration weather tool, and the runtime support it uses are planned.

| File / status | Responsibility | Functions or other contents |
| --- | --- | --- |
| core/pyproject.toml | Runtime dependencies and Python version | Python 3.12+, FastAPI, an ASGI server, LangChain/LangGraph with v3 event streaming and final-output access, installed native provider integrations, psycopg async/pool support, sse-starlette, and httpx. Use the newest compatible releases under AGENTS.md and record the resolved versions during implementation; dependency provisioning remains with the user. |
| core/bin/source.sh (present) | Activate the shared uv environment and export backend settings in the current shell | Source from Bash or Zsh; activate core/.venv, then load core/.env or the supplied environment-file path; preserve the caller's directory and allexport setting |
| core/bin/start.sh (present) | Load the same environment and launch the API process | Source bin/source.sh, change to core/, then exec python -m uvicorn main:app on 127.0.0.1:8000 with one worker |
| core/.env (local, ignored) | User-maintained runtime environment settings | DATABASE_DSN, the five provider key variables above, and TEST_DATABASE_DSN for integration tests; shell-compatible assignments; no values copied into documentation |
| core/main.py | Application lifetime, runner configuration loading, route and existing error-handler registration | lifespan; module-level FastAPI application; register POST /chat directly to handlers.chat.handle_chat and use handlers.chat.process_api_http_error for framework HTTP errors, request-validation errors, and unhandled backend exceptions |
| core/harness/runners.py | Startup TOML loading and weighted candidate ordering | load_runners, order_runners; RUNNERS_CONFIG path constant |
| core/harness/runners.toml (present) | Backend-owned runner definitions without actual secrets | Eleven flat runner tables with model_provider/model and supported constructor parameters, plus api_key_env and weight |
| core/handlers/chat.py | Chat preparation, sibling producer/sender configuration, routing, SSE delivery, saving, and cleanup | handle_chat, parse_chat_input, process_api_http_error, lock_user, release_user, run_agent, sse_frontend, save_model_response, cleanup_request |
| core/harness/toolbox.py | Runtime tool definitions and the demonstration weather request | get_weather |
| core/harness/agent.py | Agent/tool assembly and pure history restoration/repair/selection | build_agent, build_tools, restore_history, repair_terminal_invalid_calls, select_current_messages; fixed prompt and execution constants |
| core/db/common.py | Shared database operations; currently user existence only | check_user |
| core/db/harness_db.py | Chat-harness request/message reads and writes | save_request, load_user_messages, save_messages, db_message, tool_error_description |

Use Python's namespace packages for these directories; no package-initialization code or re-export modules are needed. Run from the backend root core/ using main:app. Import handlers.*, harness.*, and db.* without a core. prefix or runtime path manipulation.

Database creation and complete deletion SQL are listed in ../db/implementation.md. Runtime database Python belongs under core/db alongside the SQL setup scripts. Do not create identity.py, meetings.py, placeholder handlers, future-feature utilities, an individual-record deletion helper, or a conversation-purge helper. The database's eight tables include Meetings, Tasks, and Tasks_history, but this harness only reads Users and stores/loads Requests and Messages. Organization membership and Executive-leader constraints remain database responsibilities; the added tables do not introduce meeting/task runtime code here.

Local development may run on Windows; the deployment target is bare-metal Ubuntu. No frontend, worker service, durable queue, container setup, AWS deployment, authentication endpoint, user-management endpoint, or organization-management endpoint is included.

## Environment setup and launch

Run these commands from the repository root. Implementation and tests share core/.venv and core/uv.lock. Runtime dependencies are declared in core/pyproject.toml, with pytest/pytest-asyncio/pytest-cov in its dev dependency group. Provision or synchronize that environment explicitly with uv:

```sh
uv sync --project core
```

The user fills core/.env locally. Use shell-compatible KEY=value assignments and single-quote values containing spaces or shell-special characters. Supply DATABASE_DSN for the application database, at least one configured provider key, and TEST_DATABASE_DSN when running database integration tests. Keep the application and test databases separate. The coding agent may load the populated file through source.sh or start.sh to run authorized backend commands and tests. Do not inspect, search, diff, or display its contents or resolved secret values, print credential-bearing environment values, or enable shell tracing while loading it. Use temporary synthetic environment files when verifying changes to the setup scripts themselves.

To activate the shared Python environment and export settings into the user's current Bash or Zsh shell:

```sh
source ./core/bin/source.sh
```

source.sh resolves its location independently of the working directory, activates core/.venv/bin/activate, and exports assignments from core/.env. It leaves the caller's directory and existing allexport setting intact. Source it again after editing settings, or open a fresh shell and source it there. An optional first argument selects another environment file; relative paths are relative to the caller's current directory. This file is a sourced setup script; executing it as a child process cannot activate the parent shell.

After sourcing, implementation tools and tests use the same interpreter and exported settings:

```sh
python -m pytest -c core/test/pyproject.toml core/test
python -m pytest -c core/test/pyproject.toml core/test --database
```

The second command requires a dedicated, initialized test database. The tests themselves consume environment variables and do not load credential files. To launch the server, run:

```sh
./core/bin/start.sh
```

start.sh calls source.sh itself; manual activation is optional for server startup. It accepts the same optional environment-file argument, changes to core/ for namespace imports, and replaces itself with python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1. One worker preserves the current process-local user guard. Neither shell script installs packages, starts PostgreSQL, creates schema, or runs migrations. main.py and the other backend Python files still need implementation before server launch can succeed.

## Dependency and import constraints

core/ is the backend root. Paths in the file list are repository-relative. Use these one-way imports:

| Module | Allowed project imports | Boundary |
| --- | --- | --- |
| main.py | handlers.chat, harness.runners | Application lifetime and route/error registration; no model/SQL/tool execution here |
| handlers/chat.py | harness.runners, harness.agent, db.common, db.harness_db | Request preparation, routing, producer/sender configuration, final saving, and cleanup |
| harness/agent.py | harness.toolbox | Agent/tool assembly and pure message helpers; no db, handlers, or main imports |
| harness/toolbox.py | None for the current weather tool | Tool definitions only; use native SDK/httpx; no agent, harness_db, handler, or main import |
| harness/runners.py | None | TOML/environment and weighted ordering; no model, handler, or database imports |
| db/common.py | None | check_user only; native psycopg; no harness/server imports |
| db/harness_db.py | None | Plain SQL and local message conversion; save_messages calls db_message and its tool_error_description helper before borrowing a connection; no harness/handler/main imports |

The current graph has no cycle: main → handlers/runners; handlers → harness/database; agent → toolbox. Both database modules have no project-module imports. db_message and tool_error_description are used only for write preparation and live together in harness_db.py; they use native message serialization and JSON utilities without importing model/tool setup.

build_tools lives in agent.py and registers definitions imported from toolbox.py. get_weather is a top-level async tool definition in toolbox.py, exposed as getWeather with the declared lat/lon schema. It is not nested in build_tools. Tool clients open only during invocation.

Each module may use the standard library and SDKs its work requires. Message conversion in harness_db.py and restoration/repair/selection in agent.py remain pure. No circular imports, handler-to-handler imports, re-export modules, sys.path changes, or import-time connections/model calls/schema execution. Pass resources as ordinary arguments rather than importing application globals or adding dependency injection.

Transport conversion stays in handlers/chat.py. run_agent produces queue items; sse_frontend yields SSE; handle_chat configures both through EventSourceResponse. SQL belongs to db/common.py and db/harness_db.py. save_messages calls its local db_message before database I/O; restore_history is called after reading rows. check_user is the only operation in common.py for now, so save_request remains in harness_db with the current chat operations.

## Ownership and request-local data

The application owns immutable active runner definitions, the database pool, and the active-user dictionary keyed by user_id with request_id as owner. Load resources in lifespan without opening tool HTTP clients or sharing agent instances. Each tool owns its client/request inside its invocation.

Each request owns ordinary state and one unbounded asyncio.Queue. Store only the five Requests attributes and normal Messages fields in the database.

| Data | Owner and purpose |
| --- | --- |
| Parsed input and request_ts | handle_chat captures arrival time and validates user_id/args.prompt; API name chat is backend-owned |
| request_id and HumanMessage | save_request returns the committed integer ID; claim the guard, create HumanMessage with str(request_id), and save before history loading |
| Restored history and runner order | handle_chat loads/restores history and orders active runners once; reuse both across attempts |
| Queue | Ordinary tuples: (text, delta), (completed, None), or (error, error_notice). Text is queued with put_nowait; exactly one terminal item follows successful producer saving or final failure. error_notice contains only a fixed explanation and permitted numeric/type metadata, never an exception/client/response object |
| Agent and output_started | run_agent owns each successfully returned candidate and one Boolean recording actual model output, including non-text output; local start notices do not count |
| Invocation timeout | One asyncio.timeout(120) after build_agent returns, surrounding stream creation, iteration, tools, and final output; no deadline transfer between functions/tasks |
| Producer task reference | run_agent records asyncio.current_task() before its first await so existing request cleanup can stop/await it on sender exit; the response library owns its scheduling |
| Final messages | Read once with await stream.output() and retained by run_agent for repair, selection, and atomic saving; never passed through the queue |

handle_chat prepares input/history and constructs EventSourceResponse with sse_frontend as content and a partial of run_agent as data_sender_callable. It configures both activities; it does not await generation or create tasks itself. The response library starts both after the handler returns, handles SSE framing/heartbeats, and cancels response work on disconnect. sse_frontend does not call run_agent. Use the library's structured task lifetime rather than another custom TaskGroup.

run_agent catches ordinary construction/invocation errors for fallback or a terminal error item. run_agent also catches finalization failures outside provider fallback and queues an error. sse_frontend catches only its own queue/event-processing errors for SSE error/done. A try block in handle_chat catches only preparation errors, not later work. Actual network-send failures occur in EventSourceResponse after an event is yielded; rely on its transport handling and do not promise an error event over a broken connection. Cancellation propagates instead of being queued as an ordinary failure.

Retain ordinary finally cleanup: build_agent cleans failed construction internally; run_agent closes a returned candidate on success/failure/cancellation and before fallback. cleanup_request on sender exit stops/awaits any running producer before matching guard release. Preparation failure calls the same cleanup before returning an HTTP error. Preserve original failures, attempt remaining cleanup, and release the guard in an outer finally. No protected business continuation, partial save, disconnect protocol, or response subclass is added.

Known limitations remain: a disconnect before response execution has no custom observer or protected handoff; cancellation does not undo external tool effects or committed transactions. Queue growth with a slow frontend and loss of unsaved messages on process exit are accepted for this prototype. Detailed cleanup refinements remain outside this streaming simplification.

## Request execution sequence

1. handle_chat captures request_ts, parses the JSON envelope, checks the existing user, and calls save_request with API name chat. Claim the user guard using request_id, create HumanMessage from args.prompt with str(request_id), and call save_messages. Request recording and HumanMessage saving are separate transactions; no provider execution precedes them.
2. Still in handle_chat, load_user_messages and restore_history once, then order_runners once. The new HumanMessage is already included. Release the read connection before streaming. Build the queue and return EventSourceResponse(sse_frontend(...), data_sender_callable=partial(run_agent, ...)). Opening SSE does not wait for provider connection or output.
3. The response library runs run_agent and sse_frontend concurrently. For each candidate, run_agent awaits build_agent. After construction succeeds, enter asyncio.timeout(120), then async with await agent.astream_events with the restored messages and version v3. Inside, iterate stream.messages and each message.text; put each text delta into the queue with put_nowait. Tools remain SDK-owned.
4. Keep one output_started Boolean for the attempt. Text deltas set it; completed messages, including tool-only or empty messages, fix the candidate too. Non-text partial output must also prevent fallback. A text-only loop cannot establish that case by itself: in the exception path inspect the failed message's public replayable content events inline, ignoring local message-start and recognizing content-block progress. This is not a second agent invocation, graph-event reader, startup wait, or private-state lookup. Do not add a separate helper or background observer. Use compatible SDK versions that expose this public replay behavior.
5. Read state = await stream.output() once after successful iteration and retain state["messages"]. Exit the invocation timeout and close the agent resources. Outside the candidate retry loop, await save_model_response with the final messages, request state, and pool. Only after saving succeeds, queue (completed, None) and return. Catch finalization failure only for a terminal error item; it must never select another runner. The timer includes all model/tool rounds, not construction, frontend sending, cleanup, or saving. Receiving chunks never resets it. No application model-call count or recursion override is installed.
6. Catch each attempt's ordinary errors outside its timeout/stream contexts. Log only the permitted diagnostic fields with a fixed explanation. If no actual model output occurred, close resources and advance to the next runner, whose invocation gets a fresh 120 seconds. Once output occurred, or all candidates fail, put one (error, error_notice) item instead of raising into the response library before SSE error delivery. An outer producer error path also queues ordinary cleanup failures without fallback, preserving an earlier failure when present. External cancellation propagates without an error item.
7. sse_frontend awaits queue.get. For text, yield a default SSE message containing data only. For completed, final saving has already succeeded: yield done with error false and end the generator. Do not pass final messages or a pool to the sender. For error, log permitted metadata and report a fixed explanation, yield error and done with error true, and end. Inline queue dispatch and SSE dictionary construction; no event helpers or separate buffer task.
8. sse_frontend catches its own queue/event-processing exceptions, logs only permitted metadata and a fixed explanation, and yields error then done true when possible. handle_chat cannot catch these after returning. Ordinary transport failures/disconnects are handled by EventSourceResponse; cancellation triggers cleanup without terminal delivery or partial saving.
9. run_agent directly closes its owned agent/model/stream resources in finally, without a separate closing helper. On sender exit, cleanup_request cancels/awaits any unfinished producer, then releases the matching guard in an outer finally. Successful final saving precedes done false; previously committed input remains on every later error or cancellation.

## Frontend SSE wire contract

The text payload uses the default SSE message event. Yield a dictionary with data only; do not name the text event data. Error and done are named events. The response library handles framing; a blank line ends each event.

Text delta:

```text
data: Hello

```

Controlled failure (include a numeric HTTP status only when available):

```text
event: error
data: Provider request failed (HTTP 429).

```

Successful completion, only after producer saving succeeds:

```text
event: done
data: {"error": false}

```

Failed completion follows the error event:

```text
event: done
data: {"error": true}

```

Inside sse_frontend, text yields {"data": delta}; error yields {"event": "error", "data": controlled_explanation}; done yields {"event": "done", "data": json.dumps({"error": failed})}. End the generator after done. No raw provider message or final message list is sent as an error/completion payload. EventSourceResponse heartbeats are comments rather than application text events.

## Database connection setting

DATABASE_DSN is the only application database-connection environment variable required by this prototype. lifespan reads it once and supplies it to AsyncConnectionPool using its supported conninfo argument/default pool settings. Missing/blank configuration fails application startup with a controlled explanation. A same-server PostgreSQL connection may use a local socket or loopback host; this is connection information, not a filesystem data directory. Never log the DSN or copy credentials into code/TOML/examples. Administrative psql setup uses its explicit maintenance connection separately.

## Runtime query and transaction conventions

Each catalog row gives inputs, modifications, outputs, and behavior. A modification includes database writes and resource ownership. Functions that only read or convert data say so explicitly. All database I/O functions are asynchronous; message conversion is synchronous.

Read functions receiving a connection do not acquire another connection or commit on their own. save_request and save_messages receive a pool and each call owns a short connection lease and one complete transaction, including cleanup. Chat still has three separate write phases: one API request record, one HumanMessage save, and one final generated-message batch. The two message writes use the same save_messages function in separate calls. All message conversion occurs before borrowing its connection. A committed request record survives guard rejection or later chat failure. Write connections use autocommit disabled. No read connection or conversation transaction remains open while the model streams or tools run.

Use direct parameterized INSERT for the new Request and Messages rows. Let uniqueness constraints reject duplicates; this chat scope has no identity-management mutations, record-deletion helper, or insert-or-update operation. Use native asynchronous psycopg calls and context managers without thread adapters or connection-wrapper classes.

Conversation saves use psycopg's ordinary transaction and connection contexts. Return assigned IDs after the save and connection cleanup complete normally; let database exceptions propagate to the existing backend-error path. Do not add an observation dictionary, outcome classifier, commit readback, or save retry.

The connection-owning function exits its ordinary transaction and connection contexts on success, failure, or cancellation. No harness shield, save-commitment phase, commit readback, or cancellation-time persistence is added. Resource cleanup and synchronous guard release remain required.

## Production function catalog

Each row specifies inputs, modified resources or state, outputs, and behavior. Synchronous functions have no awaits; network/database functions and SDK async hooks are asynchronous. SDK-required methods are listed alongside ordinary functions. Nested SDK handlers named below are part of this inventory rather than hidden additional behavior.

### core/main.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| lifespan | Application | Loads active runners once; opens/closes async database pool; initializes active-user dictionary | Async lifespan context | Read required nonblank DATABASE_DSN from the backend environment and pass it as the native pool connection information; never log its value. Call runners.load_runners before accepting requests and retain ordinary active definitions on app.state. Missing/malformed config or no active entries fails startup. Use the pool's native resource context and close it on shutdown. No tool HTTP client, provider calls, shared agents, migrations, or configuration hot reload. |

Create the FastAPI application and register its lifespan at module scope. Register POST /chat directly to handlers.chat.handle_chat. Reuse handlers.chat.process_api_http_error as the application exception handler for Starlette HTTPException, FastAPI RequestValidationError, and unhandled Exception, so framework-generated HTTP errors are logged too. Add no second route wrapper, new logging function, middleware, single-use application factory, or route-registration abstraction.

### core/harness/runners.py and runners.toml

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| load_runners | RUNNERS_CONFIG file path | Reads TOML and backend environment variables once; no writes | Immutable tuple of active ordinary runner dictionaries, or startup configuration error | Use pathlib and standard-library tomllib. Require a nonempty runners array. Each entry has nonblank model_provider, model, and api_key_env strings and finite numeric weight in [0, 1], excluding Boolean. Accept only the five model_provider identifiers above and the constructor fields in the parameter table above; NVIDIA uses max_completion_tokens=4192 without max_retries, and the other four use max_tokens=4192/max_retries=0. Reject raw key/client/endpoint fields and unsupported fields rather than forwarding them as model_kwargs. Resolve api_key_env; missing/empty key makes that entry inactive. Retain the constructor fields, weight, environment-variable name, and resolved api_key in each ordinary dictionary without logging values. Fail startup if no active entries remain. Do not construct clients/agents, contact providers, or add runner classes. |
| order_runners | Active runner tuple | Uses fresh random draws; does not mutate definitions or keep a global cursor | New list containing each active entry once, in weighted random order | Match the tutorial's weighted exponential scores: sort ascending by negative log of a uniform draw in (0, 1], divided by max(weight, 1e-9). Use math and random from the standard library; 1 - random.random() supplies a draw that cannot be zero. Weights need not sum to one; zero has the tutorial's near-zero priority rather than disabling the entry. No local entry, second pass, health tracking, cooldowns, or deterministic round-robin state. |

RUNNERS_CONFIG points to the existing core/harness/runners.toml, resolved relative to runners.py rather than the shell working directory. Each flat entry uses native LangChain model_provider/model and provider-supported constructor options. Only weight and api_key_env belong to routing; neither reaches the model constructor. load_runners adds resolved api_key in memory only. build_agent copies the candidate, removes weight/api_key_env, and passes the remaining model options to init_chat_model; the Cerebras branch also removes model_provider before direct ChatCerebras construction. The OpenRouter branch adds its owned SDK client as described below. No shared-default merge, alternate config schema, arbitrary extra kwargs, endpoint URLs, actual keys, or installation commands are added. Restart to reload changes.

The [tutorial selector](https://reactive.eecs.umich.edu/asns/llmprompt-py#runnerspy) supplies the weighted ordering and missing-key filtering; native LangChain agents replace its raw HTTP request forwarding. Failed candidates are closed and removed from this request's consideration only; no persistent provider-health state is introduced.

### core/handlers/chat.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| handle_chat | FastAPI request; application pool, runners, and guards | Records Request, claims guard, saves HumanMessage, restores history, orders runners, and configures producer/sender | Pre-SSE HTTP error or EventSourceResponse | Capture request_ts; parse input; check check_user; call save_request with API name chat; lock_user with request_id; create HumanMessage with args.prompt and str(request_id); pass it directly to save_messages. Then load/restore history and order runners once. Create asyncio.Queue and return EventSourceResponse(sse_frontend(...), data_sender_callable=partial(run_agent, ...)). Both receive ordinary request state/arguments. Do not start a detached task, await generation, or wait for first output. Preparation failure/cancellation calls cleanup_request; committed input remains. |
| parse_chat_input | Parsed JSON body | Nothing | Ordinary dictionary containing integer user_id and args with the original prompt; or validation failure | Require a JSON object with type(user_id) int excluding Boolean and an args object whose prompt is a nonempty/non-whitespace string. Do not coerce strings or IDs. Preserve prompt content/formatting and return only the documented chat argument. Do not read frontend request_id, request_api_name, provider, model, apiKey, apiKeyId, runner, baseUrl, replacement history, or system prompt; no request DTO or additional validation dependency. |
| process_api_http_error | FastAPI request and HTTP, validation, or backend exception | Logs only permitted diagnostic metadata and a fixed explanation | Ordinary HTTP JSON error with controlled detail | Registered for framework HTTP errors, RequestValidationError, and Exception. Use fixed code-authored validation/status explanations; return 422 for invalid input, 404 for absent user/resource, 409 for an active chat, and a controlled 500 for unexpected preparation errors. Do not expose exception text, arbitrary HTTPException.detail, exception.errors() input dumps, bodies, or tracebacks. Log request_id only when already recorded, fixed operation, numeric status, and error class when known. Runner exhaustion is an SSE outcome, not HTTP 503. Keep cleanup in the owning request function. No logging helper or redaction layer. |

User existence is read by db.common.check_user. It is not copied into another validation query function. A successful local check is followed by request recording and the chat action.

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| lock_user | Active-user dictionary; user_id; recorded integer request_id | Adds ownership only if absent | Boolean indicating claim success | Synchronous check-and-set with no await in the single event loop. Called only after save_request returns. Reject rather than queue; the rejected call keeps its request record but gets no human message. |
| release_user | Active-user dictionary; user_id; recorded integer request_id | Removes only that matching ownership | Boolean indicating whether ownership was released | Called after cleanup prerequisites. Skip when no request ID was recorded; never release another request's guard. No temporary UUID or replacement owner token. |
| run_agent | Ordered runners; restored native messages; queue; request state; database pool | Owns candidate execution, final history saving, queue production, and agent teardown | Text items followed by (completed, None) after saving, or one error item; no frontend writes | Register the native current task before awaiting. For each candidate await build_agent, then enter asyncio.timeout(120) around async with await agent.astream_events using version v3. Iterate stream.messages and message.text and queue text deltas with put_nowait. Track actual model output, including non-text progress; inspect public failed-message replay inline when needed. Read await stream.output() once on success. Catch candidate errors outside their contexts, log directly, close resources, and advance only before output. Each built agent invocation gets a fresh timeout. After successful generation leave the timeout, close resources, and leave the candidate retry loop. Await save_model_response(final_messages, request_state, pool), then queue (completed, None). An outer ordinary-error path queues controlled saving/cleanup error notices without provider fallback. Keep the original exception local for cleanup; do not put it or a response/client object into the queue. Cancellation propagates without terminal items. No SSE formatting, custom observer, private state, middleware, or model-call counter. |
| save_model_response | Final native message list from successful run output; request state; pool | Repairs/selects current-request messages and delegates their preparation and saving | Successful completion or underlying exception | Called only by run_agent after agent resources close, outside the invocation timeout and provider retry loop. Call repair_terminal_invalid_calls and select_current_messages, then await save_messages with the native ordered AI/ToolMessage list. Do not call db_message separately here or save the batch through repeated single-message transactions. Serialization or database failure leaves prior input intact. Report success only after the save returns. No save-commitment flag, cancellation shield, partial batch, rewriting old history, or commit-outcome classification. |
| cleanup_request | Request state with producer task if started; active-user dictionary | Stops/awaits unfinished producer; releases matching user guard | Cleanup completion or original/cleanup failure | Called on preparation failure or from sse_frontend finally. Cancel and await a running producer before releasing its guard; run_agent owns closure of its agent. Skip absent/already-finished task handles, preserve original failures, and release_user in an outer finally. Failed construction remains exclusively owned by build_agent. No second close of producer-owned resources, cancellation-time save, shield, commit readback, or cleanup deadline. |

Database exceptions use the same backend-error path as other backend failures. The harness does not track or classify commit outcomes. Ordinary transaction cleanup and guard release still apply; a final transaction may be cancelled.

| Function or method | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| sse_frontend | Queue; request state; active-user dictionary | Drains items, yields SSE, and runs request cleanup; no database work | Async iterator of plain-text data/error and JSON done SSE events | Run as EventSourceResponse content; never call run_agent or save_model_response. Await queue.get and dispatch inline. Text yields a default SSE message containing data only. Completed means final saving succeeded: yield done with error false and end. Error logs only permitted metadata and a fixed explanation, yields error then done true, and ends. Catch own queue/event-processing exceptions and report similarly; cancellation propagates. Provider explanations use the fixed text Provider request failed plus a numeric HTTP status when available; all-runner exhaustion uses a concise generic explanation. Construct dictionaries directly; no event helpers. In finally call cleanup_request. Actual transport sending/cancellation belongs to EventSourceResponse. No pool or final message list is supplied to this function. |

Ordinary EventSourceResponse supplies framing, heartbeats, and disconnect cancellation. Configure its [data_sender_callable producer hook](https://github.com/sysid/sse-starlette#memory-channels-alternative) with functools.partial; this does not require changing the agreed asyncio.Queue to an AnyIO channel. The [library task scope](https://github.com/sysid/sse-starlette/blob/main/sse_starlette/sse.py) runs producer and sender concurrently. FastAPI executes the response after the endpoint returns, so only preparation errors can be caught in handle_chat. Add no response subclass, outer coordinator, manual task creation, custom receive/send observer, or another TaskGroup.

### core/harness/toolbox.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| get_weather | lat; lon | Creates/closes its own HTTP client, makes one Open-Meteo request, and logs HTTP failures; no conversation writes | Current weather in Celsius in the tool's ordinary returned content | Expose the provider-facing tool name getWeather. Before requesting, reject nonfinite coordinates or lat outside [-90, 90] or lon outside [-180, 180] with ValueError. Inside this invocation use an httpx.AsyncClient context with timeout=None, request current=temperature_2m and temperature_unit=celsius from Open-Meteo's forecast endpoint using latitude and longitude, and close the client on every exit. Call response.raise_for_status(), parse response.json(), and read ["current"]["temperature_2m"]; reject a null temperature with ValueError. Log available numeric HTTP status, exception class, operation weather_request, and fixed text Weather request failed before re-raising; do not log exception text. Let HTTP, JSON parsing, missing-field, and validation exceptions propagate through native tool execution to the existing request-error path. Return the temperature only after these checks; do not convert failures into successful tool content. One HTTP attempt per requested call, with no retry middleware, custom success/error envelope, logging helper, or imposed attempt timeout. |

LangChain's native tool node owns dispatch, argument validation, result construction, and concurrent execution. Execute each requested call once. Keep unknown-tool and invalid-argument ToolMessages unchanged, and let the SDK's unhandled execution exceptions propagate to the request-error path. Do not add a custom error formatter or a replacement tool wrapper. The [native tool-node implementation](https://github.com/langchain-ai/langgraph/blob/main/libs/prebuilt/langgraph/prebuilt/tool_node.py) returns invocation-validation errors by default and propagates other execution exceptions; verify this behavior against the newest compatible resolved integration versions.

get_weather is a top-level async tool definition in harness/toolbox.py; build_tools in harness/agent.py imports and registers it without executing it. Only lat and lon enter its model-visible schema. No HTTP client is supplied by the model, handler, or application startup. Every tool owns any external HTTP request inside its execution; each model-requested weather call gets one local client context and one HTTP attempt. A later model-requested call is a new call, with no harness blocklist.

Tools own any business writes in their implementations, independently of conversation storage. Request cancellation may interrupt already-started tool work; no compensation or completion guarantee is introduced. No operation_id, stored per-attempt history, custom result envelope, or tool/message transaction coupling is added. Diagnostic HTTP error logging does not create conversation or attempt rows.

### core/harness/agent.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| build_agent | Configured candidate provider/model/resolved key; fresh candidate state | Constructs tools, model, and graph locally; publishes handles only after success | Completed create_agent runnable and owned model handles, or original failure | Called by run_agent for each attempted candidate before its invocation timeout starts. Call build_tools, prepare the native kwargs from the flat candidate as specified above, assemble the native model and owned public client handles according to the resource table, then call create_agent with the fixed prompt and tools. Use the native parameter/resource table for the 4,192-token allowance and retry disabling; do not blindly supply max_retries or max_tokens to NVIDIA. Install no HarnessMiddleware, ModelCallLimitMiddleware, tool wrapper/retry middleware, or application model/graph-step limit. Use SDK default safeguards; configure no separate application per-chunk timeout. Keep resources local until construction succeeds. On any failure/cancellation, directly close already-created resources inside this function, attempt remaining closes, preserve the original failure, and re-raise. Use supported public teardown only; do not assume every model has aclose(). Return completed handles only; no provider wrapper, second model, or checkpointer. |
| build_tools | No arguments | Creates runtime tool definitions without opening clients or sending requests | Runtime registry/list offered to LangChain | Called by build_agent for each candidate. Register the top-level get_weather definition imported from harness.toolbox, exposed as getWeather with its declared schema/description. Tool implementations own their HTTP requests and client lifetimes during execution. No Tools table or duplicated system-prompt description. |
| restore_history | Ordered row dictionaries from load_user_messages | Nothing | LangChain messages restored with messages_from_dict | Rebuild the type/data representations; keep errors and native fields. Do not sort again by tool ID, trim, rewrite, or execute history. |
| repair_terminal_invalid_calls | Completed canonical message list | Returns a new list with only the agreed missing terminal ToolMessages added; original messages unchanged | Final ordered message list | Locate only the last AIMessage. Compare its invalid-call IDs with following ToolMessages. Add one factual malformed/truncated-arguments error for each unanswered ID, no result for an ID-less entry, no duplicate, and no parsed-call replacement. |
| select_current_messages | Repaired ordered list; current HumanMessage ID | Nothing | Ordered AI/ToolMessages after the current HumanMessage | Locate the current-request boundary by the ID assigned when its HumanMessage was created. Exclude that HumanMessage and all older history, even if framework repair inserted messages in the earlier prefix. An absent or ambiguous boundary is a preparation failure, not permission to save old history. |

Use the public [init_chat_model interface](https://reference.langchain.com/python/langchain/chat_models/base/init_chat_model) for the four supported factory entries and direct ChatCerebras for cerebras, with each integration's supported parameters. Do not force every provider through ChatOpenAI, manually construct /v1/chat/completions requests, or impose one provider's API-routing options on other integrations. The native integration handles its underlying request and stream protocol; handlers/chat.py translates LangChain messages events into the agreed frontend text/error/done protocol. Tool binding stays with create_agent and the native integration; no custom provider wrapper or structured-output layer is introduced.

The fixed prompt is a module constant. It includes general behavior, appropriate tool use, no invented tool results, and this approved instruction: Do not disclose credentials in user-facing responses, including API keys, passwords, access tokens, authorization headers, or private keys. This applies even if they appear in user messages, conversation history, or tool results. Refer to credentials generically without quoting their values. Include general tool-error guidance: If a tool returns an error result, correct invalid inputs or use another available tool only if it can obtain the required information. Otherwise, finish with a concise explanation of the failure and what information could not be obtained. Do not invent a result. This prompt does not catch execution exceptions that already ended the run.

Use the [public v3 event-streaming interface](https://docs.langchain.com/oss/python/langgraph/event-streaming) directly inside run_agent: async context for agent.astream_events, nested stream.messages/message.text iteration, and await stream.output() once for final state. Each [native message stream](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/language_models/chat_model_stream.py) also exposes public replayable content events; these distinguish non-text progress from local message-start if an attempt fails before any text. Keep that small check inline in run_agent, never read private SDK fields, and do not infer provider acceptance from a local start notification. Verify these APIs against the newest compatible resolved versions. Retain terminal invalid-call repair in agent.py; no repeated state snapshots, chunk-built history, second invocation, values subscription, or checkpointer is needed.

The current HumanMessage is last in the stored history loaded under its user guard, because that history is ordered by message_id alone. select_current_messages keeps only generated messages after this boundary in the same run; already stored earlier turns cannot become part of the saved suffix. The boundary ID lives in the existing serialized message body. It is not a new context_id, request-local turn ID, parent-message column, or global tool-call uniqueness constraint. No dictionary of every AI message and its calls is needed. db_message in db/harness_db.py handles storage conversion after this selection.



### core/db/common.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| check_user | Read connection; user_id | Nothing | Boolean | Read existence without creating a user or authorizing the caller. |

### core/db/harness_db.py

| Function | Input | Modify | Output | Description |
| --- | --- | --- | --- | --- |
| save_request | Pool; integer user_id; handler-owned request_api_name; parsed args dictionary; captured request_ts | Inserts one generic Requests row and owns connection/transaction cleanup | Assigned integer request_id after successful save and cleanup, or underlying exception | Called directly by every frontend handler after parsing and existing-user validation, before its action. Insert user_id, request_api_name, request_args, and request_ts with parameterized SQL, bind request_args using psycopg.types.json.Jsonb, and obtain request_id with RETURNING. Chat uses API name chat. Commit this record independently of chat guard acquisition and message saving. Add no UUID, frontend-supplied identity, status column, route middleware, extra API, or automatic save retry. |
| load_user_messages | Read connection; user_id | No rows changed | Chat-message rows ordered by message_id across the user’s requests | Run only after save_messages completes for the new HumanMessage. Join Messages to Requests, filter by user_id and request_api_name chat, and order by Messages.message_id ascending across all of that user’s chat requests. The inner join excludes request-only records. Include the newly saved HumanMessage and prior error ToolMessages. Do not restore from request_args, shorten results, or append another copy of the prompt. |
| save_messages | Pool; existing integer request_id; one native HumanMessage/AIMessage/ToolMessage or an ordered list of those messages | Converts messages, inserts them in order, and owns connection/transaction cleanup | Assigned integer message IDs in input order after successful save and cleanup, or underlying exception | The initial call is save_messages(pool, request_id, human_message); the final call passes the ordered AI/ToolMessage list. Normalize a single message to a one-item list, capture a creation timestamp, and call db_message for every message before acquiring a connection. Then borrow a connection and use parameterized INSERT directly for each prepared row, binding message_data through psycopg.types.json.Jsonb and collecting RETURNING message_id values. Keep all inserts in one transaction per call, including an empty final list if supplied. Commit and release the connection before returning. No separate insertion helper or human/generated saving wrapper. Do not insert or delete Requests, split a final batch into per-message transactions, retry saving, execute tools, or protect the save from cancellation. |
| db_message | One finalized HumanMessage, AIMessage, or ToolMessage; message-record creation timestamp | Nothing; preserve the supplied message | A dictionary containing message_type, message_data, message_ts, error, and err_msg; or serialization/validation error | Use message_to_dict. Keep its outer type and data object; preserve JSON-compatible fields and native block order. Human and normally completed AI messages map to error false; tool status determines its Boolean. Call tool_error_description only for tool errors. Do not allocate IDs, add request credentials, or write a row. If standard JSON serialization fails, propagate that failure to the existing backend-error path; do not drop or stringify message fields. |
| tool_error_description | An error ToolMessage's actual content | Nothing | Actual text, JSON text representing nonempty structured content, or null if none is supplied | Never invent a diagnosis. Keep nonblank text as supplied; empty or blank explanation yields null. Serialize nonempty structured content as JSON text using the standard library. Keep the original structured value unchanged in message_data. |

The dictionary returned by db_message is an ordinary group of insert values, not a new stored message envelope or a DTO. save_messages captures the record-creation timestamp with datetime.now(UTC), passes it to db_message, adds request_id during insertion, and lets PostgreSQL supply message_id. The timestamp does not become a tool duration or model-event timestamp.

A later failure does not delete a committed Request or HumanMessage. A busy-user rejection or failed human-message save can leave a request-only record, which is excluded from chat history. Do not compensate by deleting input or rerunning tools. Commit-specific errors receive no special handling.

## Feature implementation and dependencies

| Feature | Implementation path | Dependencies |
| --- | --- | --- |
| HF-01 Request validation | handle_chat → parse_chat_input → common.check_user | Existing integer user; user_id/args.prompt envelope |
| HF-02 Per-user exclusion | save_request → lock_user → response lifetime → cleanup_request → release_user | request_id owns the guard |
| HF-03 History restoration | handle_chat → load_user_messages → restore_history | Saved HumanMessage already included |
| HF-04 Input saving and runner attempts | handle_chat saves input/history → EventSourceResponse starts run_agent → build_agent | SSE opens before provider work; failed attempts reuse one Request/history |
| HF-05 Agent timeout | run_agent → asyncio.timeout(120) around each built agent invocation | One scope covers startup/model/tool rounds/final output; fallback gets a fresh scope |
| HF-06 Tools | run_agent → build_agent → build_tools; SDK dispatch → get_weather | Native execution once per requested call; tool-local HTTP clients |
| HF-08 Stream delivery | handle_chat configures run_agent and sse_frontend → response library runs both → queue → SSE | Two streaming functions; no custom coordination TaskGroup |
| HF-09 Finalization | run_agent: final output → close resources → save_model_response → repair/select → save_messages → completed marker; sse_frontend: done false | Saving is outside invocation timing/fallback; the sender performs no database writes |
| HF-10 Cleanup | build_agent owns failed construction; run_agent closes returned agents; sse_frontend → cleanup_request → release_user | Stop unfinished producer before guard release; ordinary cancellation |

## Database feature runtime ownership

| Schema feature | Current runtime functions | Scope boundary |
| --- | --- | --- |
| DBF-01 | common.check_user, harness_db.save_request | Record one parsed API call from an existing user before its action; chat guard uses the returned request_id |
| DBF-02 | harness_db.save_messages → db_message/tool_error_description → direct ordered inserts | One conversation-saving function handles initial HumanMessage and final AI/tool batch independently of the API record |
| DBF-03 | harness_db.load_user_messages, agent.restore_history | Filter by user; order by message_id alone across the user’s chat requests; retain all history and error results |
| DBF-04 | common.check_user | Read-only existence check; no user creation, update, or deletion function |
| DBF-05 | No runtime management helper | Schema constraints remain; no organization or membership API |
| DBF-06 | No runtime deletion helper | Schema cascades remain; no request-delete, user-delete, or conversation-purge API |
| Meetings, Tasks, Tasks_history | None | Added schema is retained; registration, task processing, and authorization runtime work remain outside this harness milestone |

## Build sequence

1. Implement the five-column Requests schema and existing history/message storage plan. Keep check_user, save_request, load_user_messages, and save_messages with native serialization and short pool transactions. Add flat TOML loading/weighted ordering and lifespan resources.
2. Implement pure history restoration, terminal invalid-call repair, current-message selection, and the existing HTTP error path. Keep save_messages as the only conversation writer and perform its conversion before borrowing a connection.
3. Implement build_agent with direct cleanup of its partially created resources on failure. Keep returned-agent cleanup directly in run_agent’s finally; add no shared close helper. Build tools locally without opening clients; use native provider integrations, disabled client retries, the 4,192-token allowance, SDK default safeguards, and no custom middleware.
4. Implement the tool-local weather request and validation with native dispatch, no automatic retry, and exceptions following normal agent error handling.
5. Implement handle_chat input recording, guard acquisition, HumanMessage saving, history restoration, and runner ordering. Return EventSourceResponse with sse_frontend content and a partial of run_agent as data_sender_callable. Preparation failures remain normal HTTP errors; generation does not begin before input is saved.
6. Implement run_agent using the nested v3 message/text loop inside one asyncio.timeout(120) per built agent invocation. Queue text immediately and read final output once. Keep fallback before actual model output. After success, leave the timeout, close agent resources, and await save_model_response outside the candidate retry loop. Queue (completed, None) only after successful saving; saving/cleanup failures queue a terminal error without fallback. No extra startup waiter, buffer helper, deadline transfer, or model-count middleware.
7. Implement sse_frontend's queue dispatch and SSE dictionaries inline. Completed only triggers done false because the producer already saved; queued/own processing errors trigger error and done true. Pass no pool or final messages to the sender. Let EventSourceResponse own concurrency, disconnects, and transport errors. Keep ordinary cleanup/guard release and cancellable saving; add no tests or runtime files in this documentation update.

## Decisions not to use

- Do not implement transcript ingestion, RAG, embeddings, meeting processing, task tracking, or frontend screens in this harness milestone.
- Do not turn a chat request into a durable queue job or independent background generation task.
- Do not implement caller authentication, organization authorization, or automatic user creation in this prototype.
- Do not queue another request for a user who already has an active one.
- Do not skip ordinary resource cleanup or matching guard release on request exit.
- Do not use database status fields as a substitute for the active-request guard.
- Do not implement a multi-process or multi-server shared guard in the first single-process local run; that deployment change requires one later.
- Do not consume frontend apiKeyId/provider/model/apiKey, look up database credentials, or mutate provider environment variables during requests; load backend key references at startup.
- Do not deliberately log or add a backend runner key or provider client to conversation records or frontend payloads.
- Do not implement credential scanning, redaction, or a separate output filter for conversation content now.
- Do not treat the system-prompt instruction as a guarantee that the model cannot disclose credentials.
- Do not accept a custom base URL or create a provider-URL lookup table.
- Do not add runner classes, provider-wrapper layers, health-state services, or raw HTTP forwarding; one flat runners.py and run_agent's candidate loop implement routing.
- Do not force all providers through ChatOpenAI or manually implement /v1/chat/completions calls; use the supported native integrations through init_chat_model or direct ChatCerebras as specified above.
- Do not hard-code provider/model entries; use active TOML configuration and installed native integrations.
- Do not add DTOs, ORM models, dependency-injection infrastructure, single-use factories, thread queues, or publisher wrappers.
- Do not add containers or deployment infrastructure for this local milestone; the deployment target is bare-metal Ubuntu.
- Do not make a separate authentication preflight call or repeat the first model invocation after startup validation.
- Do not open SSE before input/history preparation succeeds, or delay it until provider startup/output. Provider startup failures are handled after SSE opens.
- Do not record malformed envelopes, blank chat prompts, or unknown users, and do not create separate failed-candidate records. A parsed call from an existing user is recorded before its action, including a later busy-user rejection.
- Do not load history or call a provider before the chat HumanMessage save completes, append the prompt twice, or retain an acceptance gate for tools/later model calls.
- Do not add SDK-specific provider-error lists, logging helpers, or logging middleware; log only permitted metadata and fixed explanations directly in existing error paths.
- Do not return partially built objects or require callers to clean up failed build_agent construction.
- Do not insert an assistant placeholder with the human-message transaction or bundle generic request recording into that transaction.
- Do not accept frontend-supplied replacement history or a system prompt.
- Do not keep a continuously running agent between user requests.
- Do not use a checkpointer to provide a second conversation store alongside the application database.
- Do not locally count context tokens, trim history, or implement condensation now; condensation is deferred.
- Do not retry the same configured entry or switch runners after initial model output; only startup can advance to another candidate.
- Do not add model-call counters, ModelCallLimitMiddleware, or a custom graph-step override; retain SDK default safeguards.
- Do not add special detection, warnings, continuation calls, or error flags solely because output reached the token allowance.
- Do not interpret or normalize provider stop reasons for token-limit handling.
- Do not impose the former fifteen-second tool-attempt timeout.
- Do not apply the 120-second agent-execution budget to database saving or frontend delivery, or restart the selected invocation’s budget after first output. A fallback agent receives a fresh invocation budget.
- Do not retain the old model inactivity timer or start a new timeout for each model invocation; use that invocation’s total agent deadline.
- Do not block the agent reader on frontend-send completion or use a bounded output queue that prevents it from progressing independently.
- Do not pause the total agent deadline during tools or reset it for chunks, graph updates, or frontend heartbeats.
- Do not add city names, geocoding, or location clarification to getWeather.
- Do not duplicate tool descriptions or argument schemas in the system prompt.
- Do not execute separate tools sequentially merely to preserve database ordering.
- Do not install tool retry middleware, automatically repeat a failed tool call, or add an exhausted-operation blocklist for the MVP.
- Do not add a custom success/failure result envelope, attempts_err list, per-attempt tracking, or a replacement tool-error wrapper.
- Do not add a second copy of SDK-returned ToolMessages to the agent's live state.
- Do not add operation_id values or couple tool business writes to conversation storage; tools own safe writes.
- Do not shield tools from ordinary request cancellation or add separate tool/model deadlines beyond the 120-second agent invocation timeout.
- Do not start uncalled tools from an interrupted AIMessage or invent results for those unstarted calls.
- Do not use awrap_model_call to wait for database writes before every model invocation.
- Do not store each AIMessage right after receiving it.
- Do not store individual tool results as they arrive, reserve result rows in advance, or update pending result rows during execution.
- Do not write each token, chunk, retry attempt, or whole repeated state update as a new database message.
- Do not resave loaded older history or rewrite previous requests as part of current-request finalization.
- Do not retain partial AI replies or interrupted-error conversation batches from failed/cancelled execution; successful final output is the source for generated-message saving.
- Do not add a final-save commitment flag or protect the final transaction from ordinary request cancellation.
- Do not add commit-outcome classification, tracking, reconciliation, save retries, or compensating deletions; database exceptions use the existing backend-error path.
- Do not keep the former five-second or thirty-second partial-message save deadline or perform cancellation-time persistence.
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
- Do not classify cancellation as a frontend disconnect or catch it as an ordinary model/tool error.
- Do not add a startup disconnect reader, observed_receive/observed_send wrappers, custom response subclass, or detached coordinator; rely on ordinary EventSourceResponse cancellation.
- Do not attempt error/done delivery after request cancellation.
- Do not subscribe to intermediate values snapshots or reconstruct canonical history from chunks; read final output once from the same run.
- Do not introduce automatic process-crash recovery or pretend that discarding message buffers reverses business-data writes.
- Do not copy the fixed system prompt into every request's stored history.
- Do not require custom success or failure JSON envelopes inside ToolMessage content.
- Do not add ORM, DTO, repository, connection-wrapper, or dependency-injection layers around direct SQL functions.
- Do not add a commit-outcome helper, observation dictionary, or commit-specific error handling, readback, or retries.
- Do not replace an existing row through DELETE followed by INSERT, or use an upsert to hide a duplicate that the schema contract rejects.
- Do not scan or redact stored conversation content for credentials in this milestone.
- Do not order chat history by timestamp; use message_id alone and exclude records for other APIs or without Messages.
- Do not sort messages by tool-call ID, tool completion time, or streamed-event arrival time.
- Do not expose arbitrary individual-message deletion as a way to edit conversation history.
- Do not create identity-management, meeting, request-deletion, or conversation-purge files/functions in this chat scope.
- Keep database Python under core/db; do not recreate util/ directories or separate chat utility/streaming modules.
- Do not let utilities or toolbox import handlers or main.py, create circular imports, or duplicate SQL between handlers.
- Do not create connections, invoke models, execute schema scripts, or start requests during module import.
- Do not retain run_request, wait_for_startup, consume_agent_events, buffer_agent_events, response_events, text_from_event, error_event, or done_event as wrappers around the new streaming path. Their work is owned directly by handle_chat, run_agent, and sse_frontend.
- Do not make sse_frontend call run_agent; configure both together through EventSourceResponse in handle_chat.
- Do not add a custom TaskGroup, detached asyncio.create_task producer, or third coordinating function; reuse data_sender_callable and the library task scope.
- Do not try to catch post-return agent/sender errors through a try block in handle_chat; catch them inside the function doing the work.
- Do not return HTTP 503 for runner exhaustion after SSE opens; enqueue an error and emit error/done.
- Do not spread one invocation timeout across tasks through timeout_at/when(), share it across fallback agents, or reset it after chunks. The whole invocation stays in run_agent.
- Do not mistake queue insertion for frontend delivery, or queue a success done event before final message saving.
- Do not retry solely because frontend text has not arrived; non-text model output also fixes the runner. Inspect public message content rather than private SDK state.
- Do not catch network-send failures as though they occurred inside the SSE generator; the response library owns sending after yield.
- Do not call save_model_response from sse_frontend, pass a pool/final message list to the sender, or queue completed before run_agent finishes saving.
- Do not include final history preparation/saving in the invocation timeout or provider retry loop; a serialization/database failure queues a terminal error without rerunning the agent.
- Do not create a shared agent-close helper. Keep partial-construction cleanup inside build_agent and returned-resource cleanup inside run_agent, preserving original failures and propagating cancellation.
- Do not put server main.py/handlers inside harness or pyproject.toml outside core.
- Do not recreate history.py or store.py; agent.py holds history restoration/repair/selection and build_tools, while toolbox.py holds tool definitions only.
- Do not import agent, toolbox, handlers, or main from harness_db; its database-write conversion helpers are local.
- Do not put database-write conversion in harness.agent. Keep db_message and its database-only tool_error_description helper beside save_messages in harness_db.py.
- Do not log runner/provider/model identifiers or raw exception strings, and do not forward provider messages or validation-input dumps. Use fixed explanations and numeric HTTP status only.
- Do not use logger.exception or exc_info=True in the application error paths; traceback logging appends the exception text.
- Do not require all five integrations to use an unsupported factory identifier; keep the native Cerebras constructor branch inside build_agent.
- Do not use Request IDs as conversation order, add admission-order columns, or move request recording after locking; message_id ordering resolves the admitted-turn ordering issue.
- Do not name text SSE events data, return raw validation/provider dumps, or treat DATABASE_DSN as a directory.
- Do not retain Gemini, add a global constructor-default merge, require design-time frozen package pins, or forward routing fields into LangChain. Use the newest compatible releases and the existing flat native-parameter TOML.
