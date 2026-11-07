# Zoom connection, meeting registration, and manual transcript implementation plan

## Scope and authority

Implement the final decisions in [zoom_description.md](zoom_description.md): account connection, access checking, meeting registration, manual actual-session selection, and retrieval of Zoom Meeting Summary with AI Companion as the transcript. The same manual retrieval API supplies error retry. Retain the former webhook design as deprecated reference only; do not implement or register it in this MVP. Existing connection and token-refresh contracts remain unchanged.

User-approved Marketplace testing extension (2026-11-06): a callback with code and no state exchanges the code and persists credentials for the existing Ingenious user selected by server-only ZOOM_TEST_USER_ID. There is no default; this deployment explicitly selects user 1. Callbacks carrying state retain the iOS forwarding contract. This supersedes the earlier callback-only forwarding/no-SQL restriction for the code-only branch. No frontend implementation or schema change is added.

Extend the backend with GET /oauth/zoom/callback, POST /zoom/connect, POST /zoom/meeting/check, POST /zoom/meeting/add, POST /zoom/meeting/sessions, and POST /zoom/meeting/transcript. Manual operations require current Executive/Leader authority and the caller's usable Zoom connection. They update only the selected organization-owned meeting, without automatic polling or downstream processing.

The decisions confirmed during the Zoom design discussion govern this extension. They replace the earlier exclusion of Zoom connection APIs in [information_description.md](information_description.md) and the environment-only credential rule only for user-issued OAuth tokens. Zoom app credentials remain environment-only. [Request parsing and logging](request_logging.md) removes Requests, gives Messages direct user ownership, and replaces request auditing with metadata-only logging. With Credentials added, the resulting schema has eight tables. Organization, task, and chat contracts remain unchanged except for the explicitly listed meeting schema/read extensions.

Use Python 3.12+, FastAPI, the existing async psycopg pool, plain parameterized SQL, httpx.AsyncClient, and standard-library URL handling. Add no dependencies, provider classes, DTOs, ORM, service layers, background jobs, or migration runner. SQL helpers take caller-owned connections and perform database work only. Handlers and Zoom support functions own network calls, reasoning, connection contexts, and transaction completion.

This document is an implementation plan, not a claim that connection or refresh code exists. It adds no runtime code, schema changes, tests, or deployment changes by itself.

## Folder and function ownership

| File | Responsibility |
| --- | --- |
| core/main.py | Register the six explicit routes; lifespan owns the shared Zoom HTTP client; retain existing pool and error formatting |
| core/handlers/zoom.py | Callback/connect, check/add, manual sessions/transcript handlers; own validation, selected-session association, file replacement, and transaction completion |
| core/utils/zoom/zoom.py | Existing connection/access helpers; registration lookups; load_zoom_past_session, load_zoom_past_sessions, load_zoom_meeting_summary; controlled Zoom requests |
| core/utils/db/credentials.py | load_credential, lock_issuer_credentials, upsert_credential, update_issuer_credentials, and delete_issuer_credentials; parameterized SQL only |
| core/utils/verify/verify.py | parse_api_request for all active frontend calls; webhook parser retained only in the deprecated design |
| core/utils/db/meetings.py | insert_zoom_meeting, associate_zoom_meeting_session, set_zoom_transcript_status; preserve existing meeting query helpers |
| core/db/create.sql | Credentials plus additive meeting columns, nullable/nonunique UUID, pending partial unique index, and UUID lookup index |
| core/bin/start.sh, core/bin/start_local.sh | Prevent access logs from retaining OAuth callback query strings |
| core/implementation/database.md | Document the new table and token-sharing rules when implemented |
| core/API usage.md | Document the six route contracts when implemented; no standalone access-check endpoint |
| core/README.md | Document environment-variable names and Zoom callback configuration when implemented |

Use the existing namespace-package layout without __init__.py or re-exports. Database modules import neither handlers nor utils.zoom.zoom. Zoom support never imports handlers or main. Reuse utils.db.users.check_user through parse_api_request and main.process_api_http_error. No save_request function or Requests audit module is reused; request_logging.md specifies their removal. Reuse the common error formatter. No additional parser is required by the manual MVP. The retained Zoom signature parser is deprecated.

## Configuration and frontend boundary

| Setting | Meaning |
| --- | --- |
| ZOOM_CLIENT_ID | Zoom application's client ID |
| ZOOM_CLIENT_SECRET | Backend-only Zoom application's client secret |
| ZOOM_REDIRECT_URL | Full HTTPS backend callback URL, with path /oauth/zoom/callback |
| ZOOM_TEST_USER_ID | Optional server-only existing Ingenious user ID for code-only Marketplace testing; no default |
| ZOOM_WEBHOOK_SECRET_TOKEN | Deprecated webhook-only setting; not required by the manual MVP |
| TRANSCRIPT_DIRECTORY | Transcript destination, resolved under core/ for a relative setting; one {meeting_id}.md file per matching registration |

The existing launcher exports these settings; application code never reads .env. Validate required settings before making an exchange or refresh request. Missing or invalid backend configuration produces a fixed generic 500 without exposing settings. Chat startup does not require Zoom credentials to be configured.

Use Zoom's user-managed General App and confidential-client authorization-code flow, without PKCE or a public client ID. The same ZOOM_REDIRECT_URL must be registered in Zoom's OAuth Redirect URL and allow list, used by the iOS authorization request, and supplied by the backend during code exchange. Use development credentials for Local Test. Trusted HTTPS is already deployed on the development server; callback implementation remains separate from that certificate setup.

The iOS application owns opening Zoom authorization through ASWebAuthenticationSession, generating and retaining state, validating the returned state, submitting the code to /zoom/connect, and displaying the result. Its fixed return URI is ingenious://oauth/zoom/callback. The backend callback forwards the authorization result to that URI; it does not authenticate the user or validate frontend-owned state. The app must verify state before submitting the code.

