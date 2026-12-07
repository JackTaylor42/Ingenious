# Server and chat implementation


## Scope and authority

This document records the final filesystem and runtime design for the user-owned chat API. [AGENTS.md](../../AGENTS.md) supplies the approved prototype boundaries; [harness contracts](../archive/server&chat_description.md) define behavior, and [database implementation](database.md) defines the schema and SQL setup.

The backend uses Python 3.12+, FastAPI lifespan, native LangChain agents/provider integrations, psycopg 3 async pooling, httpx, and sse-starlette EventSourceResponse. core/ is the backend root. This document covers POST /chat, its demonstration weather tool and backend SSE delivery, and the implemented account/session extension. Other implemented Information, Zoom, and manual task-extraction APIs are specified in information.md and zoom.md. Workers, embeddings, and RAG remain excluded; core/ contains no frontend screens.

## Final filesystem

Paths are relative to the repository root. The tree lists the current runtime modules. Information and Zoom contracts are expanded in their own documents. Settings, virtual environments, and data artifacts are local rather than tracked runtime source.

```text
core/
├── main.py
├── ingenious.service
├── bin/                         source, service launcher, explicit SQL setup scripts
├── handlers/                    chat, users, organizations, members, tasks, meetings, zoom
├── utils/
│   ├── common/                  credential.py, verify.py, guards.py
│   ├── db/                      users.py, sessions.py, credentials.py, harness_db.py,
│   │                            organizations.py, members.py, tasks.py, meetings.py
│   ├── information/             members.py, tasks.py, meetings.py
│   ├── zoom/                    credential.py, zoom.py
│   └── harness/                 agent.py, runners.py, runners.toml, toolbox.py, summary.py
├── db/                          create.sql, delete.sql
├── implementation/              current design and function contracts
├── test/                        offline, SDK/ASGI, and native PostgreSQL tests
├── archive/                     historical contracts
└── data/                        local transcript, summary, and temporary artifacts
```

| File or directory | Responsibility |
| --- | --- |
| core/README.md | User environment configuration, database creation/deletion, backend start/stop, and API call instructions |
| core/pyproject.toml, core/uv.lock | Declared dependencies/Python requirement and resolved compatible environment; both tracked |
| core/.gitignore | Local backend artifacts excluded from version control |
| core/.env, core/.venv | User-maintained settings and shared Python environment |
| core/bin/source.sh | Activate core/.venv and export settings from core/.env or the supplied environment file |
| core/bin/create_db.sh, core/bin/delete_db.sh | Explicit native psql database setup/removal using DATABASE_DSN; details in database.md |
| core/bin/start.sh | Load the environment and launch Granian from the systemd working directory |
| core/ingenious.service | Boot startup, clean-exit restart policy, and the backend's port-binding capability |
| core/main.py | Application resources, lifespan, POST /chat registration, and shared HTTP error formatting/logging |
| core/utils/common/credential.py | Password/session validation, protected request admission, and safe metadata logging |
| core/utils/common/verify.py | Envelope/account JSON parsing and ID/login validation without session mutation |
| core/utils/common/guards.py | Cancellation-safe waiting for started blocking filesystem mutations |
| core/handlers/chat.py | Parse/admit requests, configure producer/sender, route candidates, deliver SSE, finalize persistence, and clean up |
| core/utils/harness/runners.py | Startup TOML validation/key resolution and weighted candidate ordering |
| core/utils/harness/runners.toml | Sixteen flat backend-owned runner entries with key-variable names, without secret values |
| core/utils/harness/agent.py | Fixed system prompt, native agent/tool assembly, history restoration, terminal invalid-call repair, current-message selection, and native message/error conversion |
| core/utils/harness/toolbox.py | Top-level async get_weather definition, exposed to models as getWeather |
| core/utils/db/users.py | User existence reads and account SQL |
| core/utils/db/harness_db.py | Conversation reads and ordered prepared-row writes on caller-owned connections |
| core/db/create.sql, core/db/delete.sql | Complete explicit schema/dev seed creation and whole-database deletion |
| core/archive/db_description.md, core/archive/server&chat_description.md | Archived database and harness behavioral contracts |
| core/implementation/ | Final database and runtime implementation design; no process logs |
| core/test/ | Contract, pure-function, native SDK/ASGI, and optional native PostgreSQL tests; configuration, fixtures, test plan, and validation records |

