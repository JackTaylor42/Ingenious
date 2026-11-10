# Zoom connection, meeting registration, transcript retrieval, and summary extraction implementation plan


## Scope and authority

Implement the final decisions in [zoom_description.md](zoom_description.md): account connection, access checking, meeting registration, manual actual-session selection, retrieval of Zoom Meeting Summary with AI Companion as the transcript, and manual extraction into topics, decisions, people, and new tasks. The transcript-retrieval API supplies source-download retry; the separate POST /meetings/summary retries extraction while summary_status is pending or error. Retain the former webhook design as deprecated reference only; do not implement or register it in this MVP. Existing connection and token-refresh contracts remain unchanged.

User-approved Marketplace testing extension (2026-11-06): a callback with code and no state exchanges the code and persists credentials for the existing Ingenious user selected by server-only ZOOM_TEST_USER_ID. There is no default; this deployment explicitly selects user 1. Callbacks carrying state retain the iOS forwarding contract. This supersedes the earlier callback-only forwarding/no-SQL restriction for the code-only branch. No frontend implementation or schema change is added.

Extend the backend with GET /oauth/zoom/callback, POST /zoom/connect, POST /zoom/meeting/check, POST /zoom/meeting/add, POST /zoom/meeting/sessions, and POST /zoom/meeting/transcript. Manual operations require current Executive/Leader authority and the caller's usable Zoom connection. They update only the selected organization-owned meeting, without automatic polling or automatic downstream processing. Add the separately approved POST /meetings/summary for explicit frontend-triggered extraction and new task creation; it uses the stored transcript and requires no Zoom access.

The decisions confirmed during the Zoom design discussion govern this extension. They replace the earlier exclusion of Zoom connection APIs in [information_description.md](information_description.md) and the environment-only credential rule only for user-issued OAuth tokens. Zoom app credentials remain environment-only. [Request parsing and logging](request_logging.md) removes Requests, gives Messages direct user ownership, and replaces request auditing with metadata-only logging. With Credentials and Sessions added, the resulting schema has nine tables. Organization and chat contracts remain unchanged except for reusable prompt/tool selection in model construction. The manual extraction extension adds meeting-sourced initial task histories and replaces the explicitly listed meeting summary/read fields; task ownership, latest-state ordering, and existing manual editing remain intact.

Use Python 3.12+, FastAPI, the existing async psycopg pool, plain parameterized SQL, httpx.AsyncClient, and standard-library URL handling. Add no dependencies, provider classes, DTOs, ORM, service layers, background jobs, or migration runner. SQL helpers take caller-owned connections and perform database work only. Handlers and Zoom support functions own network calls, reasoning, connection contexts, and transaction completion.

Implemented runtime: request logging, Credentials, OAuth callback/connect, Zoom access/refresh helpers, shared HTTP-client lifespan, safe launcher logging, all four registration/manual APIs, their separate meeting guard, and their SQL/provider helpers. core/db/create.sql creates the final meeting schema directly. POST /meetings/summary, reusable model prompt/tool selection, meeting-sourced task insertion, and the new summary-reader shapes are implemented. Live reconstruction and deployment are explicit maintenance; execution results belong in core/test/validation.md.

## Folder and function ownership

| File | Responsibility |
| --- | --- |
| core/main.py | Preserve the six implemented Zoom routes and resources; register POST /meetings/summary separately; retain the existing transcript-only meeting guard |
| core/handlers/zoom.py | Callback/connect, check/add, manual sessions/transcript handlers; own validation, selected-session association, file replacement, and transaction completion |
| core/utils/zoom/zoom.py | Existing connection/access helpers; registration lookups; load_zoom_past_session, load_zoom_past_sessions, load_zoom_meeting_summary; controlled Zoom requests |
| core/utils/db/credentials.py | load_credential, lock_issuer_credentials, upsert_credential, update_issuer_credentials, and delete_issuer_credentials; parameterized SQL only |
| core/utils/verify/verify.py | parse_api_request for all active frontend calls; webhook parser retained only in the deprecated design |
| core/utils/db/meetings.py | Existing meeting helpers, including load_zoom_meeting and set_zoom_transcript_status; set_meeting_summary_status for extraction |
| core/db/create.sql | Fresh schema with Credentials, complete meeting identifiers, nullable/nonunique UUID, and named pending partial unique index |
| core/bin/start.sh, core/bin/start_local.sh | Prevent access logs from retaining OAuth callback query strings |
| core/implementation/database.md | Record current fresh-creation schema and shared-token rules; distinguish source schema from live deployment |
| core/API usage.md | Distinguish the six implemented Zoom routes from POST /meetings/summary and its meeting-read changes; no standalone access-check endpoint |
| core/README.md | Keep implemented route status and the manual extraction extension explicit |

Use the existing namespace-package layout without __init__.py or re-exports. Database modules import neither handlers nor utils.zoom.zoom. Zoom support never imports handlers or main. Reuse session verification through parse_api_request and main.process_api_http_error; check_user remains for the configured code-only callback. No save_request function or Requests audit module is reused; request_logging.md specifies their removal. Reuse the common error formatter. No additional parser is required by the manual MVP. The retained Zoom signature parser is deprecated.

## Configuration and frontend boundary

| Setting | Meaning |
| --- | --- |
| ZOOM_CLIENT_ID | Zoom application's client ID |
| ZOOM_CLIENT_SECRET | Backend-only Zoom application's client secret |
| ZOOM_REDIRECT_URL | Full HTTPS backend callback URL, with path /oauth/zoom/callback |
| ZOOM_TEST_USER_ID | Optional server-only existing Ingenious user ID for code-only Marketplace testing; no default |
| ZOOM_WEBHOOK_SECRET_TOKEN | Deprecated webhook-only setting; not required by the manual MVP |
| TRANSCRIPT_DIRECTORY | Transcript destination and extraction source, resolved under core/ for a relative setting; one {meeting_id}.md file for each selected internal meeting |
| SUMMARY_DIRECTORY | Extraction output directory; resolve relative settings under core/ and write {meeting_id}.json |

The submission tool uses fixed core/data/tmp/summary/{submitted_meeting_id}.json; it adds no temporary-directory environment variable.

The existing launcher exports these settings; application code never reads .env. Validate required settings before making an exchange or refresh request. Missing or blank OAuth configuration returns 500 naming only the missing environment variable, never its value. The configured redirect URL is assumed valid; no additional URL validation is performed. Recognized client/request configuration errors return 500 with Invalid Zoom client request. Chat startup does not require Zoom credentials to be configured.

Use Zoom's user-managed General App and confidential-client authorization-code flow, without PKCE. The client ID identifies the app; only the client secret stays on the backend. The same ZOOM_REDIRECT_URL must be registered in Zoom's OAuth Redirect URL and allow list, used by the iOS authorization request, and supplied by the backend during code exchange. Use development credentials for Local Test. Trusted HTTPS is already deployed on the development server; callback implementation remains separate from that certificate setup.

The iOS application owns opening Zoom authorization through ASWebAuthenticationSession, generating and retaining state, validating the returned state, submitting the code to /zoom/connect, and displaying the result. Its fixed return URI is ingenious://oauth/zoom/callback. The backend callback forwards the authorization result to that URI; it does not authenticate the user or validate frontend-owned state. The app must verify state before submitting the code.

All frontend Zoom calls require an Authorization Bearer application ticket matching top-level user_id. parse_api_request commits session authentication/refresh before endpoint arguments, provider calls, or domain actions; a later Zoom failure does not undo the refresh. A request already admitted may finish after logout/replacement login. Both browser callback branches remain separate and ticket-free: stateful forwarding and code-only ZOOM_TEST_USER_ID connection. No organization membership, role, or visibility is involved in these user-owned credentials. Registration separately requires current Executive/Leader membership in the selected organization.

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
| created_at | timestamptz | DEFAULT clock_timestamp(); most recent connection/reconnection time for this user/issuer row |

PRIMARY KEY (user_id, issuer) permits one external account per issuer for each Ingenious user. Do not add uniqueness on (issuer, issuer_user_id): different Ingenious users may connect the same Zoom identity. Add credentials_issuer_user_idx on (issuer, issuer_user_id) for shared token updates and deletion. No surrogate credential ID, org_id, scope, updated_at, refresh_token_expires_at, connection-status column, or raw provider-response column is added.

