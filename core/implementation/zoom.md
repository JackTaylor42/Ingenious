# Zoom account connection and access implementation plan

## Scope and authority

Source-content decision (2026-11-06): later ingestion reads Zoom Meeting Summary with AI Companion, while Ingenious continues calling the source transcript. The source permission is meeting:read:summary and the notification is meeting.summary_completed. This replaces the earlier cloud-recording transcript source and recording.transcript_completed subscription. Connection, access checking, and their current implementation boundaries remain unchanged. The complete plain-language decisions are recorded in [zoom_description.md](zoom_description.md).

User-approved Marketplace testing extension (2026-11-06): a callback with code and no state exchanges the code and persists credentials for the existing Ingenious user selected by server-only ZOOM_TEST_USER_ID. There is no default; this deployment explicitly selects user 1. Callbacks carrying state retain the iOS forwarding contract. This supersedes the earlier callback-only forwarding/no-SQL restriction for the code-only branch. No frontend implementation or schema change is added.

Implement the agreed Zoom account connection and internal access check. This plan extends the current backend with GET /oauth/zoom/callback, POST /zoom/connect, and a credentials table. Account connection means connecting an existing Zoom account, not creating a Zoom or Ingenious user.

The decisions confirmed during the Zoom design discussion govern this extension. They replace the earlier exclusion of Zoom connection APIs in [information_description.md](information_description.md) and the environment-only credential rule only for user-issued OAuth tokens. Zoom app credentials remain environment-only. [Request parsing and logging](request_logging.md) removes Requests, gives Messages direct user ownership, and replaces request auditing with metadata-only logging. With Credentials added, the resulting schema has eight tables. Other organization, meeting, task, and chat contracts remain unchanged.

Use Python 3.12+, FastAPI, the existing async psycopg pool, plain parameterized SQL, httpx.AsyncClient, and standard-library URL handling. Add no dependencies, provider classes, DTOs, ORM, service layers, background jobs, or migration runner. SQL helpers take caller-owned connections and perform database work only. Handlers and Zoom support functions own network calls, reasoning, connection contexts, and transaction completion.

This document is an implementation plan, not a claim that connection or refresh code exists. It adds no runtime code, schema changes, tests, or deployment changes by itself.

## Folder and function ownership

| File | Responsibility |
| --- | --- |
| core/main.py | Register the two routes; lifespan owns a shared Zoom HTTP client; retain existing pool and error formatting |
| core/handlers/zoom.py | handle_zoom_callback and handle_connect_zoom; frontend-facing validation, callback redirects, and connection orchestration |
| core/utils/zoom/zoom.py | exchange_zoom_code, refresh_zoom_tokens, load_zoom_user_id, check_zoom_access, and connect_zoom; fixed Zoom endpoints, controlled upstream failures, refresh reasoning, and owned connection/refresh transactions |
| core/utils/db/credentials.py | load_credential, lock_issuer_credentials, upsert_credential, update_issuer_credentials, and delete_issuer_credentials; parameterized SQL only |
| core/utils/verify/verify.py | parse_api_request with common envelope/user validation and metadata-only request logging |
| core/db/create.sql | Declare credentials and its shared-identity index after users exists |
| core/bin/start.sh, core/bin/start_local.sh | Prevent access logs from retaining OAuth callback query strings |
| core/implementation/database.md | Document the new table and token-sharing rules when implemented |
| core/API usage.md | Document callback and connect contracts when implemented; no access-check endpoint |
| core/README.md | Document environment-variable names and Zoom callback configuration when implemented |

Use the existing namespace-package layout without __init__.py or re-exports. Database modules import neither handlers nor utils.zoom.zoom. Zoom support never imports handlers or main. Reuse utils.db.users.check_user through parse_api_request and main.process_api_http_error. No save_request function or Requests audit module is reused; request_logging.md specifies their removal. Add no additional parser or error formatter for this feature.

## Configuration and frontend boundary

| Setting | Meaning |
| --- | --- |
| ZOOM_CLIENT_ID | Zoom application's client ID |
| ZOOM_CLIENT_SECRET | Backend-only Zoom application's client secret |
| ZOOM_REDIRECT_URL | Full HTTPS backend callback URL, with path /oauth/zoom/callback |
| ZOOM_TEST_USER_ID | Optional server-only existing Ingenious user ID for code-only Marketplace testing; no default |