The current prototype's top-level user_id identifies an existing caller without application authentication. This feature does not implement sign-in or change that convention. Once application authentication is added, user_id must be bound to the authenticated caller. No organization membership, role, or visibility is involved in these user-owned credentials. Registration separately requires current Executive/Leader membership in the selected organization.

Meeting registration uses user-level meeting:read:list_meetings and meeting:read:meeting. Manual session selection additionally needs meeting:read:list_past_instances and meeting:read:past_meeting. Summary retrieval uses meeting:read:summary. Reauthorize after adding scopes. No report/admin/master scopes or webhook subscription is required. The host needs an assigned eligible paid license, Meeting Summary with AI Companion enabled and actually started, or automatic summary start configured. E2EE meetings are unsupported. A Basic user invited into a Pro account is not automatically licensed; participants need no paid host license.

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

### meetings changes

Keep the existing organization ownership, historical user_id, title, visibility, scheduled_time, and independent transcript/summary status fields. Map public zoom_number to the existing meeting_zoom_number column; do not rename that column or change existing meeting-read response names gratuitously.

| Column or rule | Implementation |
| --- | --- |
| meeting_zoom_uuid | Nullable text; remove global UNIQUE so pending registrations need no UUID and organizations may share a session UUID |
| meeting_zoom_number | Existing bigint; public zoom_number uses this value |
| api_meeting_id | Required bigint for new registrations; Zoom's selected scheduled-entry id |
| zoom_occurrence_id | Nullable text; public occurrence_id uses this value without numeric/date conversion |
| actual_time | Existing nullable timestamptz; null until manual transcript selection verifies the session's actual start_time |
| has_happened | Preserve the existing derived value actual_time IS NOT NULL; do not add a second stored Boolean |
| Pending uniqueness | Unique index on (org_id, meeting_zoom_number) restricted to actual_time IS NULL |
| UUID lookup | Nonunique index on meeting_zoom_uuid; multiple organization-owned rows may refer to the same actual session |

The partial unique index is the final duplicate rule. It replaces proposed uniqueness on API meeting/occurrence or a global pending Zoom number. Translate only that index's UniqueViolation to controlled HTTP 409. Completed historical rows do not prevent another pending registration. Different organizations may select different occurrences of the same number, and each organization's manual selection independently completes its selected row.

An insertion saves the verified scheduled entry, selected occurrence, fresh scheduled time and join URL, frontend title, org_id, actor user_id, and meeting_visibility. Start actual_time and meeting_zoom_uuid null, with transcript_status and summary_status pending. Preserve the existing user-defined title throughout manual session association and transcript retrieval.

Existing databases need a reviewed, data-preserving conversion: drop UUID NOT NULL/global uniqueness, add the identifiers, resolve conflicting pending rows before creating the partial index, and preserve current rows and statuses. A missing historic API ID cannot safely be filled from a PMI. Leave unresolved historic identifiers nullable during conversion until verified; require complete identifiers in the new registration path. Do not fabricate an occurrence ID, destroy existing data, or rebuild a deployed database automatically.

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

The GET callback does not use this verifier: its state branch has no Ingenious actor ID, its code-only branch uses the configured test actor, and its code is carried in the query string. Its handler generates local correlation metadata and logs only the fixed callback operation, never query values. The sessions and transcript APIs also use parse_api_request with fixed operation names. The separate signature-first webhook workflow is deprecated.

### lifespan and route registration — core/main.py

Add the HTTP-client context to the existing lifespan without altering pool, runner, or chat-guard behavior. Register the six routes listed in Scope and authority directly with app.add_api_route; keep OAuth callback, frontend registration, and manual retrieval as separate handlers. Do not register the deprecated webhook routes. Reuse the existing HTTP error handler and generic unexpected-error middleware. Register handlers accepting Request only so framework validation does not echo OAuth query values.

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

### insert_zoom_meeting — core/utils/db/meetings.py

- **Inputs:** connection; org_id; user_id; title; meeting_visibility; verified zoom_number, api_meeting_id, nullable occurrence_id, scheduled_time, and join URL.
- **Modifies:** INSERT one pending meeting using the existing columns and the new Zoom identifiers; rely on the pending partial unique index for the final duplicate check.
- **Output:** New integer meeting_id through RETURNING. The handler translates the specific duplicate-index violation after rollback.

### associate_zoom_meeting_session — core/utils/db/meetings.py

- **Inputs:** connection; org_id; internal meeting_id; verified actual uuid and start_time.
- **Modifies:** UPDATE only the selected organization's meeting, setting meeting_zoom_uuid and actual_time. Preserve scheduled_time, title, ownership, and separate summary_status. The existing derived has_happened becomes true.
- **Output:** Affected row count. The handler owns the permission recheck and transaction, and verifies the selected row still exists before commit.

### set_zoom_transcript_status — core/utils/db/meetings.py

- **Inputs:** connection; selected meeting_ids; status ready or error.
- **Modifies:** UPDATE transcript_status for the selected IDs in the caller's transaction; manual retrieval supplies only its one verified meeting ID. Preserve summary_status, UUID, times, title, and organization ownership.
- **Output:** Affected row count. The success caller checks that every selected row was updated before committing. This helper neither writes files nor owns a transaction.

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

This caller workflow also governs the registration lookups below. Their endpoint-specific response mapping must distinguish token rejection from permission and availability errors.

