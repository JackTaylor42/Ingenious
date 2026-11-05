# Minimal agent harness system design

## Purpose and scope

This document records the agreed runtime design and ruled-out system approaches for the first local LangChain agent harness. It contains no implementation code. Tables, attributes, database outcomes, and stored message/result contracts are defined in [the database schema](../db/description.md).

Run locally first, with a later move to an AWS server. The harness accepts a prompt, loads the user's full chat history, invokes an LLM, executes requested tools, and streams assistant text. Transcript ingestion, task tracking, embeddings, and RAG are excluded.

Execution is attached to the HTTP request. There is one conversation per user across organization memberships. The backend selects a configured LLM runner and supplies its credentials. These prototype decisions do not replace the larger meeting-to-task backend specification.

## Request contract and provider selection

The user-approved local chat prototype exceptions in [AGENTS.md](../../AGENTS.md) explicitly authorize this milestone’s SSE, manual database setup, user-owned chat, and revised task schema. They do not replace the broader meeting-assistant requirements outside this milestone.

Frontend-facing APIs use one request envelope containing integer user_id and an args object. The chat API takes its nonblank plain-text prompt from args.prompt. The bracketed user_id in the request examples denotes one integer value, not an array. Provider, model, apiKey, and apiKeyId are not part of this contract and cannot override backend routing. Trust the supplied user_id for this prototype, but check that the user exists. Caller authentication is deferred.

The general body is {"user_id": 1, "args": {}}. A chat body is {"user_id": 1, "args": {"prompt": "Summarize my tasks"}}. Each handler validates its own args; chat requires prompt even though other API contracts may use an empty args object.

After each handler successfully parses its documented input and validates the existing user, record one Requests row containing the generated request_id, user_id, request_api_name, request_args, and request_ts before performing that API's action. The handler supplies request_api_name; POST /chat records chat. request_args is the parsed args object; chat records its original prompt. Do not copy arbitrary unparsed body fields, routing credentials, or headers into it. This convention applies to frontend-facing handlers; it does not add new endpoints or request-recording middleware.

Use the newest stable package releases compatible with the required Python and LangChain behavior, as AGENTS.md requires. Use an older release only for a demonstrated incompatibility and document why; do not choose older versions merely because the plan was written earlier.

Load the backend runner configuration from TOML during application startup. Each flat entry supplies LangChain model_provider/model fields and the native constructor options needed for that provider, plus an API-key environment-variable name and selection weight. Routing fields stay outside the constructor arguments; key values are resolved only in backend memory. The file contains no actual keys. Entries whose key variable is missing or empty are inactive; fail application startup when no active runners remain. Configuration changes require a restart. The supported hosted providers are Cerebras, Groq, Mistral, NVIDIA, and OpenRouter; Gemini has been removed. The user has supplied eleven initial runner entries across Cerebras, Groq, Mistral, NVIDIA, and OpenRouter; their exact model IDs, weights, and key-variable names are recorded in [server and chat implementation](../server&chat_implementation/server_chat.md). Gemini is not supported. Actual key values will be provisioned later. The tutorial’s optional local runner remains excluded by the earlier no-local-fallback decision. Additional providers require a separate native-integration compatibility check.

