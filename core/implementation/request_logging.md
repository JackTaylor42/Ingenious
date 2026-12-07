# Request parsing and logging implementation

## Scope and authority

Implementation status: logging-only parsing and direct user-owned Messages are already implemented. Historical conversion instructions below describe the original transition; current prototype setup reconstructs the database directly from create.sql. The implemented manual Zoom endpoints reuse this completed foundation.

Permanent API request storage has been removed. validate_api_request in utils/common/credential.py replaces the former request parser and parses frontend requests, authenticates protected callers other than logout through their bearer sessions, and logs safe request metadata. Keep conversation messages as permanent user-owned history. The active manual Zoom APIs use this same frontend parser. The separate signature-first Zoom webhook parser is retained only in the deprecated webhook design.

This user-approved design supersedes the Request table, Request-before-guard ordering, database-generated request IDs, and original-args audit requirements in [database.md](database.md), [server_chat.md](server_chat.md), [information.md](information.md), [information_description.md](information_description.md), and the project instructions. It also supersedes the earlier Zoom-only empty-args audit exception. Other chat, organization, meeting, task, and Zoom connection decisions remain in effect.

The parser/message changes below are implemented. This document update does not alter runtime code or reconstruct a database. The implemented manual Zoom APIs reuse this foundation; the account/session extension adds authentication without restoring request persistence.

## Folder and function ownership

| File | Responsibility |
| --- | --- |
| core/utils/common/credential.py | validate_api_request generates correlation metadata, parses protected envelopes other than logout, authenticates callers, and logs safe metadata without a Request insertion |
| core/utils/common/verify.py | parse_account_args, parse_request_envelope, validate_id, and validate_login_fields; no authentication or session mutation |
| core/utils/db/users.py | Retain check_user and direct user deletion; message deletion follows the new direct foreign key |
| core/utils/db/harness_db.py | Read messages directly by user_id; save_messages accepts user_id instead of request_id |
| core/utils/db/common.py | Removed along with save_request; no current runtime module or audit writer remains |
| core/handlers/chat.py | Reuse the parser's generated request ID for guard ownership and native HumanMessage identity; use user_id for all message writes |
| core/handlers/organizations.py, members.py, meetings.py, tasks.py, users.py | Rename parser imports/calls; retain existing action transactions and permissions; account deletion uses organization locks without a chat guard |
| core/main.py | Retain shared error formatting and request_id metadata; no request database writer, request logging middleware, or completion logger |
| core/db/create.sql | Remove requests; replace Messages.request_id with user_id and the matching direct-user index |
| core/implementation/zoom.md | Apply logging-only parsing to all active frontend Zoom APIs; retain the distinct callback and deprecated webhook reference |
| core/API usage.md, core/README.md | Document implemented authentication, metadata-only requests, and direct ownership/cascade deletion |
| core/test/ | Update existing parser, message ownership, chat guard, account deletion, SQL, and integration expectations during implementation |

Keep ordinary module functions and native dictionaries. Add no dependency, middleware layer, logging wrapper, request store, event table, or migration runner. Existing historical comments stay under the project's comment policy when matching code is removed; active prose and function contracts must reflect the new design.

## Database schema and ownership

Delete the requests table definition and requests_user_request_idx. There is no replacement request table, request outcome table, or durable API argument store.

### messages

Replace request_id with the direct owner user_id. Preserve all other columns and constraints.

| Column | Type | Constraint or default |
| --- | --- | --- |
| message_id | integer | Existing identity primary key |
| user_id | integer | References users.user_id ON DELETE CASCADE; NOT NULL |
| message_type | text | Existing human/ai/tool check |
| message_data | jsonb | Complete native message envelope |
| message_ts | timestamptz | Existing explicit record timestamp |
| error | boolean | Existing explicit outcome |
| err_msg | text, nullable | Existing CHECK (error OR err_msg IS NULL) |

Replace messages_request_message_idx with messages_user_message_idx on (user_id, message_id). Do not store a separate request_id column, API name, request timestamp, or admission-order field on Messages. Native HumanMessage.id remains part of message_data; it identifies the current input for existing message-suffix selection without acting as a database ownership key.