1. Call check_zoom_access(pool, client, user_id) and use its access_token and issuer_user_id internally. Saved access with more than one minute remaining is reused without row locking or a Zoom request.
2. When one minute or less remains, check_zoom_access delegates to refresh_zoom_tokens. Refresh locks all existing credential rows for the shared Zoom identity in user_id order, reads the actor's current refresh token under that lock, and performs the exchange. Every admitted refresh performs the exchange, even if another caller refreshed while it waited.
3. On refresh success, update the shared token fields, commit, and release the locks before continuing. On definite refresh-token rejection, delete the shared credentials, commit and release the locks, then raise HTTPException(403, detail='Zoom authorization required.'). Other refresh failures preserve credentials, release locks through transaction rollback, and retain the existing controlled 500/502/504 classification. They do not automatically require sign-in.
4. Make the resource request using the returned access token after the credential transaction has completed. If Zoom explicitly identifies that access token as invalid or expired, return HTTPException(403, detail='Zoom authorization required.') directly. Do not refresh again, retry the resource request, or delete credentials solely because of this resource response. Classify token rejection using the resource endpoint's documented status/error fields; a generic 400/401/403 is insufficient. Permission, scope, rate-limit, transport, and server errors retain their appropriate controlled handling.
5. On 403 with the exact detail Zoom authorization required., the frontend starts Zoom authorization. connect_zoom exchanges the new code and verifies /users/me before acquiring database locks. It then locks the verified identity group, upserts the actor, updates shared tokens, commits, and releases the locks before reporting success. The frontend may then start a new resource request.

Database locks are transaction-scoped: commit, rollback, or cancellation cleanup releases them. There is no persistent lock flag to disable, and no lock is held while the user signs in. Existing credentials can remain after resource-token rejection until reauthorization replaces them; later resource attempts may return the same authorization-required 403. The initial connection /users/me verification retains its existing controlled error contract because it precedes credential persistence.


### load_zoom_meeting_candidates — core/utils/zoom/zoom.py

- **Inputs:** client; usable access_token; entered zoom_number.
- **Modifies:** GET every page of /v2/users/me/meetings for the connected host's unexpired scheduled entries. Match by a nonempty pmi when present, otherwise id. For each matching fixed-time recurring series, GET /v2/meetings/{api_meeting_id} to read occurrences. No database writes and no separate host-ID comparison.
- **Output:** Candidate dictionaries ordered by scheduled start, containing title from Zoom's topic, start_time, zoom_number, api_meeting_id, and nullable occurrence_id. Only concrete future scheduled times and available occurrences qualify. Exclude instant, no-fixed-time, past, and deleted entries. Empty candidates produce controlled 422 at the handler.

The list may include live entries even under an upcoming filter; explicitly compare each scheduled time with datetime.now(UTC). Treat Zoom's timezone-aware dates as instants rather than local naive times. Preserve occurrence IDs as strings. A PMI entry is not additionally matched by its API id. Return selection identifiers to the check frontend, but keep normal meeting display limited to the existing visible Zoom number.

### load_zoom_registration_meeting — core/utils/zoom/zoom.py

- **Inputs:** client; access_token; issuer_user_id; selected zoom_number, api_meeting_id, and optional occurrence_id.
- **Modifies:** GET /v2/meetings/{api_meeting_id}, supplying occurrence_id as a query parameter when present. Do not list all user meetings again. Compare host_id with issuer_user_id from check_zoom_access and verify the submitted number using pmi when present, otherwise id.
- **Output:** Exactly one verified future scheduled entry with current scheduled_time and join URL. A missing, unavailable, deleted, past, unscheduled, or ambiguous result returns controlled 422.

When occurrence_id is absent, the presence of an occurrences field is sufficient to reject with 422 requiring selection, even if the array is empty or has one item. When present, require the selected occurrence to be represented by the response. Use fresh Zoom schedule/link information rather than trusting the earlier check response. Do not save Zoom's topic over the frontend title.

### load_zoom_past_session — core/utils/zoom/zoom.py

- **Inputs:** client; usable access_token; actual uuid.
- **Modifies:** GET /v2/past_meetings/{uuid}. Encode the UUID as a path component and double encode when Zoom requires it for leading slash or double-slash UUIDs. Do not use the scheduled meeting-detail endpoint.
- **Output:** Validated actual-session dictionary containing uuid, id, host_id, start_time, and end_time. Calling handlers compare the actual UUID, Zoom number, and connected issuer_user_id. Translate provider and malformed-response failures through the resource error policy; never log raw responses or credentials.

### load_zoom_past_sessions — core/utils/zoom/zoom.py

- **Inputs:** client; access_token; issuer_user_id; registered zoom_number.
- **Modifies:** GET /v2/past_meetings/{zoom_number}/instances, then use load_zoom_past_session for every returned actual UUID to obtain both times and verify host and number. Do not limit selection to the latest session or infer occurrence IDs.
- **Output:** Native session dictionaries with uuid, start_time, end_time ordered by actual start time; only sessions belonging to the connected Zoom host and registered number qualify. An empty list is valid. Do not return partial results as a complete successful list if a required provider lookup fails.

### load_zoom_meeting_summary — core/utils/zoom/zoom.py

- **Inputs:** client; usable access_token; verified actual uuid.
- **Modifies:** GET /v2/meetings/{uuid}/meeting_summary using the same UUID encoding rule.
- **Output:** Summary dictionary for that UUID; the handler validates nonblank summary_content after association so content failures record transcript error. Reject a mismatched response UUID. Confirmed unavailability is controlled 503; explicit access-token rejection is authorization-required 403; timeout is 504 and unmatched provider failures are controlled 502. Finalize the exact provider response matches before runtime implementation.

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

### handle_check_zoom_meeting — POST /zoom/meeting/check

- **Inputs:** Request only; shared envelope user_id and args.zoom_number. Require a positive 64-bit meeting number, excluding Boolean. The frontend submits a number without display spaces.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/check; call check_zoom_access and load_zoom_meeting_candidates using the returned access token. No organization permission lookup, meeting insertion, or explicit host comparison after the host-specific list.
- **Output:** HTTP 200 with a meetings collection of title, start_time, zoom_number, api_meeting_id, and nullable occurrence_id candidates; multiple candidates are valid. No eligible candidate returns controlled 422. Never expose credentials or raw provider fields.