Use the tutorial's weighted random ordering for each API call, not strict cyclic rotation. Generate one order over the active entries, then try each entry at most once until an agent produces actual model output. Larger weights make earlier selection more likely; weights need not sum to one. There is no local fallback or second pass through exhausted runners. The routing pattern comes from the tutorial's [runner selector](https://reactive.eecs.umich.edu/asns/llmprompt-py#runnerspy); its raw HTTP forwarding and server stack are not adopted.

Build a fresh request-scoped LangChain agent from each attempted entry using the provider's native integration and standard endpoint. Do not share agent history or execution state across requests. Each successfully built agent gets a fresh 120-second execution budget when invoked. Once the first actual model output arrives, retain that runner and agent for all remaining model/tool rounds. Later provider failures do not reroute the request. Failed startup attempts create no additional conversation records or execute tools.

Candidate construction also creates its tool definitions, without executing them or opening tool HTTP clients. Each tool owns any HTTP requests and client lifetime inside its own invocation. Do not open a shared tool HTTP client at application startup or pass one through the handler or agent constructor. This rule applies to all tools; native model-client ownership remains part of candidate construction.

The frontend does not supply baseUrl and there is no URL lookup table. Custom endpoints, raw OpenAI-compatible HTTP forwarding, health tracking, circuit breakers, and dynamic runner administration are outside this milestone. The same provider may have several configured model entries; each is a separate candidate.

The backend supplies the fixed system prompt and full saved history. The frontend does not supply systemPrompt or replacement history. Ordinary preferences may appear in args.prompt. Reject empty or whitespace-only prompts during parsing with a pre-stream error and save no Requests or Messages rows. Preserve valid prompt formatting. The request_id and request_api_name are assigned by the backend rather than supplied in the envelope.

## Credentials and request concurrency

Read the existing PostgreSQL connection settings from backend environment variable DATABASE_DSN. A local database still uses a PostgreSQL connection through a local socket or host; this value is not a directory. Do not log its contents or embed credentials in code.

Resolve runner keys from backend environment variables during startup and pass the selected key explicitly to its model instance. Do not mutate environment variables while routing requests. Do not store keys in TOML, database rows, logs, responses, or deliberately constructed message metadata. The frontend neither supplies nor receives backend keys. The coding agent may load core/.env through source.sh or start.sh for authorized backend commands and tests. It must not inspect, search, diff, or display credential-file contents or resolved secret values, print credential-bearing environment values, or enable shell tracing while loading credentials. The application consumes the resulting environment at runtime. No APIKeys table or credential-management endpoint is added.

Validate local runner configuration without a separate provider authentication preflight. A configured key can still be rejected during startup; that candidate fails and the next entry is tried. Missing or malformed configuration fails application startup instead of being treated as frontend input error.

One user may have only one active chat request. After recording the request, claim the in-memory guard using user_id as its key and the returned request_id as its owner. Reject another active chat request for that user; allow different users concurrently. A busy-user rejection retains its Requests row but creates no human message. Release a guard only when its stored request_id matches the request being cleaned up. A shared guard is required if later deployment uses multiple API processes or servers. Database message outcomes do not replace this guard, and recording other APIs does not automatically give them the chat-specific guard.

Execution is request-attached. Use the streaming response library's default disconnect cancellation, with ordinary resource cleanup and guard release. Tools and final saving are not protected from request cancellation. No independent background generation continues. Before the streaming response starts, there is no custom disconnect monitoring; input saving and startup work may continue after the frontend has disconnected.

## Acceptance and first-model startup

Capture request_ts at handler entry, parse user_id and args.prompt, and check user existence. Save Requests first and retain request_id. Then claim the user's guard, create HumanMessage from args.prompt with str(request_id) as its message ID, and save it separately. Do not insert an assistant placeholder or generate a request UUID. Equal prompt text does not deduplicate calls. Failed request recording stops before guard acquisition; later failures keep committed input.

Use one message-saving operation for the initial HumanMessage and final ordered AI/ToolMessage list. Convert all supplied messages before borrowing a database connection, then save them in one transaction per call. Initial and final saves remain separate; the final list is atomic.

After saving HumanMessage, load and restore chat history once, including that message, and order runners once. Ignore request-only records and records for other APIs. Do not append the prompt again. Keep the guard through preparation, runner attempts, streaming, and final saving.

Open frontend SSE after this preparation, without waiting for a provider connection, message, or text delta. The response library starts agent execution and frontend delivery as sibling activities. The producer writes text, a saved-completion marker, or a final error into one in-memory buffer; the sender reads those items and delivers frontend SSE. After successful generation, the producer prepares and saves the final conversation before signaling completion. The sender performs no database saving. The sender does not start the agent.

Agent construction or invocation failure before any actual model output may advance to the next configured runner after cleanup. Each successfully built agent receives a fresh 120 seconds when invoked. First actual model output, including reasoning or tool-call content, fixes the runner; a completed empty response also counts. A local message-start notice alone does not. After this point, failures end the request without fallback, even if no frontend text was sent. Detect this boundary during normal iteration/error handling rather than through a separate startup-wait operation. Errors can occur after connection or in later model rounds; do not assume all provider errors are immediate.

Keep broad construction/startup error handling without provider exception lists. A LangChain error before output can also advance routing; this is an accepted prototype limitation. Never retry a configured entry twice or carry failed output into a later attempt. History, serialization, database, cleanup, and external cancellation failures do not trigger provider fallback.

Malformed JSON, including an empty or undecodable body, returns ordinary HTTP 400. Valid JSON with invalid chat fields or envelope shape returns HTTP 422, and unknown users HTTP 404, with no rows in any of these cases. A busy chat returns HTTP 409 after recording its Request, without a human message. Other preparation failures return ordinary HTTP errors. After SSE begins, exhausted runners and agent failures are delivered as SSE error followed by done with an error outcome; do not return an ordinary HTTP 503. Previously committed input remains and unsaved generated messages are discarded.

Use Python's standard logging directly in existing error paths. Permit only request_id when known, a fixed operation label, the numeric HTTP status when available, the exception class name, and a fixed code-authored explanation. Omit unknown fields rather than guessing or parsing exception text. Do not log runner/provider/model identifiers, raw exception text, response bodies, headers, client objects, keys, prompts, or conversation content. Do not use traceback logging that includes exception text. Frontend HTTP/SSE errors likewise use fixed explanations and an optional numeric status; validation replies contain no submitted-input dump. No scanner, redaction system, logging helper, middleware, or provider exception inventory is added. Native conversation storage is unchanged.

## LangChain messages and frontend streaming

Conversation order follows saved message_id values across the user’s chat requests, not request allocation order. All HumanMessage and generated-message inserts happen while that user’s guard is held. A delayed earlier Request can therefore run after a later Request without its prompt being placed before the later turn. Request recording remains before guard acquisition; no new ordering column or global lock is introduced. The current HumanMessage is the final stored message in the restored input; selecting its generated suffix cannot include an already stored later turn.

Messages is the single canonical conversation table. It replaces Replies and ToolCalls. Requests records generic API identity, owner, API name, parsed arguments, and arrival time. For chat, the prompt is intentionally present both in request_args as the API input and in the HumanMessage as conversation content; history reconstruction uses Messages. Assistant text/non-text content, tool requests, tool results, and available message metadata remain only in the LangChain message representation, without former payload copies.

message_type is LangChain's serialized type, such as human, ai, or tool. message_data is the complete message_to_dict representation, including its outer type and data body. Restore it with messages_from_dict without rewriting native message fields. Read all of the user's saved chat messages by integer message_id alone, after filtering through their chat Requests. Timestamps remain metadata, not ordering keys. The backend-generated request_id also identifies guard ownership and the current HumanMessage boundary; there is no request_uuid.

Use LangChain's live model-message output as the only source of frontend assistant content. Forward only text content blocks. Do not forward thinking/reasoning blocks, signatures, tool-call argument chunks, ToolMessage result content, raw metadata, or other non-text blocks.

During frontend streaming, read the agent through its native message/text iterators in one request-owned asynchronous activity and deliver buffered text in another. Keep the output buffer independent of a slow frontend so agent execution can finish or be cancelled within its deadline. Incoming chunks do not reset or pause the 120-second execution budget. The response library owns both activities for the response lifetime; they use ordinary cancellation and cleanup. Appending text to the buffer alone does not send it to the frontend. Draining buffered frontend text and saving the completed conversation are outside the agent-execution deadline.

After the entire agent run finishes successfully, obtain its final conversation from the same run's final output. Do not repeatedly copy intermediate state snapshots or reconstruct stored messages from text chunks. LangChain maintains the live conversation internally. Preserve structured content and available metadata in the final messages even when the frontend receives only text.

The final conversation contains one ai message per model invocation, including tool-only responses, rather than one message per text chunk. Select only generated messages belonging to the current request and save them in one final transaction in LangChain's conversation order. Discard generated messages on failure or cancellation before that save; retain no partial-response or interruption batch. Reaching the output-token allowance alone is not an error.

LangChain automatically adds ToolMessages returned by its native tool execution to the live state before the next model call. Do not append them a second time. There are no reserved message rows or per-message updates during execution.

Retrieve all of the user's saved history, including tool errors from completed runs. Do not silently trim or summarize it or perform local context-size counting. Let the provider validate the submitted history with the 4,192-token output allowance. A rejection follows the pre-stream or post-stream error path according to when frontend SSE began. Context condensation is deferred.

The router may select a different provider/model on the user's next API call. Pass restored LangChain messages unchanged to each candidate and rely on native conversion. A history rejection before initial output can exhaust a candidate and advance routing; rejection after the runner is fixed uses ordinary error handling. Do not add history conversion, provider-specific conversation splits, or content rewriting. Required native reasoning blocks and signatures remain unchanged. Cross-provider history incompatibility remains an accepted limitation of automatic routing.

## Tool execution and recovery

The initial test-only tool is getWeather through Open-Meteo. It accepts finite lat and lon within their valid geographic ranges and returns current temperature in Celsius. Invalid coordinates, unsuccessful HTTP responses, malformed weather data, or a missing/null temperature raise failures through native tool execution; they are not returned as successful weather results. Keep it simple: no city lookup, geocoding, or location-disambiguation workflow. It is excluded from actual deployment. Look up tools by name through the runtime registry; no Tools table is used.

Supply tool definitions through create_agent's tools argument. LangChain derives a tool's name and description from its definition and its input schema from the declared argument types/schema, then sends the definitions through the selected model integration's native tool-calling interface. A function docstring can provide the description. Do not duplicate the full getWeather description or argument schema in the system prompt; that prompt holds general assistant behavior and shared recovery policy. Models receive tool descriptions alongside the conversation through the API's tool definitions.

Execute each model-requested tool call once through LangChain's native tool execution. The MVP has no tool retry middleware, retry delay, exhausted-operation tracking, or repeated-call blocker. A later model-requested call is a new call even when its name and arguments match an earlier one. There is no application-imposed model-call count; all model rounds and tool execution share the remaining 120-second budget. Do not collect attempt history or add a custom result envelope. Cancellation propagates. There is no separate tool-attempt timeout.

Tools requested in the same completed assistant message execute concurrently through the SDK. On normal completion, collect their ToolMessages before the next model invocation. Preserve the SDK's ordinary error behavior: an error returned as a ToolMessage stays in the conversation, while an unhandled execution exception ends the run through the existing request-error path. Do not add a wrapper to convert every execution exception into a ToolMessage or promise sibling completion after a propagated failure. In particular, an ordinary weather HTTP or runtime-validation exception ends the run without retry.

Keep tool interactions in LangChain's live conversation until the entire run completes. Do not save assistant messages before tools or reserve tool-result rows. Preserve original tool-call IDs in each ToolMessage; the database's integer message_id is not its provider correlation ID. The final conversation, not tool completion time, determines insertion order.

Retain SDK-generated error ToolMessages unchanged. When the model receives such a result, the fixed prompt instructs it to correct the request, use another suitable tool, or explain the missing information without inventing a result. This does not catch exceptions that already terminated the run.

Store actual framework ToolMessages unchanged through LangChain serialization. Map their final status to Messages.error. Derive err_msg from actual error content; it may be null when no explanation is supplied. Normal human and AI messages have error false and err_msg null. There is no pending outcome or additional shape/type-consistency validation beyond normal serialization and database JSON validity.

After normal completion, inspect only the last AI message for malformed/truncated tool calls that have an ID but no following matching result. Add a factual error ToolMessage for each unanswered invalid call before final saving. Do not invent IDs, execute malformed calls, rewrite arguments, repair earlier messages again, or invoke the model to explain the repair. This is final-history preparation, not custom runtime middleware. Native framework repair handles earlier invalid calls when a later model invocation occurs; it is not a guarantee covering every reused tool-call ID.

## Request cancellation and cleanup

Use ordinary EventSourceResponse disconnect handling while SSE is running. Remove custom startup disconnect monitoring, receive/send observers, disconnect flags, and protected continuation of tools or final saving. Keep model execution within the request's lifetime and propagate cancellation instead of treating it as an ordinary provider/tool failure.

Ordinary resource contexts and finally cleanup close the agent/model resources and release the user's guard on success, failure, or cancellation. A cleanup failure must not skip remaining cleanup or guard release; preserve the original failure when one already exists. There is no cancellation-time conversation save or persistence cleanup deadline.

Agent construction owns its partial resources until every construction step succeeds. If tool-definition, model-client, or agent construction fails, close any previously created resources inside that construction operation and re-raise the original error. Do not return partial objects or make the caller clean up failed construction. The caller owns teardown only after construction returns successfully.

Known limitations: a frontend disconnect before SSE starts may not stop startup work or acceptance saving promptly. Cancellation may interrupt a tool after an external effect has occurred, and stopping local execution does not guarantee the provider immediately stops its remote work. A final database transaction may already have committed when cancellation is observed. Keep completed saves; do not add recovery, compensation, or commit-outcome classification.

## Completion and persistence boundaries

The frontend receives assistant text, errors, and terminal done for a delivered success or error outcome. Tool activity remains internal. A disconnected client cannot receive done.

Record Request first after parsing and existing-user validation. For chat, claim the guard with request_id, then save HumanMessage before history loading and provider execution. These are separate transactions so parsed requests remain recorded even when the chat action is rejected or fails. On successful completion of the entire agent run, obtain final output once, perform terminal invalid-call repair, select the current request's generated messages, and save that ordered batch in one transaction before reporting success. The producer owns this finalization outside the agent-execution timeout and provider-fallback handling. Only after the save returns successfully does it signal completion; the final message list stays inside the producer rather than passing through the frontend buffer. Finalization writes message_data, error, and err_msg consistently. Database-generated integer IDs preserve the chosen insertion order; gaps are allowed.

A run failure before final saving discards unsaved generated messages and leaves accepted input intact. Final saving is an ordinary cancellable transaction: completed saves remain, while a cancelled uncommitted transaction uses normal database cleanup. Do not delete accepted input, retry the save, or rerun tools after a database failure.

A tool failure returned to the LLM does not necessarily end the overall request. The model may recover or explain it within the remaining execution time. Its tool-result message still records the tool error if the run finishes and is saved.

## Agreed execution limits

| Limit | Agreed value |
| --- | --- |
| Agent execution deadline | 120 seconds per agent invocation, from starting the returned agent through all its model/tool rounds and final output. Chunks do not reset it; a fallback agent gets a fresh budget. |
| Application-imposed model-call limit | None; do not install a custom counter or ModelCallLimitMiddleware. |
| Maximum output-token allowance per model invocation | 4,192 tokens. |
| Tool executions per model-requested call | One, with no automatic tool retry. |
| Tools requested in one assistant response | Concurrent SDK execution. |
| Graph-step safeguard | Use the SDK default; no application-specific graph-step override. |

Start the agent deadline after build_agent returns successfully, immediately before invoking that agent. It covers active stream consumption and tool execution until the same run's final output is obtained. It excludes agent construction, request parsing, database work, frontend delivery, and final message preparation/saving. No per-model or per-chunk inactivity timer remains. Deadline expiry cancels the active agent/tool work; ordinary resource cleanup still runs. The SDK's default recursion safeguard remains, so removing the application model-call limit does not disable native framework safeguards.

Keep the configured output-token allowance, but implement no special handling when generation reaches it. Forward the returned assistant content through the agreed frontend stream and persist the captured response normally. This does not disable ordinary tool execution or the safeguards for invalid tool requests; those are separate from detecting token-limit truncation.

Startup routing may attempt the next configured runner before any model output. After a runner is fixed, provider failure ends the request without model retry or fallback. Disable provider-client retries and omit model-retry middleware. Deadline expiry ends that agent invocation. Before initial output, routing may invoke the next built agent with its own two minutes; after selection, expiry ends the request. No custom model-call counter, inactivity middleware, or per-chunk timer is used.

When agent execution fails after frontend streaming begins, send a fixed explanation such as "Provider request failed" with its numeric HTTP status when available, followed by done with an error outcome, then terminate the request. The notice is separate from provider-generated content and is not saved as invented assistant output. Do not deliberately include credentials or traceback/configuration dumps. Cancellation propagates without attempting terminal delivery.

If all candidates fail before initial output, including invocation timeouts, send an SSE error and done with error true; retain saved input. After SSE starts, report the selected invocation’s deadline expiry through an SSE error followed by done with error true when delivery is possible. Keep saved input and discard unsaved generated messages. Do not switch runners after selection; tool execution has no automatic retry.

## Deferred work and document boundaries

core/ is the backend root, with pyproject.toml, main.py, and handlers/ at that level. harness/ contains runners.toml, runners.py, agent.py, and toolbox.py as chat-support files. agent.py contains history restoration, repair, selection, and tool assembly; toolbox.py contains tool definitions only. Database functions live in db/common.py and db/harness_db.py. This plan creates no runtime files.

A shared active-request guard is deferred until deployment actually uses multiple API processes or servers. Exact SDK calls, function catalogs, resource bindings, and fixed prompt text belong to [server and chat implementation](../server&chat_implementation/server_chat.md); this document defines behavior without implementation code.

Requests stores request_id, user_id, request_api_name, request_args, and request_ts. Do not store backend provider/model routing labels or API keys there, or add a runner-selection table. Preserve native message metadata without introducing additional routing columns.

The database plan includes Meetings, Tasks, and Tasks_history alongside Requests, Messages, Users, Organizations, and Belongs. These tables add no meeting/task runtime work to this harness milestone. Its integer user IDs are used by the request contract. The database documents record the same generic API-request save, separate chat HumanMessage save, final generated batch, integer history ordering, and actual framework ToolMessages. This update creates no code, migrations, tools, or running services.

## Choices not used, and why

| Alternative | Decision and reasoning |
| --- | --- |
| Independent background generation after disconnect | Use request-attached execution and ordinary response cancellation; do not protect tools or saving to continue afterward. |
| Tool activity in frontend SSE | The frontend receives text, errors, and the terminal done indicator; tool activity remains internal. |
| Separate provider authentication preflight | Record Request and save the chat HumanMessage before history loading, then use each candidate's actual first model call. Failed startup attempts create no additional request rows. |
| Automatic context condensation in this milestone | Return an error when full history does not fit; condensation comes later. |
| Local context-size checking | Submit the full history and let the provider enforce its context limit. Avoid a local model-specific token-counting workflow. |
| Tool retry middleware and exhausted-call blocking | Omitted for the MVP. Execute each requested call once through the SDK, with no retry counters or blocklist. |
| Retrying the same model call or switching runners after initial output | Only advance through the candidate order during startup. After selection, failures terminate the request; normal agent calls after tool results still proceed on the selected runner. |
| Frontend-selected provider/model/API key | Removed. The frontend sends user_id and args; chat uses args.prompt. Backend TOML and environment variables configure native LangChain agents. |
| Strict cyclic rotation or always-last local fallback | Use a weighted random candidate order per API call, with no local runner or fallback after all entries fail. |
| Output-limit detection and provider stop-reason normalization | Not used. Reaching the output-token allowance does not mark a reply as an error or trigger a warning or continuation call. Preserve available raw metadata without interpreting it for this purpose. |
| A shared timeout across runners, separate model/chunk/tool deadlines, or model-call counters | Use one 120-second budget per agent invocation, including tools. Database saving and frontend delivery are outside it; native SDK errors/safeguards still apply. |
| Retry delays, exponential backoff, or jitter for tools | No automatic tool retry is used. |
| Sequential execution of separate tools in one assistant response | Use the SDK's concurrent asynchronous tool execution. |
| Opening SSE before input saving/history preparation | Preparation failures use ordinary HTTP errors. Open SSE after preparation and before agent construction/invocation; provider failures then use SSE. |
| City-name input and geocoding for getWeather | Accept lat and lon directly. The weather tool is test-only and returns Celsius. |
| Frontend-supplied system prompt or replacement history | The backend controls the fixed prompt and loads the user's saved history. |
| Sending all content blocks to the frontend | Stream only assistant text, errors, and done; keep reasoning, tools, and metadata internal. |
| Custom disconnect detection and cancellation-time persistence | Rely on response-library cancellation and ordinary cleanup; no interruption rows, protected final-save phase, or cleanup-save deadline. |
| Repeated application copies of intermediate conversation snapshots | Read the same agent run's final output once after successful completion. |
| Duplicating each tool's full description and schema in the system prompt | Send tool definitions through LangChain's tools interface; keep the system prompt for general behavior and shared recovery rules. |
| Custom cross-provider history conversion, compatibility checks, or content rewriting | Rely on LangChain's built-in conversion and ordinary error handling. |
| Waiting for first output before opening frontend SSE | Open SSE after input/history preparation and let agent errors drive fallback within the producer. |
| A sender function that starts agent execution | Configure the producer and sender together in the handler; the response library runs them concurrently. |
| A separate consumer, buffer reader, startup waiter, text extractor, or SSE formatting helper | Use two streaming functions and native message/text iterators; queue operations and event construction stay inline. |
| Catching asynchronous producer/sender failures only in the HTTP handler | Those functions run after the handler returns and catch their own errors; the queue carries producer failures to the sender. |
| A custom TaskGroup, detached producer task, or response subclass for SSE coordination | Use the response library's producer hook and normal disconnect cancellation. |
| Treating buffered text as already delivered SSE | A separate sender drains the buffer while the agent runs. |
| Returning HTTP 503 after runner exhaustion once SSE is open | Deliver SSE error and done instead; the established HTTP status cannot be replaced. |
| Retrying every failure or using only frontend text to decide fallback | Only pre-output failures can reroute; non-text model output fixes the runner too. |
| Saving agent history in the frontend sender or carrying final messages through its buffer | The agent producer repairs/selects/saves final messages, then queues a completion marker. The sender only delivers text, error, and done events. |
| Keeping database-write conversion inside agent.py | db_message and tool_error_description live with message saving in harness_db.py; database functions do not import agent/tool definitions. |
| Raw diagnostic messages or runner identifiers in logs | Log only known request ID, operation, numeric HTTP status, error class, and a fixed explanation. HTTP/SSE replies also use controlled explanations; add no redaction layer. |
| Ordering a conversation by API request allocation | Keep Request recording before the user guard, but read the user’s saved messages by message_id alone so guard admission and message order agree. |
| Gemini support and design-time dependency freeze | Removed. Keep the five selected providers and use the newest compatible package releases; native constructor details and the existing TOML belong to [server and chat implementation](../server&chat_implementation/server_chat.md). |