handlers, utils, utils.db, utils.harness, and utils.common use Python namespace packages without __init__.py or re-exports. Run from core/ with main:app and import handlers.*, utils.db.*, utils.harness.*, and utils.common.* directly. core/utils contains handler support: utils.db owns runtime SQL functions accepting caller-owned connections; the verifier and chat functions own connection contexts; utils.harness owns agent/tool/runner support; utils.common separates credential/session logic, envelope/field validation, and filesystem guards. utils.information owns item access and snapshot preparation; utils.zoom separates OAuth credentials from meeting resources. core/db contains only create.sql and delete.sql for explicit database setup and removal. There is no runtime path manipulation or import-time connection, provider invocation, or SQL setup.

## Module boundaries and application resources

| Module | Project imports | Boundary |
| --- | --- | --- |
| main.py | handlers.chat, handlers.users, other registered handlers, utils.harness.runners | Lifetime, route registration, shared HTTP error formatting/logging |
| utils/common/credential.py | utils.common.verify, utils.db.sessions | Password/session validation and metadata-only logging |
| utils/common/verify.py | None | ID/login checks and session-independent account/envelope parsing |
| utils/common/guards.py | None | Await blocking filesystem mutations through cancellation before releasing ownership |
| handlers/chat.py | utils.harness.runners, utils.harness.agent, utils.common.credential, utils.db.harness_db | Request orchestration, streaming, final saving, cleanup |
| utils/harness/agent.py | utils.harness.toolbox | Native assembly and pure message helpers |
| utils/harness/toolbox.py | None | Tool execution and tool-local HTTP resources |
| utils/harness/runners.py | None | TOML/environment loading and ordering |
| utils/db/users.py, utils/db/sessions.py, utils/db/harness_db.py | None | Plain SQL on caller-owned connections; no pure conversion helpers |

The application owns the active runner list, native async database pool with dict rows, a lifespan-scoped Zoom httpx client, chat_guards keyed by user_id, and meeting_guards keyed by meeting_id. Guard values are owning request IDs. Source retrieval and summary generation share meeting_guards; account deletion uses neither guard. Lifespan loads configuration once, requires nonblank DATABASE_DSN, opens the pool through its native context, and closes it on shutdown. There are no startup provider calls, shared model agents, migrations, or configuration hot reload. The Zoom HTTP client is shared; chat tool/provider clients keep their own documented lifetime. Resources pass as ordinary arguments; there are no DTO, ORM, dependency-injection, repository, or service layers.

## Environment and process design

source.sh is sourced from Bash on the Linux server. It resolves core/ independently of the working directory, activates core/.venv/bin/activate, exports settings, and preserves the caller's directory and allexport setting. Its optional environment-file argument is relative to the caller's directory unless absolute. Backend Python reads exported variables and does not open .env.

On Ubuntu, start and stop the backend with sudo systemctl start ingenious.service and sudo systemctl stop ingenious.service. Systemd sets the working directory to core/ and runs start.sh, which sources bin/source.sh without arguments and execs python -m granian main:app with the ASGI interface, host 0.0.0.0, port 443, one worker, and HTTP auto negotiation. HTTPS uses core.crt and core.key from the repository root. The launcher does not call systemctl, and there is no stop.sh wrapper. The core/ingenious.service unit runs as ubuntu with CAP_NET_BIND_SERVICE, starts after network/PostgreSQL startup when enabled, and uses Restart=on-success with a three-second delay. Clean, unrequested exits restart; crashes and startup failures do not. systemctl stop waits for service termination and suppresses automatic restart. One worker is required by the process-local chat and meeting guards.