### handle_add_zoom_meeting — POST /zoom/meeting/add

- **Inputs:** Request only; shared envelope user_id and args containing org_id, meeting_visibility as all or executives, nonblank title, positive 64-bit zoom_number and api_meeting_id, and optional nonempty string occurrence_id. Trim the title's outer whitespace, preserve case, and impose no new length limit.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/add. Verify current Executive/Leader membership, call check_zoom_access, and verify the selection with load_zoom_registration_meeting. Before insertion, lock the organization using existing lock_organization and recheck current membership and pending duplication inside the final write transaction. Insert through insert_zoom_meeting. The Zoom call occurs outside the organization write transaction.
- **Output:** HTTP 201 with the internal meeting_id after commit. Invalid arguments, unavailable selection, or insufficient organization authority return controlled 422. Another pending row for the same org_id and zoom_number returns controlled 409, including a concurrent insertion rejected by the named partial unique index.

Do not create a meeting in Zoom. The title is always frontend-defined. The current Zoom user ID is the id from /users/me, not its account_id. check relies on the host's list; add explicitly verifies host_id against check_zoom_access's issuer_user_id. Neither registration stores an additional host-ID column.

### handle_zoom_meeting_sessions — POST /zoom/meeting/sessions

- **Inputs:** Request only; normal user_id/args envelope with org_id and internal meeting_id. Validate supported integer IDs using existing conventions.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/sessions. Verify current Executive/Leader membership and meeting ownership using existing organization/meeting helpers. Call check_zoom_access for the caller and load_zoom_past_sessions with the registration's stored meeting_zoom_number. Do not insert or update meeting or transcript state.
- **Output:** HTTP 200 with sessions containing uuid, start_time, and end_time in actual-start order. Empty sessions is valid; invalid organization authority or unavailable meeting is controlled 422. Provider failures keep the controlled Zoom error policy.

### handle_zoom_meeting_transcript — POST /zoom/meeting/transcript

- **Inputs:** Request only; normal user_id/args envelope with org_id, internal meeting_id, and nonempty uuid string. Current Executive or Leader authority in that organization is required.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/transcript. Verify meeting ownership and caller role, then call check_zoom_access. Use the returned issuer_user_id from the caller's credential association, not account_id or a frontend host ID. Fetch load_zoom_past_session and require its UUID, host_id, and numeric id to match the selected UUID, connected user, and stored Zoom number. A mismatch returns controlled 422 without changing the registration.
- **Output:** Empty HTTP 204 after verified association, successful summary/file retrieval, and ready-status commit. No credentials or transcript content in the response.

After successful Zoom verification, lock the organization using the existing mutation convention, recheck current Executive/Leader membership and selected meeting ownership, and call associate_zoom_meeting_session in one transaction. Commit the selected UUID and actual start before asking for summary content. This records happened even if no summary has been produced yet. Recheck the selected row under that transaction rather than applying verification to a different/deleted meeting.

Use check_zoom_access before summary retrieval, reusing the valid token through its normal fast path or refreshing if it reached the one-minute boundary. Confirm the current issuer_user_id still matches the verified host; do not retrieve with a newly changed connection belonging to another host. Then call load_zoom_meeting_summary for the selected actual UUID.

After association, require a nonblank string summary_content, preserving its original text. Resolve TRANSCRIPT_DIRECTORY under core/ when relative; missing/blank configuration is controlled 500. Write UTF-8 {meeting_id}.md directly inside that directory, using a temporary file and atomic replacement. Use asyncio.to_thread for the blocking filesystem operation, following the existing summary reader. Do not add a per-meeting storage helper, external dependency, queue, or organization subdirectory.

Only this selected meeting is processed; do not use load_zoom_session_meetings or bulk-update other rows with the UUID. After saving the file, perform the single selected ready-status update in one transaction and commit before 204. Preserve summary_status, scheduled time, title, and other meeting rows.

Every manual request runs regardless of current transcript_status, allowing initial retrieval, replacement, and retry through the same API. There is no strict request-arrival ordering guarantee. A successful authorized selection may replace a previously associated UUID with another verified session of the same host and number.

Keep the former webhook storage error rules for this one meeting: after verified association, invalid/blank summary_content returns 400 and attempts transcript_status error; confirmed not-yet-available summary returns 503 and attempts error; filesystem/configuration/database failures return 500 and attempt error. Provider failures use controlled 403/502/504 as applicable and also attempt error after association. Roll back any failed status transaction before the separate error transaction. Failure to record error must not hide the original controlled failure or be reported as success. Preserve actual_time and meeting_zoom_uuid when retrieval fails.

A file replaced before a later status failure may remain. Do not roll it back or delete it. A later request can replace it and restore ready; a previously ready row can become error after a failed retry. Cancellation propagates rather than being translated into successful receipt; filesystem operations already running in a thread may finish after the request is cancelled. No cross-request file/database publication guarantee or cancellation rollback is added.

## Meeting resource error decisions still required before runtime work

The fixed local API outcomes are specified above. Finalize the small endpoint-specific response mapping for missing meetings, invalid occurrence selections, insufficient Zoom permissions, and explicit access-token rejection before implementing Zoom resource calls. Include past-session lookup and confirmed missing/not-yet-available summary responses in that mapping; the manual summary-unavailable outcome is 503 after verified happened-state commit. Do not infer a token rejection from every 400, 401, or 403, and do not apply the token-exchange invalid_grant table to meeting APIs. Keep the approved 403 authorization-required path, controlled 422 for a verified unavailable selection, 502 for unrecognized/unusable upstream responses, and 504 for timeouts.