The existing launcher exports these settings; application code never reads .env. Validate required settings before making an exchange or refresh request. Missing or invalid backend configuration produces a fixed generic 500 without exposing settings. Chat startup does not require Zoom credentials to be configured.

Use Zoom's user-managed General App and confidential-client authorization-code flow, without PKCE or a public client ID. The same ZOOM_REDIRECT_URL must be registered in Zoom's OAuth Redirect URL and allow list, used by the iOS authorization request, and supplied by the backend during code exchange. Use development credentials for Local Test. Trusted HTTPS is already deployed on the development server; callback implementation remains separate from that certificate setup.

The iOS application owns opening Zoom authorization through ASWebAuthenticationSession, generating and retaining state, validating the returned state, submitting the code to /zoom/connect, and displaying the result. Its fixed return URI is ingenious://oauth/zoom/callback. The backend callback forwards the authorization result to that URI; it does not authenticate the user or validate frontend-owned state. The app must verify state before submitting the code.

The current prototype's top-level user_id identifies an existing caller without application authentication. This feature does not implement sign-in or change that convention. Once application authentication is added, user_id must be bound to the authenticated caller. No organization membership, role, or visibility is involved in these user-owned credentials.

## Database schema

### credentials

All columns are NOT NULL. SQL identifiers are unquoted lowercase names.

| Column | Type | Constraint or default |
| --- | --- | --- |
| user_id | integer | References users.user_id ON DELETE CASCADE |
| issuer | text | Backend supplies zoom; text permits later issuers without adding their runtime behavior now |
| issuer_user_id | text | Stable Zoom user ID returned by /users/me |
| access_token | text | Latest saved access token |
| refresh_token | text | Latest saved refresh token |
| access_token_expires_at | timestamptz | Calculated from token-request start time and returned expires_in |
| created_at | timestamptz | DEFAULT clock_timestamp(); first insertion time for this user/issuer row |

PRIMARY KEY (user_id, issuer) permits one external account per issuer for each Ingenious user. Do not add uniqueness on (issuer, issuer_user_id): different Ingenious users may connect the same Zoom identity. Add credentials_issuer_user_idx on (issuer, issuer_user_id) for shared token updates and deletion. No surrogate credential ID, org_id, scope, updated_at, refresh_token_expires_at, connection-status column, or raw provider-response column is added.

Each user separately authorizes their connection. A matching external ID does not create a connection for another Ingenious user automatically. A successful connect upserts only the actor's association and updates credentials of all already-associated users of that Zoom identity in the same transaction. Reconnection may replace the actor's previous Zoom identity; it does not change other users' identity associations. Preserve created_at on conflict and on shared token updates. After deletion, later authorization inserts a new row with a new created_at.

Each matching identity group must hold the same access token, refresh token, and access-token expiration after a committed mutation. Account deletion cascades only that user's credential rows; it neither revokes Zoom tokens nor deletes other users' connections.

User-issued tokens are deliberately persisted here. App client secrets are not. Never put actual credentials in SQL setup, fixtures, comments, logs, documentation, or responses.

## Shared credentials, ordering, and transaction boundaries