Systemd owns process tracking; the launcher no longer creates core/.backend.pid. A manual stop lasts until a manual start or the next VM reboot; disabling the service also prevents boot startup. The managed environment is core/.env. PostgreSQL remains user-managed and running across backend resets. The database scripts perform explicit setup/deletion; server startup does neither. The user workflow is in [README.md](../README.md).

The user supplies DATABASE_DSN, provider key variables, and a separate TEST_DATABASE_DSN for database integration tests. Credential files and resolved values are never inspected, printed, searched, diffed, or logged by tooling; authorized execution may load them through source.sh/start.sh. Runner configuration stores variable names only. pyproject.toml and uv.lock remain tracked; environments, credentials, and caches remain local.

## Runner configuration and selection

Each runners.toml table has model_provider, model, api_key_env, weight, and exactly the native constructor options below. Nonblank strings, finite non-Boolean weight in [0, 1], positive integer token limits, and nonnegative integer retry settings are required. Token limits and retries are administrator-configurable. Provider names have no application allowlist; native construction determines integration availability and compatibility at invocation time. Raw keys, arbitrary options, custom endpoints, and client objects are rejected. Missing or empty key variables disable entries; no active entries fails startup. Resolved keys remain in ordinary backend dictionaries in memory.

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
| groq | qwen/qwen3.8-27b | 0.1 | GROQ_API_KEY |
| groq | openai/gpt-oss-120b | 0.1 | GROQ_API_KEY |
| groq | openai/gpt-oss-20b | 0.1 | GROQ_API_KEY |
| openrouter | nvidia/nemotron-3.5-lightning:free | 0.2 | OPENROUTER_API_KEY |
| openrouter | openrouter/free | 0.2 | OPENROUTER_API_KEY |

These configured model IDs are deployment choices; account access and provider availability are external prerequisites. Weights are relative per-entry preferences rather than percentages. Each request orders active entries once using ascending -log(1 - random()) / max(weight, 1e-9). Zero retains near-zero priority. Entries remain separate candidates; definitions are not mutated and there is no global cursor, health cache, or cooldown.

### Native constructors and resource ownership

build_agent copies candidate fields and removes weight/api_key_env. Native integrations own model calls, tools, endpoints, and streaming. The table lists deployment defaults rather than fixed numeric requirements; configured values pass through unchanged. NVIDIA uses max_completion_tokens without max_retries; other entries use max_tokens and max_retries. Additional provider names pass to init_chat_model without custom resource handling or a compatibility guarantee.

| Provider | Constructor and native options | Owned resources |
| --- | --- | --- |
| Cerebras | Direct ChatCerebras after removing model_provider; max_tokens=4192, max_retries=0 | Supply request-local httpx.Client and AsyncClient through http_client/http_async_client; close both directly |
| Groq | init_chat_model with model_provider=groq; max_tokens=4192, max_retries=0 | Same owned transport options and teardown |
| Mistral | init_chat_model with model_provider=mistralai; max_tokens=4192, max_retries=0 | Retain public model.client/model.async_client and close them |
| NVIDIA | init_chat_model with model_provider=nvidia; max_completion_tokens=4192; no max_retries field | Native async request/stream owns its per-call sessions; no application-owned model client handle |
| OpenRouter | init_chat_model with model_provider=openrouter; max_tokens=4192, max_retries=0; injected native SDK client | Construct openrouter.OpenRouter with the configured retry policy and owned sync/async HTTP transports; close those transports directly |