## HTTP responses and frontend behavior

| Situation | Status | Response |
| --- | --- | --- |
| Callback success or user denial | 302 | Fixed iOS redirect with encoded protocol values |
| Connection saved | 204 | Empty body |
| Meeting check succeeds | 200 | meetings candidates with Zoom title, scheduled start, number, API ID, and nullable occurrence ID |
| Meeting registration commits | 201 | Internal meeting_id |
| Manual session list | 200 | sessions with uuid, start_time, and end_time; empty list is valid |
| Selected meeting transcript saved | 204 | Empty after file replacement and ready-status commit |
| UUID, host, or registered Zoom number mismatch | 422 | Controlled validation failure before association |
| Missing/non-string/blank summary_content after association | 400 | Attempt error status; retain UUID and actual_time |
| Confirmed unavailable summary | 503 | Attempt error status; retain happened state for later manual retry |
| Manual file/configuration/database failure | 500 | Controlled failure and best-effort error state |
| No eligible match, invalid occurrence selection, or insufficient organization authority | 422 | Controlled selection/permission explanation |
| Another pending registration in the organization uses the same Zoom number | 409 | Controlled duplicate-registration explanation |
| Missing credentials, definitively rejected refresh token, or explicit resource access-token rejection | 403 | detail: Zoom authorization required. |
| Invalid/expired authorization code | 422 | detail: Zoom authorization code is invalid or expired. |
| Invalid callback | 422 | detail: Invalid Zoom authorization callback. |
| Missing/invalid args.code | 422 | detail: code must be a nonempty string. |
| Invalid common envelope or unknown actor | 400/422 | Existing shared-verifier explanations and ordering |
| Actor deleted before credential persistence | 422 | detail: User not found. |
| Upstream service/transport failure or unusable response | 502 | detail: Unable to communicate with Zoom. |
| Upstream timeout | 504 | detail: Zoom request timed out. |
| Missing backend configuration, classified OAuth client/request configuration error, or unexpected internal failure | 500 | detail: Internal server error. |

Error JSON contains only a string detail. The frontend starts or restarts Zoom authorization for 403 with the exact explanation Zoom authorization required. It offers a new authorization attempt after an invalid code. A 502/504 is an operation failure, not evidence that the user must authorize again. Keep callback denial in the app flow rather than calling /zoom/connect with an absent code. No duplicate-Zoom-account 409 remains in this design.

The calling Zoom operation owns its normal success response. check_zoom_access does not return a standalone success status or send an access token to the frontend.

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
| 8 | Meeting schema and current meeting reads | UUID is nullable/nonunique; new registration IDs are stored; partial pending uniqueness uses org_id and meeting_zoom_number with actual_time null; existing has_happened derivation and read permissions remain intact |
| 9 | Registration lookup helpers and check/add handlers | Paginated host list and recurring expansion select future entries; direct add verifies host, selection, title, fresh schedule/link, and current organization authority; duplicate races become 409 |
| 10 | Manual past-session lookups and sessions route | Current Executive/Leader authority; connected host and stored number filter; actual UUID/start/end list without mutation |
| 11 | Verified session association and summary request | Transcript route calls check_zoom_access, verifies selected UUID/host/number, commits happened state, then fetches summary by UUID |
| 12 | Manual file replacement and status/error transaction | Only selected meeting is written; all transcript states permit retry; file precedes ready commit; failures preserve verified session association |
| 13 | Configuration/API/database documentation | Document the six active routes, past-session scopes, paid host setup, core-relative transcript directory, and deprecated webhook design |

Use existing pytest/pytest-asyncio and native PostgreSQL support for meaningful implementation checks. Use controlled generated token/code values and mocked httpx responses, never real credentials in fixtures. Verify transactional rollback of upsert plus shared update, shared deletion surviving the returned 403, and preserved credentials on provider failure. With two native database connections, verify that group refreshes wait for the existing transaction and exchange its replacement refresh token, deleted rows produce 403, unrelated identities do not block each other, and locks remain held during the mocked refresh call. Concurrent initial connection/reconnection remains an accepted limitation, not a guaranteed serialization case. Include boundary checks at more than, exactly, and less than one minute remaining. Check that explicit refresh exchanges even an unexpired or concurrently replaced token, using the latest refresh token under the lock. Assert that both access and refresh helpers return access_token and issuer_user_id together. Future resource callers must distinguish token rejection from permission and transport failures. Verify callback denial/encoding and metadata-only logging without codes or tokens. Real OAuth testing uses user-provisioned environment settings without displaying secrets. No tests are added by writing this plan.

Schema changes remain explicit through create.sql/psql; do not silently recreate a deployed database or run schema setup at startup. Existing databases require a separately reviewed additive application of the agreed table/index definition, without deleting data. Run the existing regression checks when implementing shared-verifier, lifespan, or launcher changes. Do not claim skipped/native-database cases passed.

## Deferred work and known limitations

Manual listing and selection replace automatic event association and periodic polling. Session verification uses the connected caller's actual Zoom user ID and registered number; no exact recurring occurrence or scheduled-PMI mapping is inferred. The frontend chooses the intended actual session. Only the selected internal meeting ID is changed, even when other organizations share the number or UUID.

The verified session association commits before summary retrieval, so happened can be true while transcript_status is pending or error. No summary may have been generated. A later authorized manual request can retrieve or replace the transcript using the same API. File replacement and the status transaction remain separate: files can remain after failure, and overlapping requests have no guaranteed arrival ordering. Do not add a queue, recovery daemon, or filesystem rollback.

Keep the accepted credential connection/reconnection limits. Later task/Ingenious-summary processing, artifact cleanup/retention, and publication remain deferred. Meeting resource error-response matching remains a prerequisite. Do not add live test history to these documents.