The seven existing non-Request tables remain; Credentials and Sessions bring the schema to nine tables. Deleting a user directly cascades their messages, credentials, and session. Organization deletion still preserves user-owned chat. No organization partition is added to conversation ownership.

Only chat saves Messages. Information APIs, Zoom connection, callbacks, and future webhooks create no conversation messages. load_user_messages selects WHERE user_id = %s ORDER BY message_id ASC with no Requests join or API-name predicate. All rows in this table are canonical conversation messages, not request logs.

## Request identity and logging

Create str(uuid.uuid4()) at frontend parser entry, before reading JSON or checking the database. Set request.state.request_id immediately and capture request_ts with datetime.now(UTC). These are request-local metadata, not SQL identities. Never accept a frontend request ID as guard ownership. IDs are opaque strings; numeric database request IDs and UUID database primary keys are not introduced.

Use that same ID in existing error, tool, and SSE diagnostics when available. The accepted-request log uses operation equal to the fixed backend-supplied API name, request_id, verified user_id, and request_ts. Emit it at INFO after envelope parsing and committed session authentication, before endpoint-specific validation. Public users/create and users/login log correlation ID, fixed operation, and arrival time after their credential-field checks, without a verified user ID; they require no ticket. Logout requires empty args before validation can delete its session and logs acceptance only after a valid, unexpired logout commits. Do not report a success status here: parsing cannot know the action's final result. Existing error handling supplies the numeric failure status and exception class. Successful response logging and timing instrumentation are outside this change.

Malformed or rejected common requests still have a generated request_id on request.state, allowing the existing error formatter to log them even though no accepted-request log was emitted. Do not log a submitted user_id as verified until validate_session succeeds and its transaction commits. Errors remain controlled and cancellation propagates. A failure or cancellation during logging/parsing does not start the handler action.

Request metadata excludes args, body, prompt, authorization code, OAuth state, headers, query string, client secret, access/refresh tokens, provider response, and exception objects. Do not serialize args into logs as a substitute for removing request_args from the database. Use fixed operation names rather than a raw URL. Retain the existing unexpected-HTTP-error exception/traceback rule, with Zoom errors translated to controlled exceptions before reaching it.

Logging uses the standard application logging configuration and deployment log destination. The accepted-request logger enables INFO events; no log file format, retention schedule, analytics reader, or durable replay capability is added here. Logs can themselves be retained on disk or by deployment tooling; this decision removes database request history, not all possible persistence of diagnostics.

## Parser catalog

### validate_api_request — core/utils/common/credential.py

Parse the common frontend request and log safe metadata before the action.

- **Inputs:** request: FastAPI Request only. The matched route supplies the operation name for logging.
- **Modifies:** Generate request ID and UTC timestamp, validate the object body and user_id/args fields, require a Bearer header, and commit validate_session before endpoint processing. Log the matched backend route and safe metadata as message text. Creation/login use parse_account_args and logout uses parse_request_envelope from utils/common/verify.py; no public or logout branch remains in the shared parser.
- **Output:** user_id and original args. Malformed JSON/non-object body is 400, invalid fields are 422, and rejected authentication is 401. No permanent Request row or argument audit is written.

All validate_api_request callers pass only Request. parse_account_args and parse_request_envelope live separately in utils/common/verify.py and perform no session validation or logging. The standard logging configuration does not render extra record fields; the common parser includes its metadata in the message itself.

### Deprecated reference: parse_zoom_webhook — future webhook support

This function belongs to the later webhook implementation and is not implemented by the connection/access milestone.

- **Inputs:** FastAPI Request with Zoom headers and raw bytes, without a frontend JSON envelope.
- **Modifies:** Verify the Zoom signature and timestamp against raw bytes before decoding, trusting event metadata, logging accepted-event information, or executing an action. After verification, parse the event envelope and attach a locally generated correlation ID for safe diagnostics. Log a fixed webhook operation and allowlisted event name with correlation ID; do not log the payload, download URLs, signed content, secrets, or arbitrary event text. Recognize signature rejection through controlled fixed diagnostics, not raw header/body output.
- **Output:** Validated event data for the future handler, or controlled verification/parsing failure. Do not call validate_api_request, require a frontend user_id, create a Requests row, or save chat messages.