OpenRouter zero retries passes retry_config=None to disable SDK defaults. Positive settings use the native integration policy: BackoffStrategy/RetryConfig with initial interval 500 ms, maximum interval 60000 ms, exponent 1.5, maximum elapsed window max_retries * 150000 ms, and connection-error retries enabled. This is the native retry-window interpretation rather than an exact attempt-count guarantee. The outer 120-second agent timeout still applies. See the [native integration policy](https://github.com/langchain-ai/langchain/blob/master/libs/partners/openrouter/langchain_openrouter/chat_models.py). There is no provider wrapper or SDK patch.

build_agent retains partial resources until create_agent succeeds and cleans them itself on failure/cancellation. After success, run_agent owns returned handles and closes them before fallback or saving. Remaining closes are attempted if one fails, while preserving the initiating failure. Cleanup uses public handles; hidden SDK partial construction remains SDK-owned. There is no shared close helper or credential preflight.

## Production function catalog

Functions are ordinary module-level functions; network/database operations and lifespan are async. Inputs and state below are ordinary native objects, dictionaries, or lists. The table covers the server/chat baseline. The account/session extension catalog below and the Information/Zoom documents cover the additional implemented functions; shared SQL is detailed in [database.md](database.md).

| Function | File | Inputs | Modified state/resources | Output and contract |
| --- | --- | --- | --- | --- |
| lifespan | main.py | FastAPI application | Load runners, own pool lifetime, initialize guards | Async lifespan context; missing config/DSN or no active runner fails startup |
| handle_unexpected_error | main.py | Request and call_next | Catch pre-response unexpected failures and reuse the formatter without rethrowing | Downstream response or generic 500; cancellation and existing SSE ownership remain unchanged |
| process_api_http_error | main.py | Request and HTTP/backend exception | Fixed text for HTTPException; original message/traceback for unexpected HTTP errors | Preserve HTTPException status/detail/headers; recognized pool/connection unavailability returns 503; other exceptions return generic 500 JSON |
| load_runners | utils/harness/runners.py | TOML path, defaulting to RUNNERS_CONFIG beside runners.py | Read configuration and environment once | List of validated active dictionaries; no provider construction or provider allowlist |
| order_runners | utils/harness/runners.py | Active runner list | Fresh random draws only | New weighted order containing each active entry once |
| handle_chat | handlers/chat.py | FastAPI request and app resources | Parse/log metadata, claim guard, save HumanMessage, load history, configure response | HTTP preparation error or EventSourceResponse; no manual task creation |
| validate_api_request | utils/common/credential.py | Request only; operation comes from matched route | Generate UUID/time, call parse_request_envelope, validate/refresh session, log safe metadata | Protected user_id/args; creation/login/logout use separate parsing; 400 malformed body, 422 invalid fields, 401 rejected session |
| parse_chat_input | handlers/chat.py | FastAPI request | Await validate_api_request(request), then validate prompt | Async return of user_id/args.prompt dictionary; original nonblank prompt preserved; invalid prompts save no messages |
| lock_user | handlers/chat.py | Guard dictionary, user_id, request_id | Synchronous check-and-set without await | Boolean; reject busy user without queueing |
| release_user | handlers/chat.py | Guard dictionary, user_id, request_id | Remove only matching ownership | Boolean; cannot release another request's guard |
| run_agent | handlers/chat.py | Ordered runners, restored messages, queue, request state, pool | Own candidate execution/resources, final saving, queue production | Text items and one completed/error marker; cancellation propagates |
| sse_frontend | handlers/chat.py | Queue, request state, guards | Drain queue, yield SSE, request cleanup | Async iterator of data/error/done events; no model call or database work |
| save_model_response | handlers/chat.py | Canonical final messages, request state, pool | Repair/select messages, prepare rows before borrowing a connection, save one atomic batch | Completion after connection exit; outside agent timeout and fallback |
| cleanup_request | handlers/chat.py | Request state, guards | Cancel/await unfinished producer, then release matching guard | Cleanup completion or original/cleanup failure; no second agent close |
| build_agent | utils/harness/agent.py | Candidate dictionary, candidate state; caller-supplied prompt/tool options with existing chat defaults | Construct native model/agent and selected tools; own partial resources | Completed agent and owned handles; original failure after partial cleanup |
| build_tools | utils/harness/agent.py | None | Assemble runtime tool registry | List containing get_weather; no client creation or execution |
| restore_history | utils/harness/agent.py | Ordered database rows | None | Native messages_from_dict results; no sorting, trimming, or execution |
| repair_terminal_invalid_calls | utils/harness/agent.py | Completed canonical message list | New list with factual missing terminal error results | Preserve originals; repair last AIMessage invalid-call IDs only; skip ID-less/already-answered/duplicate IDs |
| select_current_messages | utils/harness/agent.py | Repaired messages, current HumanMessage ID | None | Ordered AI/ToolMessage suffix after the unique matching HumanMessage; missing/ambiguous boundary fails |
| get_weather | utils/harness/toolbox.py | lat, lon | Own one HTTP client/request; controlled failure logging | Current Celsius temperature; validation/HTTP/JSON failures propagate |
| check_user | utils/db/users.py | Connection, user_id | Read-only existence query; caller owns lifetime/transaction | Boolean; no authentication or user creation |
| load_user_messages | utils/db/harness_db.py | Connection, user_id | Read Messages directly by user_id; no acquisition or commit | All user chat rows ordered by message_id alone |
| save_messages | utils/db/harness_db.py | Connection, user_id, ordered prepared row dictionaries | Ordered inserts with Jsonb adaptation; no conversion/acquisition/commit | Message IDs; caller owns the atomic batch transaction |
| db_message | utils/harness/agent.py | Native message, record timestamp | Pure serialization/JSON validation | Native type/data envelope plus message metadata; preserve native fields |
| tool_error_description | utils/harness/agent.py | Error ToolMessage content | Pure explanation conversion | Actual nonblank text, JSON text for nonempty structured content, or NULL |

## Feature implementation and dependencies

### Account/session extension catalog

The preceding catalog retains the server/chat baseline. The account/session extension adds these functions; [session.md](session.md) supplies their full contracts.

| Function | File | Contract |
| --- | --- | --- |
| hash_password | utils/common/credential.py | Fresh 16-byte salt; UTF-8 scrypt n=131072, r=8, p=1, dklen=64, maxmem=268435456; six-field encoded hash |
| verify_password | utils/common/credential.py | Recompute from stored settings/salt; compare with hmac.compare_digest |
| insert_user | utils/db/users.py | Caller-owned insert with ON CONFLICT (user_name) DO NOTHING; new ID or null |
| load_user_password | utils/db/users.py | Internal user_id/password_hash row or null |
| load_session | utils/db/sessions.py | Lock by user_id FOR UPDATE; stored ticket/end_time row or null |
| upsert_session | utils/db/sessions.py | Replace ticket and login times on user_id conflict, preserving session_id |
| refresh_session | utils/db/sessions.py | GREATEST expiration update by user_id after locked validation; ticket/start_time unchanged |
| delete_session | utils/db/sessions.py | Deletion by user_id after locked ticket validation; affected count |
| validate_session | utils/common/credential.py | Capture UTC time after matching lock; commit refresh/expiry cleanup before return or controlled 401 |
| handle_create_user | handlers/users.py | Public args validation, offloaded hashing before connection, account transaction; 201 ID or 409 duplicate |
| handle_login_user | handlers/users.py | Public lowercase lookup, release connection before offloaded verification, commit random-ticket hash upsert; 200 user_id/ticket/end_time or 401 |
| handle_logout_user | handlers/users.py | Call parse_request_envelope, validate empty args/header and locked ticket, commit deletion; empty 204 or controlled 401 |

Creation and login call parse_account_args from utils/common/verify.py in their account handlers. They require an args object with whitespace-free string username (at most 30 characters after lowercase) and exact UTF-8 password (8–20 characters without whitespace). Creation also requires string first/last names; empty names remain permitted. Public accepted logs omit verified user ID. Protected calls require the existing integer user_id/args body plus Authorization bearer ticket. Logout uses parse_request_envelope and its own credential transaction, and nonempty args return 422 before deletion. Ordinary calls commit authentication before endpoint validation. Errors do not undo a committed refresh; an already-admitted stream or summary may complete after logout/replacement. No session checks are added during model execution. The stateful Zoom browser callback remains ticket-free; there is no code-only branch.

### Request admission and persistence

POST /chat accepts {"user_id": integer, "args": {"prompt": string}}. user_id must be an actual integer, excluding Boolean; prompt must contain non-whitespace text. Parsing preserves prompt formatting and returns only the documented argument. Frontend provider/model/key/history/system-prompt overrides are not consumed. The shared parser authenticates the bearer ticket against user_id and commits its sliding one-hour refresh before prompt validation. Conversation ownership crosses organization memberships; chat adds no organization authorization.

1. parse_chat_input awaits validate_api_request(request). The parser generates a UUID string on request.state before body parsing, captures arrival time, validates the envelope and bearer session in a short connection, commits its refresh, then logs safe metadata. It returns user_id and original args without a Request insertion. Chat validates the nonblank prompt while preserving its exact value.
2. Claim the user guard with the generated request ID. A busy call returns 409 without saving messages. Build the HumanMessage with that string ID, prepare its row, recheck the user in the write context, and save under user_id. Connection exit commits the initial input.
3. Load that user's messages directly by message_id alone and restore native history, including the saved prompt once. Release the read connection, order runners, and create the request-local queue.
4. Return EventSourceResponse with sse_frontend and the response-owned run_agent sender. SSE begins before provider execution. Final messages use user_id ownership under the same guard; native message IDs select the suffix but never order history.

Invalid JSON/envelopes, unknown users, invalid prompts, and busy calls create no Messages. Later failures preserve previously committed input. No generic request table or permanent API-argument store remains. See [Zoom](zoom.md) for the separate callback and lifespan-owned HTTP client; chat provider construction and cleanup remain unchanged.

### Agent invocation, fallback, and final saving

run_agent stores asyncio.current_task() before its first await. It attempts each ordered candidate at most once, awaiting build_agent before entering that candidate's asyncio.timeout(120). The timeout covers the native v3 stream, all model/tool rounds, and final-output retrieval. It excludes construction, frontend sending, resource cleanup, and database saving; each fallback invocation receives a fresh budget. There is no application model-call counter or graph recursion override.

Inside async with await agent.astream_events(..., version='v3'), iterate stream.messages and each message.text. Queue text with put_nowait. Completed messages, including empty/tool-only messages, count as output. On failure before text, public replayable content events distinguish actual non-text progress from a local message-start notice. Only actual model output fixes the runner; local startup alone does not. Ordinary construction/startup failure may advance to the next candidate only before such output, after resource closure. There is no later failover or application-level same-entry retry. Native SDK retries follow configuration within that invocation.

Read await stream.output() once for canonical final messages. Leave the timeout, close owned resources, and leave the candidate loop before save_model_response. Finalization repairs only missing invalid-call results after the last AIMessage, selects the generated suffix after the unique current HumanMessage, converts the suffix to rows through db_message before acquiring a connection, and saves that ordered batch in one caller-owned connection transaction. It does not execute uncalled tools, rewrite invalid calls, invoke the model again, reconstruct history from chunks, or resave older history.

Only successful final saving queues (completed, None). Candidate exhaustion, post-output failure, cleanup failure, or finalization failure queues a controlled error notice. Saving/serialization failures cannot retry generation. Cancellation propagates without terminal items or partial saves. Tools may have already performed external effects, and committed transactions are not undone.

### Queue and SSE delivery

| Queue item | Meaning | Frontend event |
| --- | --- | --- |
| ('text', delta) | Assistant text delta | Default SSE message with data only |
| ('completed', None) | Final generated-message batch saved | Named done event containing {"error": false}, then end |
| ('error', error_notice) | Controlled fixed explanation and permitted numeric/type metadata | Named error event, then done containing {"error": true}, then end |

Final message lists, clients, responses, and exception objects do not enter the queue. The ephemeral buffer may contain assistant text; it is not a durable worker/job queue. Reasoning, tool calls/results, signatures, and provider metadata are never forwarded to the frontend.

```text
data: Hello

event: done
data: {"error": false}

```

An example controlled failure is:

```text
event: error
data: Provider request failed (HTTP 429).

event: done
data: {"error": true}

```

sse_frontend dispatches queue items inline and performs no database/model work. Its finally invokes cleanup_request. Cleanup cancels/awaits an unfinished producer before matching guard release in an outer finally. Failed construction belongs to build_agent; returned-resource cleanup belongs to run_agent. Preparation failures use the same request cleanup.

EventSourceResponse owns scheduling, framing, heartbeats, disconnect cancellation, and actual network sending after yield. Each function catches errors arising within its own work; handle_chat cannot catch post-return producer/sender failures. Transport failure is not treated as a generator-local exception. Cancellation does not attempt error/done delivery. There is no custom response subclass, detached task, extra coordinator, or TaskGroup around the library lifetime.

Known limitations: no custom disconnect observer before response execution, no protected handoff, queue growth for a slow client, unsaved output loss on process exit, and no cancellation compensation for tool effects. The process-local guard requires one API worker; multi-process deployment requires a separately designed shared guard.

### Tools and fixed prompt

get_weather is a top-level async native tool exposed as getWeather with only lat/lon in its model-visible schema. It rejects nonfinite coordinates and values outside latitude [-90, 90] or longitude [-180, 180]. Each invocation owns an httpx.AsyncClient(timeout=None), sends one Open-Meteo forecast request with current=temperature_2m and temperature_unit=celsius, calls raise_for_status(), parses current.temperature_2m, and rejects NULL temperature. The outer 120-second agent budget bounds tool work. Client closure occurs on every exit.

Native tool dispatch owns argument validation, concurrent execution, and ToolMessage construction. Unknown-tool/invalid-argument results remain native messages; unhandled execution/HTTP/JSON errors propagate to the request-error path. There is one HTTP attempt per requested call, with no retry middleware, geocoding, result envelope, or blocklist. A later model-requested call is a new call. Tools own business writes independently of conversation storage; cancellation offers no rollback guarantee for external effects.

SYSTEM_PROMPT requests concise helpful answers, appropriate tool use, no invented results, and no disclosure of credentials appearing in input/history/tool results. Tool errors should lead to corrected inputs or another tool only when it can obtain the missing information; otherwise the model should briefly explain what could not be obtained. Tool schemas/descriptions remain in native definitions, and the fixed prompt is not copied into stored history. This instruction is not an output-filter guarantee.

### HTTP errors and diagnostics

main.py registers handle_unexpected_error HTTP middleware and the shared process_api_http_error handler. Unexpected pre-response failures return a generic 500 without rethrowing; intentional HTTPException preserves its authored status/detail/headers. Routing remains framework-owned, including 404 and 405 with Allow. Manually parsed malformed JSON returns 400; invalid/out-of-range user IDs, invalid args, and invalid prompts return 422; missing/malformed bearer headers and rejected sessions return 401; busy guards return 409. All frontend parser failures already have a local correlation ID. Requests are never inserted, and rejected/busy calls save no Messages. Post-SSE errors use error/done rather than a replacement HTTP response. No custom RequestValidationError registration is added.

Application error logs retain request_id when known, fixed operation, numeric HTTP status, and exception class. Expected HTTPException logs use fixed explanations without traceback; unexpected HTTP errors use exc_info=error to include the original exception message and traceback once. Numeric statuses come from supported fields rather than parsed text. Request bodies, headers, credentials, clients, and provider routing metadata are not separately added to logs. Other tool/SSE error logs retain the existing fixed-text policy. HTTPException details must be deliberately backend-authored or framework-generated, never raw provider/database messages or validation input dumps. Generic 500 and SSE errors remain controlled. The middleware delegates logging to the existing formatter; it does not log a second time. No sanitizer, additional formatter, or request-context plumbing solely for tool logs is added. Streaming failures after response start remain owned by the producer/sender. The Exception registration is a fallback for errors escaping middleware or during response delivery; Starlette can rethrow them and Granian may log them too. After delivery starts, it cannot replace the stream with JSON. Recognized pool/connection unavailability maps to controlled 503 in the shared formatter.

## Reuse for manual meeting extraction

POST /meetings/summary is implemented separately from chat, as specified in zoom.md. run_summary_agent and summary_submission are implemented in core/utils/harness/summary.py. Reuse order_runners and build_agent's existing provider construction; let build_agent accept the fixed extraction prompt and this native tool list while chat keeps SYSTEM_PROMPT and build_tools. No new provider layer or dependency is introduced.

Do not call handlers.chat.run_agent for extraction: it owns SSE, saved Messages, and chat-specific terminal handling. The runner input is the full stored Zoom summary, meeting ID, backend-derived local meeting_date as YYYY-MM-DD, and roster IDs/names. The extraction handler validates required args.timezone and converts the stored actual start with zoneinfo.ZoneInfo before calling the runner. Neither the runner nor the model converts timezones. The revised fixed prompt uses broad topics and grouped project outcomes, with concrete actions in to_dos; incidental chat is excluded. These input/prompt revisions are implemented. It owns returned client cleanup and reuses allowed startup fallback before progress, without switching after model/tool output. It uses the existing invocation budget. A native tool error, malformed tool call, or later model failure fails extraction even if a temporary submission file exists; chat's corrective tool-error behavior is not the extraction success rule.

summary_submission writes TMP_DATA_DIRECTORY/summary/{submitted_meeting_id}.json, resolving relative settings under core/, and has no special repeat handling. The HTTP handler validates the requested meeting-ID file afterward and owns database/file/status processing. Source retrieval and summary generation share meeting_guards; neither acquires chat_guards. There is no request-specific temporary folder or initial stale-file cleanup. shield_operation keeps started filesystem writes running to completion before cancellation releases the guard. The approved limitations and cleanup scope are in zoom_description.md. Do not log source content, prompts, rosters, submission arguments/results, or provider responses.

## Excluded designs

- Decided to not add extraction history, chat Messages, weather tools, or frontend SSE to the summary runner. Separate implemented Zoom ingestion and approved manual new-task extraction are governed by zoom.md; RAG, task matching, durable jobs, and workers remain outside this extension.
- Busy-user queues, multi-process shared guards in this milestone, database status fields as guards, and background generation independent of response lifetime.
- Bundled Gemini/local fallback entries, provider allowlists, fixed token budgets or zero-only retry settings, custom endpoints, frontend routing/credentials, raw HTTP model forwarding, provider wrapper classes, persistent health tracking, credential preflight, application-level same-candidate retries, and switching after any model output.
- Shared agents/tool clients, custom provider history conversion, token counting, history trimming/condensation, checkpointers, structured-output layers, custom model/tool middleware, and additional model-call/graph-step limits.
- Per-chunk/model/tool deadlines, inactivity timers, pauses/resets of the total invocation timeout, timeout transfer across tasks, and token-limit continuation/stop-reason handling.
- Bounded frontend queues that block agent progress, custom stream observers, response subclasses, extra TaskGroups/coordinators, detached producer tasks, startup waiters, event-conversion wrappers, and separate streaming utility modules.
- Tool retries, custom success/error envelopes, per-attempt histories, operation IDs, sequential tool execution for storage ordering, uncalled-tool execution, and conversation/tool transaction coupling.
- Stream-chunk history reconstruction, intermediate-state subscriptions, per-message/partial/interrupted saves, pending rows, cancellation-time persistence, save shields/deadlines/retries, commit classification/readback, and compensating deletion.
- Repair of every historical AIMessage, fabricated tool-call IDs, rewriting invalid calls, duplicate tool results, or a second model invocation after final repair.
- Reasoning/tool/metadata frontend delivery, JSON wrappers around text deltas, raw HTTP/provider error dumps, terminal events after cancellation, and success before final saving.
- Extra identity/history/store/re-export modules beyond the agreed utils layout, circular imports, database-to-handler imports, shared close helpers, SQL duplicated in handlers, import-time I/O, and database setup during server startup.
- Credential scanning/redaction of stored content, separate output filters, extra logging helpers, and raw tool/SSE exception logging. The approved unexpected-HTTP-error middleware and traceback logging are explicit exceptions.
- Decided to not replace chat's prompt/tool defaults or reuse its SSE/Message-persistence runner for standalone summary extraction.