## Deprecated webhook design

Retained for reference only. These functions and routes are not part of the active manual MVP, its route registration, configuration requirements, or implementation steps. Their all-UUID fan-out and number-based automatic association must not be applied to manual requests. The former IP-only addresses remain unverified against Zoom's domain-name requirement; free DNS, tunnels, and managed OAuth are deferred ideas.

#### Deprecated: complete_zoom_meetings — core/utils/db/meetings.py

- **Inputs:** connection; zoom_number; actual session uuid; actual start_time.
- **Modifies:** Check whether meeting_zoom_uuid already records this session. If recorded, change nothing. Otherwise UPDATE all rows whose meeting_zoom_number matches and actual_time IS NULL, setting meeting_zoom_uuid and actual_time together. This changes the derived has_happened value to true. Do not restrict by org_id, registrant, host, API ID, or occurrence.
- **Output:** Updated meeting IDs, or an empty list for an already recorded UUID or no pending match. Caller owns transaction completion and returns the same empty 204 for these outcomes.

Use one caller-owned transaction for duplicate detection and the bulk update. Existing pending rows may be locked in meeting_id order and rechecked after waiting to avoid replacing an association completed by an overlapping delivery. Do not add an application guard, advisory lock, notice table, or missing-row reservation for this workflow.

#### Deprecated: load_zoom_session_meetings — core/utils/db/meetings.py

- **Inputs:** connection; actual session uuid.
- **Modifies:** Read all rows matching meeting_zoom_uuid, ordered by meeting_id. Return every match regardless of actual_time or transcript_status.
- **Output:** Meeting row dictionaries sufficient to identify each internal meeting_id. No organization permission filtering applies to this verified provider event.

#### Deprecated: parse_zoom_webhook — core/utils/verify/verify.py

- **Inputs:** Request; backend-supplied fixed operation name. Read ZOOM_WEBHOOK_SECRET_TOKEN from the environment.
- **Modifies:** Read the original bytes once. Generate a request-local correlation ID and safe operation metadata. Verify x-zm-request-timestamp and x-zm-signature against an HMAC-SHA256 digest of the version, timestamp, and original body, with the v0 protocol prefix and constant-time comparison. Do not reserialize JSON for signature verification. Reject missing/malformed signature headers and expired timestamps with controlled 401; use a five-minute request-age boundary. Decode and validate the JSON object only after authentication.
- **Output:** Verified event dictionary. Malformed JSON or missing required event fields returns controlled 400; missing server secret returns generic 500. No frontend user_id/args envelope, actor lookup, access-token request, or durable request record.

Both routes use this parser and their own event-name/field validation. Only backend-selected operation names, request ID, arrival time, numeric response status, and exception class may enter webhook logs. Do not log raw bytes, parsed payloads, transcript text, signature headers, challenge values, secrets, or original provider content in exceptions. Translate expected parsing, filesystem, and database failures to controlled HTTP errors before the shared unexpected-error formatter can retain sensitive values.