Each user separately authorizes their connection. A matching external ID does not create a connection for another Ingenious user automatically. A successful connect upserts only the actor's association and updates credentials of all already-associated users of that Zoom identity in the same transaction. Reconnection may replace the actor's previous Zoom identity; it does not change other users' identity associations. Reset the reconnecting row’s created_at on conflict. Shared token updates preserve the timestamps of other matching rows. After deletion, later authorization inserts a new row with a new created_at.

Each matching identity group must hold the same access token, refresh token, and access-token expiration after a committed mutation. Account deletion cascades only that user's credential rows; it neither revokes Zoom tokens nor deletes other users' connections.

User-issued tokens are deliberately persisted here. App client secrets are not. Never put actual credentials in SQL setup, fixtures, comments, logs, documentation, or responses.

### meetings changes

Keep the existing organization ownership, historical user_id, title, visibility, scheduled_time, and independent transcript/summary status fields. Map public zoom_number to the existing meeting_zoom_number column; do not rename that column or change existing meeting-read response names gratuitously.

| Column or rule | Implementation |
| --- | --- |
| meeting_zoom_uuid | Nullable text; remove global UNIQUE so pending registrations need no UUID and organizations may share a session UUID |
| meeting_zoom_number | Existing bigint; public zoom_number uses this value |
| zoom_occurrence_id | Nullable text; public occurrence_id uses this value without numeric/date conversion |
| actual_time | Existing nullable timestamptz; null until manual transcript selection verifies the session's actual start_time |
| has_happened | Preserve the existing derived value actual_time IS NOT NULL; do not add a second stored Boolean |
| Pending uniqueness | meetings_pending_org_zoom_number_unique on (org_id, meeting_zoom_number), restricted to actual_time IS NULL |
| UUID lookup | No separate UUID-only index in the manual MVP; active mutations identify rows by internal meeting ID and organization |

The partial unique index is the final registration duplicate rule. Manual association also rejects reuse of an actual UUID by a different meeting in the same organization. It replaces proposed uniqueness on API meeting/occurrence or a global pending Zoom number. Translate only that index's UniqueViolation to controlled HTTP 409. Completed historical rows do not prevent another pending registration. Different organizations may select different occurrences of the same number, and each organization's manual selection independently completes its selected row. Enforce the same-organization actual-UUID check in the short association transaction under the existing organization lock; no new schema constraint or UUID-only index is added.

An insertion saves the verified scheduled entry, selected occurrence, fresh scheduled time and join URL, frontend title, org_id, actor user_id, and meeting_visibility. Start actual_time and meeting_zoom_uuid null, with transcript_status and summary_status pending. Preserve the existing user-defined title throughout manual session association and transcript retrieval.

The user-approved prototype setup reconstructs the database using the existing explicit delete/create SQL workflow. core/db/create.sql declares the complete current schema directly, including nullable zoom_occurrence_id, and nullable/nonunique meeting_zoom_uuid. No legacy data conversion, historic identifier backfill, conflict-resolution code, or additional schema-update program is required. Reconstruction discards existing database records, including stored Zoom connections; users connect again afterward. Database reconstruction is explicit maintenance, never automatic application startup behavior.

## Shared credentials, ordering, and transaction boundaries