Zoom can invalidate older tokens when the same Zoom user authorizes the same application again. Consequently matching credential rows are copies of one current token pair, not independent grants managed by Ingenious. New authorization and successful refresh both replace every matching row. See [Zoom OAuth errors](https://developers.zoom.us/docs/integrations/oauth-error-messages/) and [concurrent logins](https://developers.zoom.us/docs/integrations/oauth/#supporting-concurrent-logins).

Use SELECT ... ORDER BY user_id FOR NO KEY UPDATE to lock every existing credential row matching (issuer, issuer_user_id) before refresh. Lock the group directly, not the caller's row first: different Ingenious users must acquire the shared rows in the same order. Ordinary reuse of a token with more than one minute remaining does not acquire these row locks or call Zoom. There is no application-owned Zoom guard.

Use the actor's row returned by the locking query, not the earlier unlocked read, as the source of the current refresh token. Under the existing default Read Committed isolation, a waiting query returns updated rows, or omits rows deleted by the preceding transaction. If the actor's association is absent, return authorization-required 403. Different-user refreshes of the same Zoom identity run sequentially, each exchanging the current refresh token even if a preceding caller already refreshed. Hold the locks through token refresh, shared update or deletion, and transaction completion.

Refresh deliberately holds its database connection and transaction during the Zoom call so the row locks remain held. Use that same connection for the subsequent shared update or deletion. A failed refresh's deletion must commit before raising the authorization-required HTTPException; raising inside its database connection context would roll it back. Likewise return a saved replacement token only after successful transaction completion.

Connection exchanges and /users/me lookup occur before opening the write connection. Once the identity is known, lock its existing matching rows, upsert the actor association, and update the group's credentials in one transaction. A known user deleted before the final upsert produces controlled 422 through the specifically identified user foreign-key failure, not raw database text. Database row locking does not reserve chat ownership and requires no application lock, advisory lock, additional locking table, or durable refresh job.

FOR NO KEY UPDATE serializes refreshes and token updates without blocking FOR KEY SHARE readers. Ordinary SELECT remains unblocked. Nothing references Credentials through a foreign key; its user_id foreign key references Users instead. If refresh rejection requires deletion, PostgreSQL automatically acquires the stronger row locks for DELETE. See [PostgreSQL row-level locks](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS).

Known limitation: new connection/reconnection is not serialized before code exchange and identity lookup. The identity may be unknown or have no stored rows, and row locks do not prevent new matching rows from being inserted. Concurrent authorization may invalidate a token being used or refreshed; the user can authorize again. This is explicitly accepted for the MVP without further coordination. Zoom token issuance also cannot be rolled back with PostgreSQL: cancellation, a crash, or database failure after remote issuance can leave old stored tokens unusable. Add no compensation or automatic code-exchange retry. The shared-row rule coordinates existing-row refreshes, not Zoom's authorization page itself.

## Common variables and records

| Variable | Meaning |
| --- | --- |
| request | FastAPI Request containing application resources and a generated request-local correlation ID |
| pool | Existing app.state.pool |
| client | Lifespan-owned app.state.zoom_client, an httpx.AsyncClient |
| user_id | Existing Ingenious actor, not a Zoom user ID |
| issuer | Fixed zoom for all runtime operations in this plan |
| issuer_user_id | Provider-verified Zoom ID, never trusted from frontend input |
| credential | Row dictionary containing the seven credentials columns, or None |
| tokens | Internal dictionary containing access_token, refresh_token, and access_token_expires_at |
| state | Opaque frontend correlation string forwarded only by the callback |

Initialize the HTTP client in the existing lifespan, close it through its async context manager, and keep it separate from model clients. Use normal httpx timeout defaults. Do not add timeout settings, retries, connection tuning, or startup provider calls.

## Existing runtime changes

### parse_api_request — core/utils/verify/verify.py

Follow [request_logging.md](request_logging.md): replace parse_api_input with parse_api_request, retaining the two-argument signature and envelope/user checks. Generate a string request_id at entry and attach it to request.state for correlation; do not allocate it through SQL.

For the fixed backend-supplied request_api_name zoom/connect, log only the generated request ID, operation, verified user ID, and arrival timestamp. Return the original args in memory for handler validation and exchange. Never log the authorization code, arbitrary extra fields, or frontend state. The same metadata-only rule applies to other frontend APIs; no Zoom-only audit exception or save_request call remains. Invalid codes may produce controlled error logs but never a Requests row.

The GET callback does not use this verifier: its state branch has no Ingenious actor ID, its code-only branch uses the configured test actor, and its code is carried in the query string. Its handler generates local correlation metadata and logs only the fixed callback operation, never query values. Future Zoom webhooks use their own signature-first parser/logging workflow, not the frontend envelope parser.

### lifespan and route registration — core/main.py

Add the HTTP-client context to the existing lifespan without altering pool, runner, or chat-guard behavior. Register GET /oauth/zoom/callback and POST /zoom/connect directly with app.add_api_route. Reuse the existing HTTP error handler and generic unexpected-error middleware. Register handlers accepting Request only so framework validation does not echo OAuth query values.

### Logging — core/bin/start.sh and start_local.sh

Remove the existing --access-log option from both Granian launch commands so raw callback query strings cannot enter request access logs. Do not change unrelated launcher settings. Any separately configured ingress/proxy access logging must also omit query strings and Location response headers before live authorization testing.

Translate expected httpx transport, timeout, JSON, response-shape, and OAuth failures to fixed HTTPException explanations before they reach the shared unexpected-error formatter. Do not use raw response text or str(error); suppress upstream exception chaining with from None. Do not call raise_for_status and allow its URL-bearing exception to escape. Add no httpx/httpcore debug logging, callback-body logging, token logging, or provider-response logging.

## SQL function catalog

Every function receives connection first, returns native data, and never acquires, commits, closes, decides permissions, calls Zoom, or raises business HTTP errors.

### load_credential — core/utils/db/credentials.py

- **Inputs:** connection; user_id: integer; issuer: text.
- **Modifies:** Read-only SELECT by the primary key.
- **Output:** Complete credential dictionary or None. Do not return credentials through an HTTP response.

### lock_issuer_credentials — core/utils/db/credentials.py

- **Inputs:** connection; issuer; issuer_user_id.
- **Modifies:** SELECT the complete credential rows WHERE issuer = %s AND issuer_user_id = %s ORDER BY user_id FOR NO KEY UPDATE. Acquire no preliminary caller-row lock. The caller keeps this transaction open through refresh and shared persistence.
- **Output:** Ordered credential dictionaries after lock acquisition, or an empty list. No permission checks or HTTP errors. Missing rows are not locked and matching future inserts are not excluded.

### upsert_credential — core/utils/db/credentials.py

- **Inputs:** connection; user_id; issuer; issuer_user_id; tokens.
- **Modifies:** INSERT the connection with ON CONFLICT (user_id, issuer) DO UPDATE for issuer_user_id, access_token, refresh_token, and access_token_expires_at. Omit created_at from both supplied fields and the conflict update.
- **Output:** None. Caller owns the transaction with the following shared update.

### update_issuer_credentials — core/utils/db/credentials.py

- **Inputs:** connection; issuer; issuer_user_id; tokens.
- **Modifies:** UPDATE access_token, refresh_token, and access_token_expires_at on every row matching that issuer and external user ID; preserve all associations and created_at values.
- **Output:** Affected row count.

### delete_issuer_credentials — core/utils/db/credentials.py

- **Inputs:** connection; issuer; issuer_user_id.
- **Modifies:** DELETE every matching credential row. Used only for a definitively rejected current refresh token in the same transaction that acquired the group row locks.
- **Output:** Affected row count. Do not delete Users, Messages, or unrelated credential groups.

## Zoom support function catalog

### exchange_zoom_code — core/utils/zoom/zoom.py

Exchange an authorization code for its initial token pair.

- **Inputs:** client; code: authorization-code string. Read ZOOM_CLIENT_ID, ZOOM_CLIENT_SECRET, and ZOOM_REDIRECT_URL from the environment.
- **Modifies:** POST https://zoom.us/oauth/token with HTTP Basic client authentication and application/x-www-form-urlencoded data containing grant_type=authorization_code, code, and redirect_uri. Put the code in the form body, never query parameters. Capture datetime.now(UTC) immediately before the request for conservative expiry calculation. No database work.
- **Output:** Internal tokens dictionary on a well-formed successful response. Require nonempty token strings and a positive integer expires_in, excluding Boolean. Set access_token_expires_at to the captured time plus expires_in seconds. Ignore unused scope, token_type, and api_url fields; never retain the raw response or decode token internals.

Use the exact OAuth token error classification below: code rejection returns 422 only for its accepted response match; client/request configuration errors return controlled 500, unmatched failures return 502, and timeout returns 504. Preserve existing credentials on all exchange failures. Cancellation propagates. The connection handler owns identity lookup and credential persistence after this function succeeds.

### refresh_zoom_tokens — core/utils/zoom/zoom.py

Refresh and persist credentials for an existing Ingenious user.

- **Inputs:** pool; client; user_id. Read the saved credential in a short connection context; missing credentials return controlled 403. No caller-supplied refresh token.
- **Modifies:** Lock the shared identity group in user_id order and re-read the actor. Call _exchange_zoom_refresh_token using the current locked refresh token while holding the transaction, then update every shared association with the complete token pair and commit. Direct calls refresh regardless of saved expiration. Definite refresh rejection deletes the shared group and commits before raising 403. Other failures and cancellation roll back.
- **Output:** Dictionary containing access_token and issuer_user_id from the same locked identity, or a controlled error. This function owns the whole database transaction; callers never persist its result themselves.

The private _exchange_zoom_refresh_token(client, refresh_token) performs only the OAuth HTTP exchange. It uses HTTP Basic client authentication and form data grant_type=refresh_token and refresh_token, never query parameters. It reads ZOOM_CLIENT_ID and ZOOM_CLIENT_SECRET; no redirect URI is needed. Capture datetime.now(UTC) immediately before the request. Return a complete validated token dictionary, or None for the two accepted rejection matches below. Configuration errors return 500, unmatched responses/transport failures 502, and timeouts 504. Cancellation propagates. No profile lookup.

Code exchange and refresh both require nonempty access/refresh tokens and positive integer expires_in. Persist all three fields even when the refresh-token string is unchanged. Keep the two HTTP exchanges direct without a grant_type-dispatching wrapper.

## OAuth token error classification

Apply this mapping only to responses from POST https://zoom.us/oauth/token. Evaluate the HTTP status and the exact top-level JSON fields together, using the known operation (code exchange or refresh). Parse a JSON object; do not coerce types, normalize case, search substrings, or infer rejection from HTTP status alone. The first matching row below wins.

| Upstream status and JSON match | exchange_zoom_code | _exchange_zoom_refresh_token |
| --- | --- | --- |
| 400 and error is the string invalid_grant | Raise controlled 422: Zoom authorization code is invalid or expired. | Private exchange returns None; refresh_zoom_tokens commits shared deletion, then raises authorization-required 403 |
| 401 and error is invalid_request and reason is exactly Invalid Token! | Raise controlled 502: Unable to communicate with Zoom. | Return None; caller commits shared deletion, then raises 403 |
| 400 or 401 and error is one of invalid_client, unauthorized_client, unsupported_grant_type, invalid_scope | Raise controlled 500: Internal server error. Preserve credentials | Same |
| Other 400 or 401 responses whose error is invalid_request | Raise controlled 500: Internal server error. Preserve credentials | Same |
| Any unmatched response, including other statuses, numeric-only errors, malformed JSON/non-object bodies, and malformed successful token data | Raise controlled 502: Unable to communicate with Zoom. Preserve credentials | Same |
| Network timeout | Raise controlled 504: Zoom request timed out. Preserve credentials | Same |
| Other transport failure | Raise controlled 502: Unable to communicate with Zoom. Preserve credentials | Same |

Only a valid token success response returns tokens. A JSON error body with HTTP 200 is malformed success data, not an invalid-grant deletion signal. HTTP 403, 429, or 5xx with an invalid_grant body still uses the 502 fallback. HTTP 401 with invalid_grant is also unmatched: the approved invalid_grant rule requires HTTP 400. Cancellation propagates without classification.

Representative accepted matches:

- Code exchange: HTTP 400 with {"error":"invalid_grant","reason":"Invalid authorization code"} returns 422. For invalid_grant at HTTP 400, reason is not part of the match and may be absent; the operation determines whether the grant was a code or a refresh token.
- Refresh: HTTP 400 with {"error":"invalid_grant","reason":"Invalid Token!"} returns None.
- Refresh: HTTP 401 with {"error":"invalid_request","reason":"Invalid Token!"} returns None. This legacy Zoom response requires the exact reason string as well as the error and status. The same body during code exchange returns 502.
- Either operation: HTTP 401 with {"error":"invalid_client"} returns controlled 500.
- Either operation: HTTP 400 with {"code":4711} or {"code":4737} returns controlled 502 and never authorizes deletion.

The numeric OAuth error table describes meanings but does not establish a complete response-matching contract. Do not infer rejection from a numeric value in code, error, reason, or another field, or parse an error number from provider prose. Numeric-only responses remain unknown until their wire contract is separately verified. This includes 4711 (scope mismatch) and 4737 (missing authentication), even though the latter's guidance recommends reauthorization. Nonmatching fields do not create extra aliases for the accepted error strings.

These are backend-owned classifications. Never return or log the provider body, reason, error_description, authorization code, or token. Use only the existing fixed HTTP explanations and numeric/class metadata. The destructive refresh outcomes still require the actor's current locked credential and commit-before-403 behavior specified above; classification itself does not perform SQL.

Sources: [Zoom-maintained OAuth error guidance](https://github.com/zoom/skills/blob/main/skills/rest-api/concepts/authentication-flows.md), [Zoom confirmation of the HTTP 401 invalid_request/Invalid Token! refresh response](https://devforum.zoom.us/t/invalid-token-when-trying-to-refresh-token-to-get-a-new-access-token-refresh-token-pair/41813), and [Zoom numeric error table](https://developers.zoom.us/docs/integrations/oauth-error-messages/). The mapping is the approved MVP contract, not a claim that these sources enumerate every response Zoom can return.

### load_zoom_user_id — core/utils/zoom/zoom.py

- **Inputs:** client; newly issued access_token.
- **Modifies:** GET https://api.zoom.us/v2/users/me with Authorization: Bearer. The Zoom app needs the user-level user:read:user scope. No database work.
- **Output:** Nonempty string id from a successful JSON object. Missing/invalid identity or upstream failure returns fixed 502; timeout returns 504. Never store the profile response or use email as the identity.

This call occurs once per successful connection attempt after code exchange. It is necessary to establish the verified shared identity; allowing duplicates removes the duplicate rejection, not this lookup. Token reuse and refresh already know issuer_user_id and do not call /users/me. See Get a user in the [Zoom Users API](https://developers.zoom.us/docs/api/users/).

### check_zoom_access — core/utils/zoom/zoom.py

Return usable access_token and issuer_user_id together to a backend operation. This is an internal async function, not another API or periodic task.

- **Inputs:** pool; client; user_id: existing actor ID from the calling operation.
- **Modifies:** Read the actor's zoom credential in a short connection context. If absent, raise authorization-required 403. Return saved access with more than one minute remaining without locking, Zoom requests, or writes. Otherwise delegate to refresh_zoom_tokens(pool, client, user_id), which owns locking, the HTTP refresh, and committed shared update/deletion.
- **Output:** Dictionary containing access_token and issuer_user_id for backend use only, or a controlled HTTP error. No profile lookup, request logging, conversation message, or frontend response.

### Recommended workflow for future Zoom resource APIs

This is the agreed caller workflow for future resource handlers; no resource endpoint or resource-response classifier is implemented in this milestone.

1. Call check_zoom_access(pool, client, user_id) and use its access_token and issuer_user_id internally. Saved access with more than one minute remaining is reused without row locking or a Zoom request.
2. When one minute or less remains, check_zoom_access delegates to refresh_zoom_tokens. Refresh locks all existing credential rows for the shared Zoom identity in user_id order, reads the actor's current refresh token under that lock, and performs the exchange. Every admitted refresh performs the exchange, even if another caller refreshed while it waited.
3. On refresh success, update the shared token fields, commit, and release the locks before continuing. On definite refresh-token rejection, delete the shared credentials, commit and release the locks, then raise HTTPException(403, detail='Zoom authorization required.'). Other refresh failures preserve credentials, release locks through transaction rollback, and retain the existing controlled 500/502/504 classification. They do not automatically require sign-in.
4. Make the resource request using the returned access token after the credential transaction has completed. If Zoom explicitly identifies that access token as invalid or expired, return HTTPException(403, detail='Zoom authorization required.') directly. Do not refresh again, retry the resource request, or delete credentials solely because of this resource response. Classify token rejection using the resource endpoint's documented status/error fields; a generic 400/401/403 is insufficient. Permission, scope, rate-limit, transport, and server errors retain their appropriate controlled handling.
5. On 403 with the exact detail Zoom authorization required., the frontend starts Zoom authorization. connect_zoom exchanges the new code and verifies /users/me before acquiring database locks. It then locks the verified identity group, upserts the actor, updates shared tokens, commits, and releases the locks before reporting success. The frontend may then start a new resource request.

Database locks are transaction-scoped: commit, rollback, or cancellation cleanup releases them. There is no persistent lock flag to disable, and no lock is held while the user signs in. Existing credentials can remain after resource-token rejection until reauthorization replaces them; later resource attempts may return the same authorization-required 403. The initial connection /users/me verification retains its existing controlled error contract because it precedes credential persistence.


## Handler catalog and exact API contracts

### handle_zoom_callback — GET /oauth/zoom/callback

- **Inputs:** Request only. With state present, require the existing nonempty code/state success pair or access_denied/state denial pair. With state absent, require a nonblank code and no error. Repeated protocol parameters, empty state, mixed success/error, or denial without state return controlled 422. Ignore unused provider fields; frontend user_id never selects the test owner.
- **Modifies:** Generate correlation metadata and log only the fixed callback operation. With state present, perform no SQL or Zoom request: forward encoded protocol values to the fixed iOS URI. With state absent, parse ZOOM_TEST_USER_ID as a PostgreSQL-range integer, verify that user in a short read connection, then call connect_zoom using the lifespan pool/client, configured user, and original code. Do not construct a frontend envelope or log the code.
- **Output:** State branch returns the existing encoded 302 to ingenious://oauth/zoom/callback. Code-only branch returns empty 204 after credentials commit, without Location. Add no-store/no-referrer headers to both normal outcomes. Invalid callback returns 422 with Invalid Zoom authorization callback.; missing/malformed/out-of-range test configuration returns generic 500; unknown configured user returns User not found. 422 before exchange. Provider errors and cancellation propagate through the existing controlled boundaries.

ZOOM_TEST_USER_ID is an explicit test-only mapping, not authentication or per-tester identity isolation. Each successful code-only authorization may replace that test user's previous Zoom association. Only use this branch while intentionally testing that shared Ingenious account. An absent setting disables successful code-only connection; supplying an empty state cannot bypass the stateful contract.

### connect_zoom — core/utils/zoom/zoom.py

Shared connection orchestration used by the callback and POST handler. Inputs: pool, client, existing user_id, original code. Exchange the code and verify /users/me before opening the write transaction. Then lock the verified identity group, upsert the actor, and update shared tokens in the same connection context. Commit before returning None. Preserve created_at, rollback behavior, precise actor-foreign-key translation, controlled provider failures, and cancellation. The callers validate their own user source and code; this helper neither parses HTTP nor returns a response.

### handle_connect_zoom — POST /zoom/connect

- **Inputs:** request only. Shared JSON envelope user_id: integer, args: object. args.code must be a nonempty string with non-whitespace content; preserve its value for exchange. No issuer, issuer_user_id, tokens, client configuration, redirect URI, or state is accepted as connection authority.
- **Modifies:** Await parse_api_request(request, zoom/connect), which verifies the user and logs safe request metadata without args. Validate code. Call connect_zoom with the pool/client, verified actor, and original code; it owns the shared exchange, identity lookup, and credential transaction. Return only after it commits. Failed exchange or identity lookup performs no local credential mutation. Reconnection preserves the actor row's created_at and the first-connection times of all matching users. Concurrent authorization before the identity is locked remains the accepted MVP limitation.
- **Output:** Empty 204 after successful commit. The response never contains tokens, the authorization code, a profile, or a credential row. Failures use the shared controlled detail response.

## HTTP responses and frontend behavior

| Situation | Status | Response |
| --- | --- | --- |
| Callback success or user denial | 302 | Fixed iOS redirect with encoded protocol values |
| Connection saved | 204 | Empty body |
| Missing credentials, definitively rejected refresh token, or explicit resource access-token rejection (future handlers) | 403 | detail: Zoom authorization required. |
| Invalid/expired authorization code | 422 | detail: Zoom authorization code is invalid or expired. |
| Invalid callback | 422 | detail: Invalid Zoom authorization callback. |
| Missing/invalid args.code | 422 | detail: code must be a nonempty string. |
| Invalid common envelope or unknown actor | 400/422 | Existing shared-verifier explanations and ordering |
| Actor deleted before credential persistence | 422 | detail: User not found. |
| Upstream service/transport failure or unusable response | 502 | detail: Unable to communicate with Zoom. |
| Upstream timeout | 504 | detail: Zoom request timed out. |
| Missing backend configuration, classified OAuth client/request configuration error, or unexpected internal failure | 500 | detail: Internal server error. |

Error JSON contains only a string detail. The frontend starts or restarts Zoom authorization for 403 with the exact explanation Zoom authorization required. It offers a new authorization attempt after an invalid code. A 502/504 is an operation failure, not evidence that the user must authorize again. Keep callback denial in the app flow rather than calling /zoom/connect with an absent code. No duplicate-Zoom-account 409 remains in this design.

The calling future Zoom operation owns its normal success response. check_zoom_access does not return a standalone success status or send an access token to the frontend.

## Implementation order and verification

Complete the request-logging conversion in [request_logging.md](request_logging.md) before enabling Zoom connection: replace frontend parser call sites, remove request persistence, give Messages direct user ownership, update chat saves/history and account deletion, apply the reviewed existing-database conversion, and update the existing regressions. Renaming parse_api_input alone is insufficient. The implementation steps below build on that completed prerequisite.

| Step | Work | Completion condition |
| --- | --- | --- |
| 1 | credentials declaration, index, and database document | With Requests removed, fresh explicit SQL setup contains eight tables; user deletion cascades only that user's credentials |
| 2 | Five SQL helpers | Group locking orders rows by user_id; upsert preserves created_at; shared update/deletion affect only the specified issuer/identity; different users may share that identity |
| 3 | Request-logging plan integration and launcher access-log changes | zoom/connect logs metadata while its handler receives the original code; no Request is inserted; callback query strings are not logged |
| 4 | HTTP resource lifetime and three Zoom network helpers | exchange_zoom_code, _exchange_zoom_refresh_token, and load_zoom_user_id work through controlled error boundaries; invalid grants are distinguished from outages and client-configuration failures |
| 5 | Two handlers and explicit routes | Callback encodes values and returns 302 to the exact app URI; connect commits the actor association and shared credentials before empty 204 |
| 6 | Internal check_zoom_access | Valid reuse makes no HTTP call/write; the one-minute boundary delegates to transactional refresh; explicit refresh always exchanges using the current locked token; shared update/deletion commits correctly; results pair access_token with issuer_user_id |
| 7 | API/configuration documentation and development verification | Contracts match implementation; Local Test completes through the iOS callback and backend token exchange without logging credentials |

Use existing pytest/pytest-asyncio and native PostgreSQL support for meaningful implementation checks. Use controlled generated token/code values and mocked httpx responses, never real credentials in fixtures. Verify transactional rollback of upsert plus shared update, shared deletion surviving the returned 403, and preserved credentials on provider failure. With two native database connections, verify that group refreshes wait for the existing transaction and exchange its replacement refresh token, deleted rows produce 403, unrelated identities do not block each other, and locks remain held during the mocked refresh call. Concurrent initial connection/reconnection remains an accepted limitation, not a guaranteed serialization case. Include boundary checks at more than, exactly, and less than one minute remaining. Check that explicit refresh exchanges even an unexpired or concurrently replaced token, using the latest refresh token under the lock. Assert that both access and refresh helpers return access_token and issuer_user_id together. Future resource callers must distinguish token rejection from permission and transport failures. Verify callback denial/encoding and metadata-only logging without codes or tokens. Real OAuth testing uses user-provisioned environment settings without displaying secrets. No tests are added by writing this plan.

Schema changes remain explicit through create.sql/psql; do not silently recreate a deployed database or run schema setup at startup. Existing databases require a separately reviewed additive application of the agreed table/index definition, without deleting data. Run the existing regression checks when implementing shared-verifier, lifespan, or launcher changes. Do not claim skipped/native-database cases passed.

## Deferred work and known limitations

No Zoom user creation, account-disconnection/revocation API, connection-status endpoint, refresh scheduler, extra issuer implementation, webhook endpoint, meeting registration, transcript retrieval, processing, task matching, evidence, embeddings, RAG, or publication workflow is included. ZOOM_WEBHOOK_SECRET_TOKEN and event subscriptions belong to the later webhook plan, not OAuth connection.

Do not persist scope, updated_at, refresh-token expiration, pending authorization attempts, callback states, connection errors, or raw Zoom responses. Zoom documents refresh-token expiry and rotation; this MVP detects unusable refresh tokens through the controlled refresh response instead of storing a separate expiry. See [Zoom OAuth](https://developers.zoom.us/docs/integrations/oauth/).

Do not add application/advisory guards for missing identities, automatic retries of token exchange/refresh calls, crash recovery, compensation for remote issuance, background refresh, or a live token validity probe. Future resource handlers return authorization-required 403 directly on explicit access-token rejection; they do not refresh or retry the rejected resource request. PostgreSQL group row locks serialize refreshes of existing associations; normal token reuse remains independent. Concurrent initial authorization/reconnection is deliberately accepted for the MVP and can require authorization again.