For endpoint.url_validation, require payload.plainToken as a nonempty string. Each handler returns HTTP 200 with plainToken and encryptedToken, where encryptedToken is the hexadecimal HMAC-SHA256 of plainToken using the webhook secret. This is the only ordinary protocol response that is not empty 204. The challenge does not access the database or write transcript files. See [Zoom webhook verification and validation](https://developers.zoom.us/docs/api/webhooks/).

#### Deprecated: handle_zoom_end_meeting — POST /webhook/zoom/end_meeting

- **Inputs:** Request only; verified meeting.ended event. Require payload.object.id as the Zoom number, uuid as a nonempty actual-session identifier, and start_time as a valid timezone-aware datetime. Accept Zoom's documented decimal string meeting-number representation and normalize to a positive bigint. Ignore host_id/end_time for matching and persistence.
- **Modifies:** parse_zoom_webhook with fixed operation webhook/zoom/end_meeting. Handle the validation challenge; acknowledge unrelated authenticated event names without mutation. For meeting.ended, use complete_zoom_meetings in one database transaction to associate the session with all matching pending registrations. Do not call check_zoom_access or any Zoom meeting lookup.
- **Output:** Empty HTTP 204 after commit for updates, already recorded UUIDs, or no pending match. Signature/timestamp errors return 401, malformed relevant fields 400, and database failures controlled 500. Never acknowledge a failed transaction as success.

Match solely by Zoom number. Different organizations may have selected different occurrences or scheduled PMI entries. Accept that the next actual session can complete those pending rows regardless of scheduled time. Completed rows stay unchanged. Detect an already stored session UUID before it could complete a newer registration. New sessions after a restart have their own UUIDs and can complete newly added pending registrations. An unseen delayed event or unrelated session may still match; no time window or scheduled-occurrence reconstruction is added.

#### Deprecated: handle_zoom_meeting_summary — POST /webhook/zoom/meeting_summary

- **Inputs:** Request only; verified meeting.summary_completed event. Require payload.object.meeting_uuid as a nonempty session identifier. The content source is payload.object.summary_content, a nonblank string containing Markdown.
- **Modifies:** parse_zoom_webhook with fixed operation webhook/zoom/meeting_summary. Handle the challenge and acknowledge unrelated authenticated events without mutation. Read all meeting IDs matching meeting_uuid through load_zoom_session_meetings. Apply no has_happened, transcript_status, host, organization, meeting-number, or occurrence filter. If none match, change nothing and return 503.
- **Output:** Empty HTTP 204 only after every required file copy is replaced and all selected rows are committed as transcript_status ready. Use the failure handling below for all other outcomes. No tokens or summary text are returned.

Read TRANSCRIPT_DIRECTORY from the environment and resolve a relative value against core/ derived from the source location, never the working directory. Missing/blank configuration is controlled 500; do not select a fallback directory or read .env. Preserve the configured directory's existing access model; do not expose it as a public static mount.

After UUID matching, validate summary_content. Preserve its content, using whitespace stripping only to reject blank input. In the handler, use a for loop over the selected meeting IDs to write UTF-8 Markdown files named {meeting_id}.md directly under that directory. Use standard-library pathlib and temporary files plus atomic replacement within the target directory. Create the configured directory if needed. Do not add a per-meeting transcript-storage function, organization subdirectories, or raw-UUID paths.

Finish every file write before opening the success write transaction. In one transaction, call set_zoom_transcript_status for all selected IDs with ready, check the affected count, and commit before returning. Do not set summary_status ready: that means later Ingenious summary generation and task processing, not Zoom content arrival.

Every delivery is processed again, whether current transcript_status is pending, ready, or error. Do not compare summary modification times or skip duplicate notifications. Arrival order determines retained content. Each organization-owned meeting gets a separate physical copy, even when content and UUID are identical. Concurrent delivery ordering beyond the completed file/database sequence is not strengthened by a queue or application lock.

After selecting the meeting IDs, validation, filesystem, and persistence failures attempt to mark every selected row transcript_status error in one separate transaction. Roll back any failed success transaction before attempting the error write. Missing/non-string/blank content returns controlled 400 after error recording; file/configuration/database/unexpected processing failures return controlled 500. If error recording also fails, preserve the original controlled failure and do not claim that error status was stored. Cancellation propagates through normal cleanup, rather than being converted into a success.

Files already replaced may remain after later failure. The database remains authoritative: a saved file alone is not received/ready. Do not roll back successful filesystem replacements or delete earlier copies. Later deliveries can overwrite the same paths and attempt the complete database update again. This also applies when a failed delivery overwrites a previously ready transcript or changes its status to error.

## Excluded design choices


### Zoom setup and authorization

- Decided to not use an admin-managed or server-to-server account-wide connection for this per-user feature.
- Decided to not use PKCE or a public client ID in the agreed backend-held-secret authorization flow.
- Decided to not require each user to create a Zoom app, configure a callback address, or supply their own client ID and secret.
- Decided to not require a purchased domain for development when a publicly trusted IP certificate is available.
- Decided to not implement certificate issuance or renewal scheduling ourselves; Certbot handles those jobs, and our custom hook only deploys renewed files and restarts the backend.
- Decided to not treat Local Test availability as proof that the backend or its certificate is ready.
- Decided to not publish the Zoom app merely to test with users eligible for Local Test.
- Decided to not store app client secrets in Credentials or expose app secrets or user tokens to the frontend.
- Decided to not use the iOS return address as ZOOM_REDIRECT_URL during token exchange.
- Decided to not treat the callback as a token-delivery endpoint; token responses return directly to the backend's outbound request.
- Decided to not let callback query parameters select the code-only test user or provide a default test user when configuration is missing.
- Decided to not treat an empty state as permission to use the code-only testing branch.
- Decided to not implement a new Ingenious sign-in system or create Zoom accounts as part of account connection.

### Credential storage and refresh

- Decided to not reject different Ingenious users merely because they connect the same Zoom identity.
- Decided to not add a separate credential-row ID, organization owner, scope, updated_at, refresh-token expiration, connection-status field, or raw provider-response field.
- Decided to not implement other issuers merely because issuer is stored as text.
- Decided to not obtain the Zoom user ID again during ordinary token reuse or refresh.
- Decided to not update the database when simply reusing an existing valid token.
- Decided to not wait until the exact expiration time; the chosen refresh boundary is one minute before expiration.
- Decided to not use the earlier proposed 30-second refresh boundary.
- Decided to not refresh only the caller's row while leaving other users of the same Zoom identity with old tokens.
- Decided to not skip saving a successful token response merely because the refresh-token string is unchanged.
- Decided to not use an application-wide async guard or an advisory lock for Zoom credential changes.
- Decided to not lock only the caller's row when several users share the same Zoom identity.
- Decided to not use FOR UPDATE as the initial refresh lock; FOR NO KEY UPDATE is the agreed mode.
- Decided to not build coordination for a missing-row first connection or concurrent reauthorization in this MVP.
- Decided to not retain rejected shared refresh credentials after the accepted definite rejection; delete them before returning 403.
- Decided to not delete credentials for configuration errors, ambiguous responses, rate limits, or temporary failures.
- Decided to not infer shared deletion from HTTP status alone or from numeric-only OAuth errors.
- Decided to not implement the earlier refresh-and-retry behavior after a resource API rejects an access token; the current choice is authorization-required 403 without deleting solely for that response.
- Decided to not reuse another caller's replacement as a shortcut inside an explicitly requested refresh; each admitted refresh uses the current locked refresh token and exchanges it.
- Decided to not add automatic token-exchange retries, a background refresh schedule, a live validity probe on every call, crash recovery, or attempts to undo remote token issuance.
- Decided to not add connection-status, disconnect, or token-revocation APIs in the connection/access work.

### Meeting registration

- Decided to not register past meetings, instant meetings, or no-fixed-time rooms through these upcoming-registration APIs.
- Decided to not return deleted recurring occurrences as selectable candidates.
- Decided to not add a second explicit host comparison inside check after selecting from the connected host's meeting list.
- Decided to not match a PMI-based list entry additionally by its API ID when the input is the invitation number.
- Decided to not assume the user-facing meeting number always equals the API meeting ID.
- Decided to not exclude every PMI-based meeting; scheduled PMI entries with concrete future times remain supported.
- Decided to not expect every meeting to have an occurrence ID, or use an occurrence ID alone without its parent API meeting ID.
- Decided to not repeat the user's complete meeting-list lookup in add when a direct selected-meeting lookup can verify the selection.
- Decided to not allow an omitted occurrence ID when the returned meeting contains the occurrences field, even when only one occurrence remains.
- Decided to not save the Zoom title as the user's Ingenious meeting title or replace the user-defined title after Zoom changes its topic.
- Decided to not accept blank user-defined titles, lowercase them, or impose the earlier rejected 30-character title limit.
- Decided to not treat check as a reservation or require a later add to use stale Zoom time or join-link information.
- Decided to not require a known actual-session UUID at advance registration.
- Decided to not prevent separate organizations from registering the same scheduled meeting or actual session.
- Decided to not permit two pending rows with the same org_id and zoom_number, even when they select different API meeting IDs or occurrences.
- Decided to not retain the earlier API-meeting/occurrence uniqueness rule as the registration duplicate rule.
- Decided to not enforce one pending Zoom number globally across organizations or across host/user identities.
- Decided to not keep global meeting-UUID uniqueness or deduplicate transcript files across organizations.

### Deprecated ended-meeting and summary webhooks

- Decided to not receive Zoom event notifications at /oauth/zoom/callback or /zoom/connect.
- Decided to not use the earlier single /zoom/webhook route; the two chosen routes are /webhook/zoom/end_meeting and /webhook/zoom/meeting_summary.
- Decided to not fetch or refresh a host access token merely to receive or verify a webhook.
- Decided to not store an additional Zoom host ID on meetings or compare the ended event's host against Credentials.
- Decided to not reconstruct scheduled PMI entries or recurring occurrences through additional Zoom API lookups when handling an ended event.
- Decided to not require an occurrence ID in an ended webhook or match ended registrations by api_meeting_id, occurrence_id, or scheduled UUID.
- Decided to not restrict ended-event matching by scheduled time, require exact start-time equality, or select the closest scheduled occurrence.
- Decided to not update only one organization's pending row when several organizations registered the event's Zoom number.
- Decided to not let a duplicate ended event for an already recorded UUID complete a newer pending registration.
- Decided to not mark a transcript received from meeting.ended; that event records session identity and actual start time.
- Decided to not require has_happened true in the summary handler; matching meeting_zoom_uuid is sufficient.
- Decided to not match a summary by Zoom number as a fallback when its UUID has no matching row.
- Decided to not acknowledge an unmatched summary as successful or store an unmatched transcript separately; return 503 and leave meeting states unchanged.
- Decided to not skip summary notifications because transcript_status is ready, pending, or error.
- Decided to not process summary notifications only once or leave automatic redelivery recovery exclusively to a manual-retry API.
- Decided to not compare summary modification times to reject older deliveries; later-arriving content may overwrite earlier content.
- Decided to not fetch summary content again through /meetings/{meetingId}/meeting_summary in this webhook handler.
- Decided to not substitute legacy summary fields or empty content for a missing, non-string, or blank summary_content.
- Decided to not share one transcript file across meeting IDs or place copies in organization-specific subdirectories.
- Decided to not use a raw Zoom UUID as a filename; each file uses the internal meeting_id.
- Decided to not introduce a separate function that stores one meeting's transcript; the handler writes all copies in a for loop.
- Decided to not commit successful transcript state per meeting or before every required file copy is written.
- Decided to not treat a file left behind after a database failure as successful transcript arrival.
- Decided to not roll back or remove earlier file copies when a later file write or database update fails.
- Decided to not add a durable notice table, outgoing-work record, worker, or queue to these direct webhook handlers.
- Decided to not mark the separate summary_status ready merely because Zoom's summary was stored as the transcript.
- Decided to not record failure as a successful empty 204 or promise an error-status write when the database is unavailable.

### Manual session selection and transcript retrieval

- Decided to not implement or register the deprecated webhook routes, parser, subscriptions, or automatic ended-session association in the manual MVP.
- Decided to not require a purchased domain, tunnel service, managed OAuth service, or webhook secret for these manual APIs.
- Decided to not run periodic polling or a background synchronization worker.
- Decided to not choose the newest or closest session automatically; the frontend supplies an explicitly selected actual UUID.
- Decided to not accept a selected UUID without rechecking its host and Zoom number through Zoom's past-meeting details.
- Decided to not use account_id in place of the caller's issuer_user_id or store an additional Zoom host-ID field.
- Decided to not let ordinary members select sessions or retrieve/replace transcripts.
- Decided to not mark a meeting happened during sessions listing or before verification in transcript retrieval.
- Decided to not wait for successful summary storage before recording that a verified session happened.
- Decided to not clear the verified UUID or actual time merely because summary retrieval or file storage fails.
- Decided to not fan out a manual selection or transcript replacement to other meeting IDs, organizations, or rows sharing a UUID.
- Decided to not skip manual requests because the transcript is already ready or error.
- Decided to not roll back a completed file replacement when a later database status update fails.
- Decided to not implement downstream task processing or mark the separate summary_status ready in this retrieval API.

### Logging and later pipeline work

- Decided to not use the full cloud-recording audio transcript as the source; use Zoom's meeting summary while keeping Ingenious's transcript naming.
- Decided to not use recording.transcript_completed or require cloud_recording:read:meeting_transcript for this summary-based source.
- Decided to not keep a Requests table or move raw request arguments into logs as its replacement.
- Decided to not log codes, state, tokens, secrets, prompts, raw Zoom responses, callback query strings, or redirect response addresses.
- Decided to not parse a Zoom webhook through the frontend user_id and args parser.
- Decided to not trust a webhook body before signature verification.
- Decided to not add task matching, evidence storage, embeddings, grounded answers, or a separate Ingenious-generated summary to these webhook handlers.
- Decided to not include transcript, summary, or processing-artifact cleanup and retention in this registration milestone; their rules remain part of later work.