Zoom can invalidate older tokens when the same Zoom user authorizes the same application again. Consequently matching credential rows are copies of one current token pair, not independent grants managed by Ingenious. New authorization and successful refresh both replace every matching row. See [Zoom OAuth errors](https://developers.zoom.us/docs/integrations/oauth-error-messages/) and [concurrent logins](https://developers.zoom.us/docs/integrations/oauth/#supporting-concurrent-logins).

Use SELECT ... ORDER BY user_id FOR NO KEY UPDATE to lock every existing credential row matching (issuer, issuer_user_id) before refresh. Lock the group directly, not the caller's row first: different Ingenious users must acquire the shared rows in the same order. Ordinary reuse of a token with more than one minute remaining does not acquire these row locks or call Zoom. There is no application-owned Zoom credential guard; the independent meeting retrieval guard below does not coordinate tokens.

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

The implemented parse_api_request follows [request_logging.md](request_logging.md), retaining its one-argument signature, envelope checks, and centralized bearer authentication. The old parse_api_input name is no longer used. Generate a string request_id at entry and attach it to request.state for correlation; do not allocate it through SQL.

For the matched backend route zoom/connect, log only the generated request ID, operation, verified user ID, and arrival timestamp. Return the original args in memory for handler validation and exchange. Never log the authorization code, arbitrary extra fields, or frontend state. The same metadata-only rule applies to other frontend APIs; no Zoom-only audit exception or save_request call remains. Invalid codes may produce controlled error logs but never a Requests row.

The GET callback does not use this verifier: its state branch has no Ingenious actor ID, its code-only branch uses the configured test actor, and its code is carried in the query string. Its handler generates local correlation metadata and logs only the fixed callback operation, never query values. The sessions and transcript APIs also use parse_api_request using the matched backend route for logging. The separate signature-first webhook workflow is deprecated.

### lifespan and route registration — core/main.py

Preserve the existing HTTP-client context in lifespan without altering pool, runner, or chat-guard behavior. Preserve the existing meeting_guards mapping for implemented transcript retrieval. Preserve the six implemented Zoom registrations and register POST /meetings/summary directly with app.add_api_route. Keep OAuth callback, frontend registration, transcript retrieval, and extraction as separate handlers. The extraction extension adds no new guard or shared transcript/extraction coordination. Do not register the deprecated webhook routes. Reuse the existing HTTP error handler and generic unexpected-error middleware. Register handlers accepting Request only so framework validation does not echo OAuth query values.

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
- **Modifies:** INSERT the connection with ON CONFLICT (user_id, issuer) DO UPDATE for issuer_user_id, access_token, refresh_token, and access_token_expires_at. Use the database default for created_at on insert and set created_at = EXCLUDED.created_at on conflict. Other users sharing the issuer identity retain their existing timestamps.
- **Output:** None. Caller owns the transaction with the following shared update.

### update_issuer_credentials — core/utils/db/credentials.py

- **Inputs:** connection; issuer; issuer_user_id; tokens.
- **Modifies:** UPDATE access_token, refresh_token, and access_token_expires_at on every row matching that issuer and external user ID; preserve all associations and created_at values.
- **Output:** Affected row count.

### delete_issuer_credentials — core/utils/db/credentials.py

- **Inputs:** connection; issuer; issuer_user_id.
- **Modifies:** DELETE every matching credential row. Used only for a definitively rejected current refresh token in the same transaction that acquired the group row locks.
- **Output:** Affected row count. Do not delete Users, Messages, or unrelated credential groups.

### load_zoom_meeting — core/utils/db/meetings.py

- **Inputs:** connection; internal meeting_id.
- **Modifies:** Read one meeting by its primary key, including org_id, meeting_zoom_number, meeting_zoom_uuid, actual_time, transcript_status, and summary_status. Do not require frontend org_id or decide caller permissions.
- **Output:** Native meeting row or None. The manual handlers use org_id for their existing membership/leader lookup and inspect summary_status alongside that access check.

### insert_zoom_meeting — core/utils/db/meetings.py

- **Inputs:** connection; org_id; user_id; title; meeting_visibility; verified zoom_number, nullable occurrence_id, scheduled_time, and join URL.
- **Modifies:** INSERT one pending meeting using the existing columns and the new Zoom identifiers; rely on the pending partial unique index for the final duplicate check.
- **Output:** New integer meeting_id through RETURNING. The handler translates the specific duplicate-index violation after rollback.

### associate_zoom_meeting_session — core/utils/db/meetings.py

- **Inputs:** connection; org_id; internal meeting_id; verified actual uuid and start_time.
- **Modifies:** In the caller's organization-locked transaction, first check for another row with the same org_id and meeting_zoom_uuid, excluding this meeting_id and without filtering by file statuses. On a conflict, change nothing. Otherwise UPDATE only the selected organization's meeting, setting meeting_zoom_uuid, actual_time, and transcript_status pending together. Preserve scheduled_time, title, ownership, and separate summary_status. The existing derived has_happened becomes true.
- **Output:** None for a conflicting meeting; otherwise the affected row count. The handler maps None to controlled 409 with Zoom session is already assigned to another meeting in this organization. It owns the permission recheck and transaction, and verifies the selected row still exists before commit.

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

The private _exchange_zoom_refresh_token(client, refresh_token) performs only the OAuth HTTP exchange. It uses HTTP Basic client authentication and form data grant_type=refresh_token and refresh_token, never query parameters. It reads ZOOM_CLIENT_ID and ZOOM_CLIENT_SECRET; no redirect URI is needed. Capture datetime.now(UTC) immediately before the request. Return a complete validated token dictionary, or None for the accepted HTTP 400 invalid_grant rejection match below. Configuration errors return 500, unmatched responses/transport failures 502, and timeouts 504. Cancellation propagates. No profile lookup.

Code exchange and refresh both require nonempty access/refresh tokens and positive integer expires_in. Persist all three fields even when the refresh-token string is unchanged. Keep the two HTTP exchanges direct without a grant_type-dispatching wrapper.

## OAuth token error classification

Apply these exact matches only to POST https://zoom.us/oauth/token. Match HTTP status and the top-level error string, never reason text. Code exchange and refresh keep separate functions and their existing transaction ownership.

| Upstream match | exchange_zoom_code | _exchange_zoom_refresh_token |
| --- | --- | --- |
| HTTP 400 and error equals invalid_grant | Controlled 422: Zoom authorization code is invalid or expired. | Return None; refresh_zoom_tokens commits shared deletion, then raises authorization-required 403 |
| HTTP 400 and error equals invalid_client or unsupported_grant_type | Controlled 500: Internal server error.; preserve credentials | Same |
| Every other error status/body, non-JSON/non-object response, or malformed success | Controlled 502: Unable to communicate with Zoom.; preserve credentials | Same |
| Network timeout | Controlled 504: Zoom request timed out.; preserve credentials | Same |
| Other transport failure | Controlled 502; preserve credentials | Same |

The reason field is diagnostic provider prose, not part of classification and never returned or logged. HTTP 401 invalid_request, invalid_scope, unauthorized_client, numeric-only token errors, and other unrecognized responses use the same 502 fallback. Do not keep legacy reason-specific matches. Only the accepted HTTP 400 invalid_grant match authorizes shared refresh-credential deletion.

A token success still requires HTTP 200, a JSON object without error, both nonempty token strings, and a positive integer expires_in excluding Boolean. Keep configuration validation, timeout/transport boundaries, expiry calculation, cancellation propagation, and commit-before-error behavior. These are not additional provider error cases.

The /users/me profile API is a separate response format: HTTP 401 with integer code 124 returns controlled authorization-required 403 without deleting credentials. Other profile errors remain 502, timeout 504, and successful identity validation is unchanged. Never reuse the profile's numeric code rule for token exchange or infer authorization failure from all 401 responses.

### load_zoom_user_id — core/utils/zoom/zoom.py

- **Inputs:** client; newly issued access_token.
- **Modifies:** GET https://api.zoom.us/v2/users/me with Authorization: Bearer. The Zoom app needs the user-level user:read:user scope. No database work.
- **Output:** Nonempty string id from a successful JSON object. HTTP 401 with integer code 124 returns fixed authorization-required 403 without deleting credentials. Missing/invalid identity or other upstream failure returns fixed 502; timeout returns 504. Never store the profile response or use email as the identity.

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
4. Make the resource request using the returned access token after the credential transaction has completed. For the meeting/session/summary APIs, any upstream HTTP 401 returns controlled 403 with Zoom authorization required. directly. Do not refresh again, retry the resource request, or delete credentials solely because of this response. Use only HTTP status and the failed step for the remaining meeting-resource classification below; do not inspect provider codes or messages.
5. On 403 with the exact detail Zoom authorization required., the frontend starts Zoom authorization. connect_zoom exchanges the new code and verifies /users/me before acquiring database locks. It then locks the verified identity group, upserts the actor, updates shared tokens, commits, and releases the locks before reporting success. The frontend may then start a new resource request.

Database locks are transaction-scoped: commit, rollback, or cancellation cleanup releases them. There is no persistent lock flag to disable, and no lock is held while the user signs in. Existing credentials can remain after resource-token rejection until reauthorization replaces them; later resource attempts may return the same authorization-required 403. The initial connection /users/me verification uses the observed 401/code 124 authorization-required rule and otherwise retains controlled 502/504 failures; it precedes credential persistence.


### _load_zoom_scheduled_meeting — core/utils/zoom/zoom.py

- **Inputs:** client, access_token, issuer_user_id, zoom_number, optional occurrence_id.
- **Modifies:** GET /v2/meetings/{zoom_number}, using occurrence_id only when supplied. Reject settings.use_pmi, mismatched host/number, unsupported meeting types, and deleted selections. No top-level PMI-field checks are added.
- **Output:** The validated meeting object. Missing meeting/occurrence and unavailable selections return 422; Zoom token rejection returns 403; timeout returns 504; malformed/provider failures return 502.

### load_zoom_meeting_candidates — core/utils/zoom/zoom.py

- **Inputs:** client, access_token, issuer_user_id, zoom_number.
- **Modifies:** Call _load_zoom_scheduled_meeting to retrieve the requested meeting directly. Reject settings.use_pmi. Check the connected host, meeting number, scheduled type, and deletion state. For fixed-time recurring meetings, use the returned occurrences; no schedule-list pagination or second expansion request.
- **Output:** Future candidates ordered by start_time, each with title, start_time, zoom_number, and nullable occurrence_id. Only available recurring occurrences with a nonempty ID qualify. A one-time meeting yields at most one candidate. The handler returns 422 if none qualify.

### load_zoom_registration — core/utils/zoom/zoom.py

- **Inputs:** client, access_token, issuer_user_id, zoom_number, optional occurrence_id.
- **Modifies:** Call _load_zoom_scheduled_meeting with the selected occurrence query parameter. Fixed-time recurring meetings require an occurrence ID; one-time meetings reject one. Require a future scheduled time and usable join URL.
- **Output:** zoom_number, occurrence_id, scheduled_time, and join_url. The handler supplies the frontend title, organization, actor, and visibility to the insert query. No separate API meeting identifier is required.

### load_zoom_past_session — core/utils/zoom/zoom.py

- **Inputs:** client; usable access_token; actual uuid.
- **Modifies:** GET /v2/past_meetings/{uuid}. Encode the UUID as a path component and double encode when Zoom requires it for leading slash or double-slash UUIDs. Do not use the scheduled meeting-detail endpoint.
- **Output:** Validated actual-session dictionary containing uuid, id, host_id, start_time, and end_time. Calling handlers compare the actual UUID, Zoom number, and connected issuer_user_id. Translate provider and malformed-response failures through the resource error policy; never log raw responses or credentials.

### load_zoom_past_sessions — core/utils/zoom/zoom.py

- **Inputs:** client; access_token; issuer_user_id; registered zoom_number.
- **Modifies:** GET /v2/past_meetings/{zoom_number}/instances with from/to dates for the one-month UTC window ending now. Filter the returned actual start timestamps to that window before using load_zoom_past_session for each eligible UUID to obtain both times and verify host and number. Do not limit selection to the latest session or infer occurrence IDs.
- **Output:** Native session dictionaries with uuid, start_time, end_time ordered by actual start time; only sessions belonging to the connected Zoom host and registered number qualify. An empty list is valid. Do not return partial results as a complete successful list if a required provider lookup fails.

### load_zoom_meeting_summary — core/utils/zoom/zoom.py

- **Inputs:** client; usable access_token; verified actual uuid.
- **Modifies:** GET /v2/meetings/{uuid}/meeting_summary using the same UUID encoding rule.
- **Output:** Summary dictionary for that UUID; the handler validates nonblank summary_content after association so content failures record transcript error. Reject a mismatched response UUID. HTTP 404 is 422 with Zoom summary is unavailable.; HTTP 401 is authorization-required 403; timeout is 504 and other error/unusable responses are 502 with Unable to retrieve Zoom summary. Do not inspect provider numeric codes or messages.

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
- **Modifies:** Await parse_api_request(request), which verifies the user and logs safe request metadata without args. Validate code. Call connect_zoom with the pool/client, verified actor, and original code; it owns the shared exchange, identity lookup, and credential transaction. Return only after it commits. Failed exchange or identity lookup performs no local credential mutation. Reconnection resets the actor row's created_at and preserves the timestamps of other matching users. Concurrent authorization before the identity is locked remains the accepted MVP limitation.
- **Output:** Empty 204 after successful commit. The response never contains tokens, the authorization code, a profile, or a credential row. Failures use the shared controlled detail response.

### handle_check_zoom_meeting — POST /zoom/meeting/check

- **Inputs:** Request only; shared envelope user_id and args.zoom_number. Require a positive 64-bit meeting number, excluding Boolean. The frontend submits a number without display spaces.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/check; call check_zoom_access and load_zoom_meeting_candidates using the returned access token. No organization permission lookup or meeting insertion. The direct lookup verifies host_id against the connected Zoom identity.
- **Output:** HTTP 200 with a meetings collection of title, start_time, zoom_number, and nullable occurrence_id candidates; multiple candidates are valid. No eligible candidate returns controlled 422. Never expose credentials or raw provider fields.

### handle_add_zoom_meeting — POST /zoom/meeting/add

- **Inputs:** Request only; shared envelope user_id and args containing org_id, meeting_visibility as all or executives, nonblank title, positive 64-bit zoom_number, and optional nonempty string occurrence_id. Trim the title's outer whitespace, preserve case, and impose no new length limit.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/add. Verify current Executive/Leader membership, call check_zoom_access, and verify the selection with load_zoom_registration. Before insertion, lock the organization using existing lock_organization and recheck current membership and pending duplication inside the final write transaction. Insert through insert_zoom_meeting. The Zoom call occurs outside the organization write transaction.
- **Output:** HTTP 201 with the internal meeting_id after commit. Invalid arguments, unavailable selection, or insufficient organization authority return controlled 422. Another pending row for the same org_id and zoom_number returns controlled 409, including a concurrent insertion rejected by the named partial unique index.

Do not create a meeting in Zoom. The title is always frontend-defined. The current Zoom user ID is the id from /users/me, not its account_id. Both check and add verify host_id against check_zoom_access's issuer_user_id through the shared scheduled-meeting lookup. Neither registration stores an additional host-ID column.

## Meeting retrieval guard and authorization boundary

Add app.state.meeting_guards as a separate process-local mapping from internal meeting_id to the request's correlation ID, following the existing chat guard ownership pattern. It does not share keys or ownership with app.state.chat_guards and does not reserve a user/chat guard.

POST /zoom/meeting/transcript validates the common envelope and meeting ID, then reserves that meeting before its permission/summary checks, Zoom verification, association, file write, and final success/error handling. A conflicting request returns HTTP 409 with Transcript retrieval is already in progress. Different internal meeting IDs remain independent, including registrations in different organizations referring to the same Zoom session.

Release the meeting guard in finally on every exit, including validation failure and cancellation. If a blocking file operation has started through asyncio.to_thread, keep the guard until that operation has actually finished; cancellation must not expose the same file to another request while the old write is still running. Do not hold an open database transaction across the Zoom requests merely to retain this guard.

Load the selected meeting by internal ID, derive org_id from that row, and check the caller's position in that organization. For transcript retrieval, inspect summary_status during the same access check: ready means Ingenious summary generation and task processing completed, and returns 409 with Meeting has already been processed. before any association/status/file changes. Pending or error summary states remain eligible. The session-list API is read-only and needs the role check but not a retrieval guard or processed-meeting mutation check.

Keep permission checks before processing and the association write using the existing organization mutation convention. Do not add another permission check at file publication or ready/error updates. A request already admitted and associated may finish after demotion/removal; this timing limitation is accepted for the MVP. Meeting/organization deletion can still make a later database update fail and uses ordinary failure handling.

The process-local guard supports the single-process MVP. Do not claim cross-worker coordination or add a distributed/advisory/database lock held through the entire retrieval.

### handle_zoom_meeting_sessions — POST /zoom/meeting/sessions

- **Inputs:** Request only; normal envelope user_id and args.meeting_id, a supported internal integer ID. No frontend org_id, Zoom number, host ID, or UUID is required.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/sessions. Load the meeting by internal ID to obtain org_id and its stored Zoom number; verify the caller is currently Executive or Leader in that organization. Call check_zoom_access and load_zoom_past_sessions with the stored number and returned issuer_user_id. Do not insert or update meeting/transcript state.
- **Output:** HTTP 200 with sessions containing uuid, start_time, and end_time in actual-start order. Empty sessions is valid. Invalid authority/unavailable local meeting is controlled 422. Do not add a current-selected UUID or selected flag to the response or normal meeting reads.

The time window begins on the first day of the previous month at the current UTC time of day and ends at request time. January rolls back to December of the previous year. Supply Zoom's supported from/to dates and filter exact actual start timestamps against that window before expanding details, so date rounding cannot include an out-of-window instance. Do not fetch details for older sessions. Do not default to the newest or closest session or infer occurrence IDs.

### handle_zoom_meeting_transcript — POST /zoom/meeting/transcript

- **Inputs:** Request only; normal envelope user_id with args.meeting_id and nonempty args.uuid. The frontend does not supply org_id.
- **Modifies:** parse_api_request with fixed operation zoom/meeting/transcript. Acquire the separate meeting guard. Load the meeting to obtain org_id, zoom_number, and summary_status; verify Executive/Leader authority there and reject summary_status ready with controlled 409 before changing anything.
- **Output:** Empty HTTP 204 after verified association, successful summary/file retrieval, and ready-status commit. Apply the shared HTTP-status-only meeting-resource mapping and local failure rules. No credentials or transcript text in the response.

Call check_zoom_access for the caller. Use its issuer_user_id from that caller's Credentials association, not account_id, a frontend host ID, or the historical registrant's connection. Fetch load_zoom_past_session for the selected actual UUID. Verify its returned UUID, host_id, and meeting number against the selection, connected user, and registered number. A mismatch returns 422 with Zoom meeting is unavailable. before changing the registration.

Before association, check whether another meeting in the same organization already stores the selected actual UUID. Exclude the selected internal meeting_id from this check. If a different row matches, return 409 with Zoom session is already assigned to another meeting in this organization. Leave both meetings, transcript statuses, and files unchanged; do not fetch the summary. Check all matching rows regardless of transcript_status or summary_status, including a row whose retrieval failed after association. A retry on the same internal meeting and reuse in a different organization remain allowed.

In the short association transaction, acquire the existing lock_organization row lock before the duplicate read and retain it through the association commit. This serializes competing association checks in the same organization even when their meeting guards differ. Do not hold this lock during Zoom calls or file writes. Save meeting_zoom_uuid, actual_time, and transcript_status pending together for this one internal meeting_id. Use the existing organization mutation convention and verify the selected row still exists. This sets the derived has_happened true. Commit before requesting the summary; unavailable/failed retrieval does not undo the verified UUID or actual time. Reset pending on each admitted retrieval, including a session change, so the previous file is not presented as the newly selected session's ready transcript.

Use check_zoom_access before summary retrieval; its valid-token path is a local reuse, while its normal expiry boundary may refresh. Require the connected issuer_user_id still to match the verified host. Fetch load_zoom_meeting_summary by actual UUID and verify its response UUID. Require summary_content to be a nonblank string and preserve its original text.

Resolve TRANSCRIPT_DIRECTORY against core/ when relative. Missing/blank configuration is controlled 500. Save UTF-8 {meeting_id}.md directly inside the directory through a temporary file and atomic replacement using blocking filesystem work offloaded with asyncio.to_thread. Hold the meeting guard until any in-flight write has completed. Do not add a per-meeting storage wrapper, organization subdirectory, worker, or dependency.

After the file is saved, update this selected meeting's transcript_status to ready in one transaction; check the affected row count and commit before 204. Preserve scheduled time, title, and summary_status. Do not fan out to other records sharing the number or UUID. No extra current-permission check is added at final publication or error recording.

Pending/error transcript states and an existing ready transcript may all be retried while summary_status is not ready. A different valid actual UUID can replace the association under the same guard. Once summary_status is ready, retrieval/replacement is rejected rather than invalidating existing generated summaries or task provenance. No downstream processing is added here.

After association, missing/non-string/blank summary_content returns controlled 400 and attempts transcript error status. Summary-endpoint HTTP 404 returns 422 with Zoom summary is unavailable. and attempts error while preserving happened state. Other provider errors use the resource table and attempt transcript error after association. File/configuration/database failures return controlled 500. Roll back failed success writes before attempting error status in a separate transaction. Error-recording failure must not hide the original controlled failure or imply that error was saved.

Files replaced before a later status failure may remain; no filesystem rollback or deletion is required. A later permitted manual retry can replace the same path and restore ready. Cancellation propagates with guard cleanup only after outstanding filesystem work finishes. The database is the authority for the request's transcript readiness. This guard does not promise atomic file/database publication across process crashes or multiple backend workers.

## Meeting resource error classification

For meeting, occurrence, past-instance, past-session, and summary requests, classify errors by upstream HTTP status and the current operation only. Do not inspect Zoom's numeric code or message. Keep token exchange's separate status/error-string contract above.

| Upstream outcome and step | Local result |
| --- | --- |
| HTTP 401 from any resource endpoint | 403 with Zoom authorization required. |
| HTTP 404 during meeting lookup or past-session verification | 422 with Zoom meeting is unavailable. |
| HTTP 400 or 404 during occurrence-specific lookup | 422 with Zoom meeting is unavailable. |
| HTTP 404 during summary lookup after session verification | 422 with Zoom summary is unavailable. |
| Successful past-instance response with no entries | 200 with an empty sessions collection |
| Other upstream error statuses or unusable response bodies | 502 with a fixed explanation naming the failed step |
| Network timeout | 504 with Zoom request timed out. |
| Other transport failure | 502 with the step-specific explanation |

Use Unable to retrieve Zoom meeting., Unable to list Zoom sessions., Unable to retrieve Zoom session., and Unable to retrieve Zoom summary. as the fixed 502 details for the respective operations. Never copy upstream messages, bodies, tokens, or returned URLs into replies or logs.

Summary unavailable does not assert that it is still processing or will eventually appear. It may never have been generated. Keep the verified happened state and attempt transcript error status; the user may manually retry the same endpoint. No 503 is used merely because a summary is absent. Local invalid arguments, authority failures, response identity mismatches, and missing/blank summary content retain their explicit local validation outcomes; they are not provider error classification.

HTTP-status-only matching deliberately combines different Zoom causes sharing that status into one step-specific explanation. A resource HTTP 401 requires reauthorization without forced refresh, resource retry, or credential deletion. The initial connection profile lookup retains its already implemented 401/integer code 124 handling; do not confuse that existing helper with these planned meeting-resource classifiers.

## Manual summary extraction implementation

This extension is implemented, including required frontend timezone, backend-derived local-date model input, and the broader task-grouping prompt. Register POST /meetings/summary separately from the six implemented Zoom routes. It processes the full stored Zoom summary, called the transcript, into Ingenious topics, decisions, people, and new tasks. [The complete design and approved prompt](zoom_description.md#manual-summary-extraction-post-meetingssummary) govern it. No schema change is required; execution and deployment evidence is recorded in core/test/validation.md.

### Function ownership and reuse

| File | Function or change |
| --- | --- |
| core/main.py | Import handle_generate_meeting_summary and register POST /meetings/summary with successful status 204; preserve existing resources and guards |
| core/handlers/meetings.py | New handle_generate_meeting_summary; own input/authority checks, transcript and submitted-file reads, result validation, visibility filtering, final-file save, transactions, failure status, and requested-temp cleanup |
| core/utils/harness/summary.py | New run_summary_agent and native summary_submission tool; keep the fixed extraction prompt here |
| core/utils/harness/agent.py | Reuse build_agent with configurable prompt/tools, preserving existing chat defaults and provider/client construction |
| core/utils/db/tasks.py | Existing insert_task; new insert_meeting_snapshot for meeting-sourced complete history rows |
| core/utils/db/meetings.py | Existing load_zoom_meeting and set_zoom_transcript_status; new set_meeting_summary_status |
| core/utils/db/members.py | Reuse list_organization_members and list_organization_members |
| core/utils/harness/runners.py | Reuse order_runners and the already loaded configuration |
| core/utils/information/meetings.py | Change load_meeting_summary to the four-field artifact/person/skipped-task shapes; retire filter_not_applied's old diagnostics contract |
| core/utils/db/tasks.py and core/handlers/meetings.py | Include current assignee person objects in the existing linked-task query and consume them in meeting reads, without per-task name queries |
| core/implementation/information.md and information_description.md | Replace old error_reason/string-people/general-diagnostic contracts with the implemented extraction/read contracts |

Add exactly five functions: handle_generate_meeting_summary, run_summary_agent, summary_submission, insert_meeting_snapshot, and set_meeting_summary_status. Reuse the existing namespace layout and dependencies. Keep one-use JSON validation, person mapping, task partitioning, and file operations inline. SQL functions perform SQL only, take caller-owned connections, and never commit or raise business HTTP errors. Existing insert_manual_snapshot remains the manual-edit function; it explicitly writes editor and a null meeting_id, so it is not the meeting-source writer.

### Records and artifact formats

| Record | Required fields |
| --- | --- |
| summary_submission arguments and temporary JSON | meeting_id integer; topics and decisions string lists; people_mentioned organization user-ID list; tasks list |
| Proposed task | task_name nonblank string; overview string grounded in the source; to_dos string list; assignees organization user-ID list; due_date YYYY-MM-DD string or null |
| Stored person | user_id, user_name, first_name, last_name from the validated roster |
| Final summary JSON | topics string list, decisions string list, people_mentioned stored-person list, not_applied skipped-task list; no other top-level fields |
| Skipped task in final JSON and meeting read | task_name string, due_date date string or null, assignees stored-person list; no IDs or status |

Lists may be empty. Required scalar fields remain typed even when the associated list is empty. Use only actual integer user IDs, not Boolean or numeric-string substitutions. Decode and validate submitted dates to Python datetime.date before SQL; serialize final-file dates as YYYY-MM-DD. Require args.timezone as a nonblank valid IANA name. Resolve it with standard-library zoneinfo.ZoneInfo; missing/invalid values return controlled 422 before model execution or file/status mutations, without a fallback timezone. Convert the stored timezone-aware actual_time to this zone, extract its date, and pass that meeting_date to the model as YYYY-MM-DD. Do not pass a UTC timestamp for the model to convert. Keep actual_time and PostgreSQL date storage unchanged, and add no timezone column or dependency.

Applicable tasks inherit the meeting's org_id and meeting_visibility and always begin incomplete. Each receives a new task_id and a complete meeting-sourced history row. Do not read existing tasks for matching. PostgreSQL already stores due_date as date and to_dos as text[]; decisions remain a string list in JSON. No schema change, new task status, table, index, or migration is required.

Read the transcript from the environment-configured TRANSCRIPT_DIRECTORY/{meeting_id}.md. Use fixed core/data/tmp/summary/{submitted_meeting_id}.json for tool output and SUMMARY_DIRECTORY/{requested_meeting_id}.json for final output. Resolve relative directory configuration under core/, independent of the launch directory; use the existing launcher environment, not application .env reads. Use standard pathlib/json and asyncio.to_thread for blocking filesystem work. Keep the model call outside database connections/transactions. Temporary-file cleanup only targets the requested meeting-ID file at the end.

### handle_generate_meeting_summary — core/handlers/meetings.py

- **Inputs:** FastAPI Request; frontend envelope user_id with args.meeting_id and required args.timezone. Validate the internal ID using existing integer bounds and require a nonblank valid IANA timezone name, rejecting missing/non-string/unknown/invalid names with 422 and no status/file mutations. No org_id, UUID, precomputed meeting date, prompt, member list, or provider override is consumed.
- **Output:** Empty HTTP 204 after complete storage and ready-status commit. Reuse common envelope errors, controlled authority/unavailable responses, processed-meeting 409 with Meeting has already been processed., and the shared unexpected-error formatter. No frontend SSE or returned model text is added.
- **Workflow:** Follow the exact ordered calls below; keep validation and response assembly in this handler.
- **Modifies:** Only this meeting's transcript availability status when its source is unavailable, or its summary status, final summary file, and newly created tasks/histories. Do not change the meeting's selected UUID, times, title, transcript content, other meetings, chat history, or credentials.

1. Call parse_api_request(request), then validate args.meeting_id and resolve required args.timezone using zoneinfo.ZoneInfo. Perform no model call or status/file write for invalid input.
2. In a read connection, call load_zoom_meeting(connection, meeting_id). Derive org_id, actual_time, meeting_visibility, and statuses from this row. The existing SQL function returns the complete meeting despite its Zoom-specific name; do not add a second loader or rename it for this use.
3. Call list_organization_members(connection, org_id, [user_id]); require current Executive/Leader authority. Reject summary_status ready before any model/file/task mutation. Only pending/error summary states are eligible.
4. Require transcript_status ready. Pending/error source states reject without status mutations. Read the full source file. If it is missing or unreadable, call set_zoom_transcript_status(connection, [meeting_id], error) in a committed status transaction, leave summary_status unchanged, and return failure before running the model.
5. Convert the stored aware actual_time to the validated request timezone and extract meeting_date; use the historical timezone rules at the meeting instant, not the caller's current fixed offset. Call list_organization_members(connection, org_id) for the roster. Release database connections, then call run_summary_agent with configured runners, full transcript, internal meeting ID, local meeting_date, and roster ID/name fields. The model receives the ISO calendar date only, not the original UTC start timestamp.
6. After successful model completion and no tool error, read data/tmp/summary/{requested_meeting_id}.json under core/. Require the file and validate its root, required fields, list item types, task names/content fields, and nullable dates. Do not use a prose response as a fallback.
7. Reload list_organization_members before application. Validate every people_mentioned and task-assignee ID as a current member. An invalid ID fails the whole extraction before task creation. Build person objects from this roster, never from model-supplied names. For executives-only meeting visibility, partition tasks: any task with a Member assignee goes to not_applied; unassigned and otherwise eligible tasks remain applicable. All-visible meetings permit all current members.
8. In one caller-owned database transaction, loop over applicable tasks: insert_task(connection, org_id), then insert_meeting_snapshot(connection, task_id, meeting_id, snapshot). Supply incomplete state, inherited visibility, and all five proposed task fields. Save the final four-field summary JSON, call set_meeting_summary_status(connection, meeting_id, ready), and commit. Ready is valid even with zero tasks or every task skipped for visibility. No per-task commit is allowed.
9. On model/tool/submission/validation/storage failure after source availability, roll back task/history changes and attempt set_meeting_summary_status(connection, meeting_id, error) in a separate transaction. Preserve the original failure if error recording fails. Do not route source-unavailable, input, permission, or already-processed rejection through summary-error recording.
10. In final cleanup, remove only the requested temporary file if present. Wrong-ID files may remain. Do not let cleanup hide the initiating failure; do not undo a completed database commit because cleanup fails. Return empty 204 only after the successful ready commit.

Use ordinary exception/cancellation cleanup so an interrupted request cannot commit a partial task batch; status recording is best effort when a connection remains available. Do not add detached work or promise successful status/cleanup writes after process termination.

### run_summary_agent — core/utils/harness/summary.py

- **Inputs:** configured runners, full source, internal meeting ID, timezone-converted meeting_date, and organization roster.
- **Workflow:** send the meeting ID, local date, English meeting_weekday, organization_roster, and full source in one human message. Render the roster as a prompt-text list of numeric ID: quoted full name entries; this notation is text, not a JSON array of objects. Use the username only if both personal names are absent. Build one agent with SUMMARY_PROMPT and summary_submission as its sole tool. The model extracts, matches members, resolves deadlines, groups tasks, and submits the final result in one invocation.
- **Resources:** retain the existing 120-second invocation timeout, startup fallback before progress, and client cleanup on success, failure, or cancellation. No intermediate extraction or grouping call.
- **Output:** the existing tool writes the final temporary submission; the handler validates it and retains its existing storage and error behavior.

### build_agent — existing core/utils/harness/agent.py change

Allow the caller to provide its fixed system prompt and native tool list while retaining the current defaults for chat. Keep provider-specific options and transport ownership in this existing function. Summary construction selects SUMMARY_PROMPT and summary_submission as its sole tool. Chat still uses SYSTEM_PROMPT and build_tools. Do not add an additional provider wrapper, model factory layer, shared client registry, or altered chat persistence.

### summary_submission — core/utils/harness/summary.py

- **Inputs:** meeting_id, topics, decisions, people_mentioned, tasks with the native tool schema above. The model does not supply task IDs, status, or visibility.
- **Modifies:** Create the temporary directory if necessary and write the submitted JSON under the submitted integer meeting ID. Do not bind that argument to the requested meeting ID before writing. Repeated successful calls simply overwrite the path.
- **Output:** A small native tool success result after the write, or a tool error. Do not put submitted content in the success result or logs. Do not insert tasks, validate organization membership, set statuses, or save the final artifact inside the tool.

The handler checks the requested file after model completion. No per-request directory, successful-submission counter, initial leftover deletion, or new extraction/combined transcript guard is added. Wrong-ID leftovers, stale-file reuse, same-ID overlapping submissions, and cross-ID overwrites remain accepted limitations. The existing transcript guard is unchanged and does not serialize this new endpoint.

### insert_meeting_snapshot — core/utils/db/tasks.py

- **Inputs:** caller-owned connection, generated task_id, source meeting_id, and complete snapshot containing task_name, status, task_visibility, overview, due_date, to_dos, assignees.
- **Modifies:** One tasks_history insert with meeting_id supplied and editor NULL. Let the database allocate task_history_id and task_history_ts. Keep the existing exactly-one-source constraint and source-meeting uniqueness.
- **Output:** Generated task_history_id. No commit, HTTP error, permission check, model call, task matching, or manual editor attribution.

### set_meeting_summary_status — core/utils/db/meetings.py

- **Inputs:** caller-owned connection, internal meeting_id, status pending/ready/error.
- **Modifies:** Only meetings.summary_status for the selected ID.
- **Output:** Affected row count; the handler owns interpreting an absent row and transaction completion. No file read/write, exception formatting, or commit.

### /meetings/read changes

Change load_meeting_summary to return four fields: topics and decisions string lists, people_mentioned stored-person list, and not_applied skipped-task list. Drop error_reason entirely. Preserve the existing partial-field tolerance: unavailable root/file gives four nulls, malformed individual fields become null, available empty lists remain empty, and a read never changes statuses.

Project current linked tasks from their latest snapshots and current visibility, with current assignee person objects returned by the existing task query. Remove the per-task load_people calls in this handler, not the historical-user handling or unrelated task/history endpoint calls. Retain existing task creation/update counts. The JSON stores no created tasks.

Return stored people_mentioned and skipped-task assignees directly; do not perform name lookups or old diagnostic-task authorization queries for them. Meeting-level current access still applies. Remove the old filter_not_applied behavior and its call because skipped entries have no existing task IDs to authorize; retain its existing source comments marked DEPRECATED if its code is removed. Sort skipped entries by task_name ascending with stable submission-order ties. Do not add a general diagnostic system or backward conversion of old artifacts.

### Fixed extraction prompt

Use SUMMARY_PROMPT from the approved extraction prompt section in zoom_description.md. Its rules require source-supported group deadlines, correct weekday/year alignment, accepted decisions rather than unaccepted offers, explicit alias evidence for different names, one topic for one central objective, and overview/to-do scope consistency. Prompt instructions reduce mistakes but do not guarantee calendar arithmetic; no deterministic date resolver is added by this revision. State grouping and splitting criteria directly without concrete examples or fixed category lists; the reviewed-meeting grouping table remains documentation reference only. Within one model call it selects relevant committed work and groups actions by broader project outcome, even across owners/deadlines; it uses short broad topics, excludes incidental chat, preserves concrete actions in to_dos, and resolves clear relative dates against the supplied local meeting_date. A group gets an explicit overall deadline or null; individual differing deadlines remain in to_dos. Group assignees are the combined matched responsible IDs. The existing executives-only rule skips a whole group if any assignee is a Member. Topics, decisions, and to_dos are string lists. The tool schema controls types; the backend controls authorization, membership, visibility skips, names, statuses, ownership, and transaction completion.

## HTTP responses and frontend behavior

| Situation | Status | Response |
| --- | --- | --- |
| Callback success or user denial | 302 | Fixed iOS redirect with encoded protocol values |
| Connection saved | 204 | Empty body |
| Meeting check succeeds | 200 | meetings candidates with Zoom title, scheduled start, number, API ID, and nullable occurrence ID |
| Meeting registration commits | 201 | Internal meeting_id |
| Manual session list | 200 | sessions with uuid, start_time, and end_time; empty list is valid |
| Selected meeting transcript saved | 204 | Empty after file replacement and ready-status commit |
| Manual summary extraction completes | 204 | Empty after final JSON, all applicable task histories, and summary ready commit |
| Revised extraction request has missing/blank/non-string/unknown/invalid args.timezone | 422 | Controlled timezone validation failure before model, file, or status mutations |
| Extraction finds an unavailable ready transcript file | Controlled failure | Attempt transcript_status error only; do not change summary_status or call the model |
| Extraction/model/tool/result/save failure | Controlled failure | Roll back task/history inserts; attempt summary_status error separately; no raw model/tool content |
| Meeting retrieval guard occupied | 409 | Transcript retrieval is already in progress. |
| Selected meeting has summary_status ready | 409 | Meeting has already been processed. |
| Actual UUID already belongs to a different meeting in this organization | 409 | Zoom session is already assigned to another meeting in this organization. |
| Resource lookup unavailable under the HTTP-status mapping | 422 | Zoom meeting is unavailable. |
| UUID, host, or registered Zoom number mismatch | 422 | Zoom meeting is unavailable.; no association change |
| Missing/non-string/blank summary_content after association | 400 | Attempt error status; retain UUID and actual_time |
| Summary lookup HTTP 404 after verified association | 422 | Zoom summary is unavailable.; attempt error and retain happened state |
| Manual file/configuration/database failure | 500 | Controlled failure and best-effort error state |
| No eligible match, invalid occurrence selection, or insufficient organization authority | 422 | Controlled selection/permission explanation |
| Another pending registration in the organization uses the same Zoom number | 409 | Controlled duplicate-registration explanation |
| Missing credentials, definitively rejected refresh token, or explicit resource access-token rejection | 403 | detail: Zoom authorization required. |
| Invalid/expired authorization code | 422 | detail: Zoom authorization code is invalid or expired. |
| Invalid callback | 422 | detail: Invalid Zoom authorization callback. |
| Missing/invalid args.code | 422 | detail: code must be a nonempty string. |
| Invalid common envelope or unknown actor | 400/422 | Existing shared-verifier explanations and ordering |
| Actor deleted before credential persistence | 422 | detail: User not found. |
| Token/profile service or transport failure, or unusable token/profile response | 502 | detail: Unable to communicate with Zoom. |
| Meeting-resource service/transport failure or unusable response | 502 | Fixed failed-step explanation from the meeting-resource table |
| Upstream timeout | 504 | detail: Zoom request timed out. |
| Missing backend configuration, classified OAuth client/request configuration error, or unexpected internal failure | 500 | detail: Internal server error. |

Error JSON contains only a string detail. The frontend starts or restarts Zoom authorization for 403 with the exact explanation Zoom authorization required. It offers a new authorization attempt after an invalid code. A 502/504 is an operation failure, not evidence that the user must authorize again. Keep callback denial in the app flow rather than calling /zoom/connect with an absent code. No duplicate-Zoom-account 409 remains in this design.

The calling Zoom operation owns its normal success response. check_zoom_access does not return a standalone success status or send an access token to the frontend.

## Implementation order and verification

The request-logging conversion and connection/access foundation are completed prerequisites, not work to repeat. Preserve their existing behavior and regressions. Rows 1–7 below record that foundation; rows 8–13 cover the fresh schema and implemented registration/manual runtime. Rows 14–18 cover the implemented summary extraction extension.

| Step | Work and current status | Completion condition |
| --- | --- | --- |
| 1 | Completed foundation: credentials declaration, index, and database document | With Requests removed, fresh explicit SQL setup now contains nine tables including Sessions; user deletion cascades only that user's credentials |
| 2 | Completed foundation: Five SQL helpers | Group locking orders rows by user_id; upsert resets the reconnecting row’s created_at; shared update/deletion affect only the specified issuer/identity; different users may share that identity |
| 3 | Completed foundation: Request-logging plan integration and launcher access-log changes | zoom/connect logs metadata while its handler receives the original code; no Request is inserted; callback query strings are not logged |
| 4 | Completed foundation: HTTP resource lifetime and existing Zoom network helpers | exchange_zoom_code, _exchange_zoom_refresh_token, and load_zoom_user_id work through controlled error boundaries; invalid grants are distinguished from outages and client-configuration failures |
| 5 | Completed foundation: Two handlers and explicit routes | Callback encodes values and returns 302 to the exact app URI; connect commits the actor association and shared credentials before empty 204 |
| 6 | Completed foundation: Internal check_zoom_access | Valid reuse makes no HTTP call/write; the one-minute boundary delegates to transactional refresh; explicit refresh always exchanges using the current locked token; shared update/deletion commits correctly; results pair access_token with issuer_user_id |
| 7 | Completed foundation: API/configuration documentation and development verification | Contracts describe implemented connection/access and meeting APIs; automated HTTP/SQL checks and any manual OAuth validation are reported separately |
| 8 | Fresh schema source implemented; live reconstruction requires explicit maintenance | UUID is nullable/nonunique; new registration IDs are stored; partial pending uniqueness uses org_id and meeting_zoom_number with actual_time null; existing has_happened derivation and read permissions remain intact |
| 9 | Implemented: registration lookup helpers and check/add handlers | Paginated host list and recurring expansion select future entries; direct add verifies host, selection, title, fresh schedule/link, and current organization authority; duplicate races become 409 |
| 10 | Implemented: one-month past-session listing and sessions route | Current Executive/Leader authority; connected host and stored number filter; actual UUID/start/end list without mutation |
| 11 | Implemented: meeting guard, role/processed check, duplicate-session check, association and summary request | Verify UUID/host/number; reject another meeting using that UUID in the same organization under the short organization lock; commit UUID, actual start and transcript pending before summary retrieval |
| 12 | Implemented: guarded file replacement and status/error handling | Only selected meeting is written; all transcript states permit retry while summary_status is not ready; file precedes ready commit; failures preserve verified session association |
| 13 | Documentation reconciled for implemented Zoom runtime | Document the six active Zoom routes, scopes, paid host setup, core-relative transcript directory, and deprecated webhook design |
| 14 | Implemented: reusable model construction and standalone extraction | Preserve chat defaults; summary_submission schema and fixed prompt; runner selection/client lifetime; no chat persistence or frontend SSE |
| 15 | Implemented: meeting summary status and source-history SQL | Caller-owned set_meeting_summary_status and insert_meeting_snapshot; exactly meeting_id provenance and no manual editor; no schema change |
| 16 | Implemented: POST /meetings/summary handler | Current authority/source checks, full input, requested-ID file validation, current roster checks, individual visibility skips, atomic task/history/status writes and final JSON |
| 17 | Implemented: summary and meeting-read contracts | Four artifact fields, stored people/skipped-task names, no error_reason or general diagnostics, current created-task assignees included in their existing query |
| 18 | Documentation reconciled; timezone/grouping runtime revision implemented | Required named timezone, backend-derived local date, short topics, broader grouped tasks, updated prompt/exclusions; existing runtime and historical execution evidence remain distinct |

Use existing pytest/pytest-asyncio and native PostgreSQL support for meaningful implementation checks. Use controlled generated token/code values and mocked httpx responses, never real credentials in fixtures. Verify transactional rollback of upsert plus shared update, shared deletion surviving the returned 403, and preserved credentials on provider failure. With two native database connections, verify that group refreshes wait for the existing transaction and exchange its replacement refresh token, deleted rows produce 403, unrelated identities do not block each other, and locks remain held during the mocked refresh call. Concurrent initial connection/reconnection remains an accepted limitation, not a guaranteed serialization case. Include boundary checks at more than, exactly, and less than one minute remaining. Check that explicit refresh exchanges even an unexpired or concurrently replaced token, using the latest refresh token under the lock. Assert that both access and refresh helpers return access_token and issuer_user_id together. Future resource callers must distinguish token rejection from permission and transport failures. Verify callback denial/encoding and metadata-only logging without codes or tokens. Real OAuth testing uses user-provisioned environment settings without displaying secrets. Executable unit and integration contracts are mapped to these stages in [core/test/zoom.md](../test/zoom.md). Runtime stages through 17 and the timezone/local-date and broader-grouping revisions are implemented. Unit and native integration contracts cover UTC/local midnight differences, historical daylight-saving offsets, invalid/missing timezone with unchanged statuses, date-only model input, and grouped-task persistence/visibility. Existing database date storage, pipeline lifetime, and write/error behavior are preserved. Actual execution results are recorded in core/test/validation.md; scripted provider output does not establish live model grouping or deadline arithmetic.

Use the current core/db/create.sql through the existing explicit psql setup workflow when reconstructing the prototype database. Do not add migration or backfill code, execute schema setup at startup, or silently reset an existing database. Run the existing regression checks when implementing shared-verifier, lifespan, or launcher changes. Do not claim skipped/native-database cases passed.

## Deferred work and known limitations

Manual listing and selection replace automatic event association and periodic polling. Session verification uses the connected caller's actual Zoom user ID and registered number; no exact recurring occurrence or scheduled-PMI mapping is inferred. The frontend chooses the intended actual session. Only the selected internal meeting ID is changed, even when other organizations share the number or UUID.

The verified session association commits before summary retrieval, so happened can be true while transcript_status is pending or error. No summary may have been generated. A later authorized manual request can retrieve or replace the transcript using the same API. File replacement and the status transaction remain separate: files can remain after failed database completion. The meeting guard prevents same-meeting request overlap within one backend process. Do not add a queue, recovery daemon, or filesystem rollback.

Keep the accepted credential connection/reconnection limits. Manual Ingenious-summary extraction and new-task creation are implemented as described above. Task matching, automatic processing, general artifact cleanup/retention, and publication remain deferred. Meeting resource HTTP-status mapping is decided above. Reject another internal meeting selecting an already assigned actual UUID in the same organization under the short organization lock; same-meeting retries and reuse across organizations remain allowed. Do not add live test history to these documents.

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

## Reviewed helper and summary changes

- Token exchange checks client ID, client secret, and redirect URL for missing/blank values; refresh requires only client ID and client secret. Errors name the missing variable without disclosing its value.
- Direct scheduled lookup rejects PMI only through settings.use_pmi; no top-level pmi or use_pmi checks are added.
- require_task now lives in utils/information/tasks.py; require_meeting lives in utils/information/meetings.py. access.py is removed.
- Manual snapshot preparation returns full fresh rows; explicit insert columns exclude old IDs, timestamps, and sources.
- Stored skipped tasks contain only task_name, due_date, and assignees. The reader preserves file order and requires exact person/skipped-task keys.
- Transcript retrieval and summary generation use the same meeting_id guard, independent of chat_guards.

## Excluded design choices


### Zoom setup and authorization

- Decided to not use an admin-managed or server-to-server account-wide connection for this per-user feature.
- Decided to not use PKCE or put the client secret in the frontend; use the agreed backend-held-secret authorization flow.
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
- DO NOT add a separate API meeting ID or list-based PMI matching.
- Decided to not assume the user-facing meeting number always equals the API meeting ID.
- DO NOT accept PMI meetings; reject settings.use_pmi even for a scheduled meeting.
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

### Final manual MVP exclusions

- Decided to not allow another internal meeting in the same organization to reuse an assigned actual UUID, including one retained after a failed retrieval.
- Decided to not reject the selected meeting's own UUID on retry or prohibit reuse across different organizations.
- Decided to not require frontend org_id for sessions or transcript retrieval; derive it from the internal meeting_id.
- Decided to not add a currently selected UUID or selected flag to session responses or normal meeting reads.
- Decided to not let a new selection retain the old ready transcript status; commit pending with the selected UUID and actual start time.
- Decided to not allow concurrent transcript-retrieval requests for the same internal meeting_id.
- Decided to not share the meeting guard with the chat/user guard or hold a database transaction open to retain it.
- Decided to not release the meeting guard while a started blocking file write is still running.
- Decided to not add cross-worker guard coordination or a distributed lock in the single-process MVP.
- Decided to not recheck the caller's role again at final file publication or ready/error recording.
- Decided to not retrieve, replace, or switch sessions once summary_status is ready; preserve existing generated results.
- Decided to not list actual sessions older than the one-month window.
- Decided to not return an incomplete successful registration check when required recurring-series expansion fails.
- Decided to not expand the same recurring series repeatedly during one registration check.
- Decided to not require an occurrence-specific Zoom response to echo occurrence_id or occurrences.
- Decided to not classify meeting/session/summary failures by Zoom numeric error codes or provider message text.
- Decided to not expose separate meeting, occurrence, and session-unavailable messages; use Zoom meeting is unavailable.
- Decided to not return 503 merely because a verified session's summary is unavailable; use 422 and allow manual retry.
- Decided to not automatically refresh/retry a rejected resource call or delete credentials solely because of its HTTP 401.
- Decided to not present implemented APIs as pending work or claim a deployment is current without checking its running routes and database schema.

### Fresh database setup

- Decided to not preserve legacy meeting rows through conversion or infer historic scheduled/session UUID meanings; reconstruct the prototype database explicitly.
- Decided to not add migrations, identifier backfills, pending-conflict repair code, or a second schema-creation program.
- Decided to not add an unused UUID-only index to the manual MVP.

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

### Manual summary extraction and new tasks

- Decided to not run extraction automatically from transcript retrieval, a webhook, polling, or a background worker; use POST /meetings/summary.
- Decided to not accept frontend org_id, transcript text, member identities, provider settings, prompts, or tools as extraction overrides; derive the organization from the registered meeting and use backend inputs.
- Decided to not let ordinary Members generate summaries or process a meeting whose summary_status is ready.
- Decided to not require Zoom access or call Zoom again when extracting from the already stored transcript.
- Decided to not call the model for a pending/error transcript or an unavailable transcript file; an unavailable ready transcript changes transcript_status to error, not summary_status.
- Decided to not match, update, or merge with existing tasks, or add evidence, embeddings, search, or grounded answers in this feature.
- Decided to not extract hypothetical work, suggestions, invented commitments, unresolved questions as decisions, or invented overview details, people, supporting steps, or deadlines.
- Decided to not split every action verb into a task or combine independent commitments merely because they share an assignee or deadline.
- Decided to not add separate assignee, date, ID, or completion fields to to_dos; keep concrete actions and source-supported owner/deadline text as strings.
- Decided to not require an assignee, deadline, or nonempty to_dos for an otherwise explicit task.
- Decided to not add task IDs, status, visibility, organization ownership, or history authorship to model-controlled task fields; the backend supplies them.
- Decided to not infer the deadline reference date from UTC, the server timezone, the request date, or a fixed frontend offset; require a named frontend timezone and convert the stored actual start in the backend.
- Decided to not default a missing/invalid timezone, ask the model to convert timezones, or accept a frontend replacement for the stored start time or derived date.
- Decided to not add a due-date timestamp/timezone column, persist the request timezone, or convert a stored task date again for each viewer.
- Decided to not produce exhaustive topic lists, split tasks solely by individual owners/deadlines, or include incidental future-interest conversation merely because Zoom listed it under Next steps.
- Decided to not silently remove invalid organization user IDs, keep only the valid tasks after a malformed result, or recover a failed extraction by ignoring tool errors.
- Decided to not fail the whole meeting or discard other eligible tasks solely because one task has a Member assignee under executives-only visibility; skip that task into not_applied.
- Decided to not use not_applied for generic errors, omitted material, assignment failures, or task-matching diagnostics; it records only visibility-skipped tasks.
- Decided to not return diagnostic messages or error_reason; skipped task_id and task_history_id are null.
- Decided to not trust model-provided display names; fill stored person names from the validated organization roster.
- Decided to not store created tasks in the final summary JSON or freeze their later assignments; read their latest database snapshots and include current assignee names in that task query.
- Decided to not look up current names again for stored people_mentioned or skipped-task assignees; retain their generation-time user IDs and names.
- Decided to not reuse chat history, chat Messages persistence, frontend SSE, or the weather tool for summary extraction.
- Decided to not require exactly one submission or count/reject repeated successful calls; each call overwrites its meeting-ID file.
- Decided to not accept a temporary file as success after any tool error or later model failure.
- Decided to not bind the tool's submitted meeting ID to the requested ID before writing; look for the requested meeting-ID file after model completion.
- DO NOT add request-specific temporary folders or startup file cleanup. Transcript retrieval and summary generation share the meeting_id guard and release only their own request ownership on every exit.
- Decided to not clean every file or temporary folder, including files written under a wrong meeting ID; clean only the requested temporary file at the end.
- Decided to not commit task creations separately, identify generated snapshots as manual edits, or mark summary ready before the final file and all applicable task histories are saved.
- Decided to not treat zero tasks or all tasks skipped for visibility as a processing error.
- Decided to not roll back a final-file replacement after a failed database transaction, promise atomic file/database publication, or add crash recovery, duplicate-request guarantees, commit readback, or distributed coordination.
- Decided to not add a new database table, decisions column, to-do structure, status enum, dependency, queue, or migration for this extraction feature.
- Decided to not include concrete examples or predefined task categories in the model prompt; express grouping and splitting criteria directly.