This signature-first parser is deprecated reference, not an active manual-MVP implementation requirement. Manual sessions/transcript use validate_api_request using the matched backend route for logging and the existing formatter. The retained webhook contract does not establish a separate logger subsystem.

The user-approved manual Zoom design supersedes notice/outbox and event acknowledgement requirements for the current MVP: there is no webhook ingestion, queue, or durable event table to implement. Those broader pipeline requirements and endpoint-validation behavior remain relevant only to separately revived webhook/worker work. They do not apply to frontend-triggered manual retrieval.

### OAuth callback logging

GET /oauth/zoom/callback is a browser redirect, not a webhook or frontend JSON API. Keep query parsing in handle_zoom_callback as specified in the Zoom plan. Generate request-local correlation metadata there and log only a fixed callback operation. Do not create an extra parser for this single-use query shape. Never log the URL query or Location header. Continue excluding callback query strings from server/ingress access logs.

## Chat and account-deletion behavior

### parse_chat_input and handle_chat

1. parse_chat_input awaits validate_api_request(request), then validates args.prompt as before. Invalid prompts cause no message write. There is no retained API row for any outcome.
2. Copy the generated string request.state.request_id into the request-local chat state. Reserve the existing per-user guard with that ID. Busy requests return 409 without saving a message.
3. Use the same string as HumanMessage.id. Prepare the row, acquire a write connection under the user's guard, recheck user existence, and call save_messages(connection, user_id, [row]). Commit before loading history or running the agent.
4. Load the user's messages by message_id alone. The current HumanMessage must still be the final restored input. Existing suffix selection continues comparing the exact native human-message ID; prior stored messages may retain their earlier numeric-string native IDs without conversion.
5. Final saving calls save_messages(connection, state['user_id'], rows) while holding the guard. Preserve atomic batch saving, canonical message serialization, and existing cleanup on failure/cancellation. Previously committed HumanMessage rows survive later failure.

lock_user and release_user keep their existing ownership comparison and cleanup semantics; only request_id changes from allocated integer to generated string. Never sort or select chat messages by the UUID, request arrival time, or message timestamp. No lock is acquired merely for request logging.

### save_messages and load_user_messages — core/utils/db/harness_db.py

- **save_messages inputs:** caller-owned connection, user_id, ordered prepared row dictionaries. Insert user_id directly with the existing message fields and return message IDs in insertion order. Commit remains caller-owned. Do not insert, query, or recreate a Request.
- **load_user_messages inputs:** caller-owned connection and user_id. Return the user's rows ordered by message_id ascending. Do not join a request store, reconstruct prompts from logs, or search logs to recover context.

### handle_delete_user

Account deletion uses no chat guard and does not reject an active chat. Retain sorted organization locks, leadership rejection, and assignment cleanup. Delete the user last in the action transaction; direct foreign keys cascade messages, credentials, and the session. No Request cleanup remains. Chat rechecks user existence after guard acquisition before its initial message write. Deletion during an already running chat may make later persistence fail; foreign keys prevent orphan messages. This overlap is accepted.

## Historical existing-database conversion

This section records the original history-preserving transition. It is retained as historical reference, not an instruction for current setup. The approved prototype setup now reconstructs the database explicitly from create.sql; no new conversion or backfill is required for Zoom.

The original conversion stopped writers and performed these steps in one transaction:

1. Verify every message resolves to an existing Request and User and that message-bearing Requests belong to chat. Stop on inconsistent ownership rather than deleting or silently admitting unexpected records into history.
2. Add Messages.user_id, backfill it from Requests.user_id, and verify row counts and ownership before and after the backfill. Add NOT NULL and the direct users foreign key with ON DELETE CASCADE.
3. Create messages_user_message_idx; remove Messages.request_id and its dependent old index/foreign key. Preserve message IDs, sequence allocation, native payloads, timestamps, and ordering.
4. Drop requests and its own index without an indiscriminate DROP CASCADE. Confirm no other schema object still depends on it, then commit.
5. Deploy the matching runtime and start writers again. Verify that existing chat history loads and newly saved messages receive direct ownership.

Dropping Requests deliberately discards stored API arguments and request history after message ownership is preserved. Do not export those sensitive args into logs or create a replacement archive as part of the conversion. No existing database is changed by updating this document.

## Completed implementation order and verification

| Step | Work | Completion condition |
| --- | --- | --- |
| 1 | Fresh schema and original history-preserving conversion | Messages have direct owners; no Requests definition or request indexes remain; current setup uses create.sql directly |
| 2 | Message SQL helpers and removal of save_request | Reads/writes use user_id; no production import of the removed audit writer remains |
| 3 | validate_api_request and call-site rename | Protected frontend callers other than logout use the same envelope/user checks and metadata-only logging; malformed requests still have local correlation IDs |
| 4 | Chat message saves and guard identity | Generated IDs protect guard ownership and current-message selection; message_id alone determines conversation order |
| 5 | Information/account and Zoom plan integration | Domain transactions stay independent of logs; user deletion cascades messages; Zoom codes remain excluded from diagnostics |
| 6 | Existing test expectations and usage documentation | Tests and API documentation reflect logging-only requests, direct ownership, and removed JSONB-audit-only failures |

Existing tests were updated rather than preserving obsolete Request fixtures. Verify user isolation, direct cascade deletion, ordered history, rejected/busy calls producing no messages, guard ownership and reuse, initial-input persistence after failure, final-batch rollback, generated correlation IDs on malformed requests, and absence of prompt/code/token canaries in accepted-request logs. The original conversion checks covered representative existing history and unchanged message IDs/payloads; they are not work to repeat for manual Zoom. Check native database cases in the existing dedicated test workflow; do not claim skipped integration cases passed.

## Error-handler boundaries

HTTPException registration formats deliberate HTTP errors without changing their status/detail/headers. handle_unexpected_error catches unexpected failures while obtaining a response and calls the same formatter without rethrowing, avoiding a second Granian log in that path. The Exception registration is the fallback for errors that escape middleware, including later response delivery. Starlette can rethrow those fallback errors, so Granian can log them too. Once headers/body delivery has begun, a new JSON error response cannot replace it.

The shared formatter maps PoolTimeout and connection-level OperationalError to controlled 503. Other unexpected exceptions produce generic 500 and one application traceback in the ordinary middleware path. Expected HTTP errors and recognized database unavailability log fixed messages without traceback. No handler logs the primary exception again; secondary status-save and cleanup failures may have their own fixed diagnostics.

## Scope boundaries

No runtime or schema changes are performed by writing this plan. Do not edit archived descriptions or historical validation reports to imply that past runs used this design. Historical validation reports retain their original dates and results; current test contracts use logging-only parsing and direct message ownership.

No new request ID header, frontend response field, request logging endpoint, log ingestion service, request outcome table, message grouping column, retention system, distributed chat guard, or webhook runtime is introduced. UUIDs are local correlation/guard identifiers, not a new database primary-key scheme. Existing controlled HTTP/SSE errors and user-owned conversation semantics remain required.


## Current Zoom scope and exclusions

The manual APIs and shared transcript-retrieval/summary-generation meeting guard are specified in [zoom.md](zoom.md). They log fixed operation/correlation metadata through the existing parser and formatter, never UUID-bearing provider bodies, transcript text, tokens, or secrets. The meeting guard is independent of chat guard ownership.

- Decided to not add Requests persistence or a separate logger subsystem for manual Zoom requests.
- Decided to not implement the deprecated webhook parser, notice/outbox records, or signature logging for the manual MVP.
- Decided to not repeat completed parser/message conversion work when adding manual Zoom APIs.
