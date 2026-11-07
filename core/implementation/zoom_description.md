# Zoom feature design decisions

## Purpose and status

This document records the agreed Zoom behavior in plain language. It combines the current [connection and access plan](zoom.md) with the meeting-registration and manual session-selection/summary-retrieval decisions. The former webhook design is retained below as deprecated reference. It describes what the features must do; it does not claim that every feature has been implemented or tested.

The current zoom.md contains later changes to testing callbacks, refresh ownership, and access-token rejection. Those current choices take precedence over earlier alternatives from the discussion. Meeting registration adds the two APIs described here; the older statement that registration is outside the connection milestone still describes that milestone, rather than a rejection of this new work.

The decisions to leave features out appear together at the end of this file.

## Terms used in this document

| Term | Meaning |
| --- | --- |
| Ingenious user | An existing user in our database. Requests identify this person with user_id. |
| Zoom user ID | Identifies an actual Zoom user, obtained from the id field of /users/me and stored as issuer_user_id. It is not the Zoom account ID; one Zoom account can contain multiple users. |
| Client ID | Identifies our application to Zoom. All users connect through the same application. |
| Client secret | A backend-only secret proving which application is requesting tokens. |
| Authorization code | A short-lived code Zoom provides after the user approves access. Our backend exchanges it for tokens. |
| Access token | Allows the backend to call Zoom on the user's behalf. |
| Refresh token | Allows the backend to obtain a replacement token pair. |
| State | A random value the iOS app remembers and checks when authorization returns, so it can recognize the attempt it started. |
| Callback URL | The HTTPS return address Zoom sends the browser to after authorization. Also called the redirect URL. |
| Zoom number | The number users recognize from the invitation. It is the PMI when that field is present; otherwise it is the API meeting ID. |
| Personal Meeting ID, or PMI | The number of a reusable personal Zoom room. Different scheduled appointments can use the same PMI. |
| API meeting ID | The id returned by Zoom for a scheduled meeting. It can differ from PMI. |
| Occurrence ID | Identifies a scheduled occurrence within a fixed-time recurring series. It is an opaque string; the backend preserves it as supplied by Zoom. |
| Meeting UUID | Identifies an actual meeting session. A scheduled meeting can be started more than once, producing different session UUIDs. |

## Zoom application setup and development

Use a user-managed Zoom General App. Each user approves access to their own Zoom content. This Zoom choice is separate from Ingenious organization roles.

Zoom supplies development and production client credentials. Development uses the development credentials and Local Test. Users within the developer's Zoom account can test through that arrangement. Testing with separate external accounts requires Zoom's external-sharing approval. General external distribution follows Zoom's publication and review requirements.

Local Test means the app can be tried before publication. It does not prove that our server endpoints, certificate, or token exchange work. The native iOS app can complete development authorization before the Zoom app is published, subject to Zoom's rules about eligible testers.

The backend receives configuration from its existing launcher and environment.

| Setting | Purpose |
| --- | --- |
| ZOOM_CLIENT_ID | Identifies our Zoom application. The iOS app also needs this public value to start authorization. |
| ZOOM_CLIENT_SECRET | Backend-only application secret used during token exchange and refresh. |
| ZOOM_REDIRECT_URL | Complete HTTPS address of the backend callback, with path /oauth/zoom/callback. |
| ZOOM_TEST_USER_ID | Optional existing Ingenious user selected by the server for code-only Marketplace tests. |
| ZOOM_WEBHOOK_SECRET_TOKEN | Deprecated webhook-only setting; not required by the manual APIs. |
| TRANSCRIPT_DIRECTORY | Transcript file directory; resolve a configured relative path under core/, independently of the process working directory. |

ZOOM_REDIRECT_URL is the final setting name; it replaces the earlier name ZOOM_REDIRECT_URI. Users share the application's configured callback address. The URL registered with Zoom, the URL used by iOS to start authorization, and the value sent during code exchange must match. Add the same URL to Zoom's OAuth allow list and use exact URL matching.

Zoom's optional IP-address field concerns the public address used by our backend for outgoing Zoom API calls. A server behind a gateway may use the gateway's address. This field is separate from the callback URL. It can remain empty during development unless the testing account requires IP restrictions.

The connected-user profile lookup uses user:read:user. Registration lookup uses meeting:read:list_meetings and meeting:read:meeting. Manual actual-session listing uses meeting:read:list_past_instances and meeting:read:past_meeting. Reading the Zoom-generated summary uses meeting:read:summary. These are user-level permissions, without admin or master suffixes. The manual MVP requires no event subscription or webhook endpoint. After adding permissions, users authorize again to grant the new access.

## Public HTTPS and certificate renewal

The backend callback needs an HTTPS address the test browser or device trusts. A development certificate trusted on a configured test device can support that browser flow. Zoom's own webhook connections require a publicly trusted server certificate.

The development server uses a free Let's Encrypt certificate for its public IP address. A purchased domain is not required for this arrangement. The IP certificate is short-lived, lasting about six days, so automatic renewal is part of the setup.

Certbot handles obtaining and renewing the certificate. Its systemd timer starts renewal checks twice daily. After a successful renewal, the application-specific deployment hook copies the renewed certificate and private key to the backend's configured files and restarts the running backend. Granian reads the files when it starts. A check that finds renewal unnecessary leaves the backend running.

The custom hook is /etc/letsencrypt/renewal-hooks/deploy/ingenious. The backend reads /home/ubuntu/Ingenious/core.crt and /home/ubuntu/Ingenious/core.key. These are server deployment files. A replacement server needs the same renewal setup. Restarting to load a certificate can interrupt active requests; the observed initial restart took about 90 seconds.

## Connecting an existing Zoom account

This feature connects an existing Zoom account to an existing Ingenious user.

### Normal iOS authorization

The iOS app opens Zoom's authorization page using ASWebAuthenticationSession. It supplies our client ID, the shared HTTPS callback URL, and its generated state. The user signs in and approves access on Zoom.

Zoom sends the browser to GET /oauth/zoom/callback with the authorization result. The backend forwards a successful code and state to the fixed iOS return address, ingenious://oauth/zoom/callback. This is an HTTP 302 redirect: the browser follows the response's return address, and iOS delivers it to the app.

The iOS app checks that the returned state matches its pending attempt. It then calls POST /zoom/connect with its Ingenious user_id and the authorization code in args.code.

The backend exchanges the code for an access token and refresh token. It also calls Zoom's current-user profile endpoint once to obtain the verified Zoom user ID. That identity tells the backend which existing credential rows share the same Zoom account.

After successful exchange and identity lookup, the backend saves the user's association and updates credentials for every already-connected user of that Zoom identity in one database transaction. A successful response is HTTP 204 with an empty body, returned after the database changes commit.

The HTTPS callback and POST /zoom/connect have different jobs. During code exchange, ZOOM_REDIRECT_URL tells Zoom which callback belongs to the code. Zoom returns tokens directly to the backend's token request; it does not send them to the callback URL.

### Callback results

For the iOS flow, the callback accepts a nonempty code and state for success, or access_denied and state for a denial. The denial returns to the same fixed iOS address so the app can handle it.

Repeated code, state, or error parameters, empty state, mixed success and error values, unsupported errors, and invalid combinations return controlled HTTP 422. The backend safely encodes the values it forwards. The response tells browsers to avoid caching the result or passing its address as a referrer to another destination.

### Code-only Marketplace testing

The current plan also permits a code-only callback for an intentionally configured test user. When state is absent, a nonblank code with no error can be exchanged and saved for the existing user selected by ZOOM_TEST_USER_ID. That setting has no default. The recorded development setup explicitly selects user 1.

The backend verifies that the configured user exists, then uses the same connection process as POST /zoom/connect. It returns an empty HTTP 204 after saving, rather than redirecting into iOS. Missing or invalid test configuration produces controlled HTTP 500; an unknown configured user produces HTTP 422 before exchange.

This branch is a deliberate test-account mapping. It does not identify individual testers. A later successful code-only authorization can replace the selected test user's previous Zoom association. An explicitly empty state is invalid and does not select this branch.

## Credential storage, reconnection, and shared accounts

Use one Credentials table in the existing application database.

| Field | Stored information |
| --- | --- |
| user_id | Ingenious user owning this association; deleting that user removes their row. |
| issuer | The provider name, currently zoom. The name leaves room for later providers. |
| issuer_user_id | Provider-verified Zoom user ID. |
| access_token | Latest saved access token. |
| refresh_token | Latest saved refresh token. |
| access_token_expires_at | When the saved access token expires. |
| created_at | When this user's association with this issuer was first inserted. |

All seven fields are required. The pair user_id and issuer allows each Ingenious user to connect one account per provider. Multiple Ingenious users may separately connect the same issuer and issuer_user_id.

Each user authorizes their own association. When a new token pair is received, every existing row with the same issuer and issuer_user_id receives that pair and its access-token expiration. Connecting a matching Zoom account does not automatically create associations for other Ingenious users.

The connecting user's row is inserted or updated, and the shared rows are updated in the same transaction. Reconnection replaces that user's Zoom identity if it changed, while other users keep their own associations. Existing created_at values are preserved. If a row was deleted, authorization creates a new row with a new creation time.

The backend verifies the provider identity before storing connection changes. A failed exchange or identity lookup leaves local credentials unchanged. Zoom may already have changed its tokens by that point; that accepted limitation is described below.

Deleting an Ingenious account removes only that user's credential rows. Other users connected to the same Zoom account keep their rows.

## Access checks, token refresh, and database locks

A backend operation calls the internal check_zoom_access function before using Zoom. The result supplies the usable access token and the matching Zoom user ID together.

If the access token has more than one minute remaining, the backend reuses it. That path uses a database read and performs no token update. If one minute or less remains, check_zoom_access delegates to refresh_zoom_tokens.

The current refresh function owns the whole refresh transaction. It reads the saved connection, then locks all existing rows with the same issuer and issuer_user_id in user_id order. The PostgreSQL lock mode is FOR NO KEY UPDATE. This makes refreshes of the same saved Zoom identity wait for one another, while ordinary reads and other identities remain independent.

After obtaining the locks, refresh uses the caller's current row from the locked results. It keeps the transaction open while calling Zoom and while saving or deleting credentials. Completing or rolling back the transaction releases the locks.

A direct refresh call exchanges the current refresh token regardless of the access token's remaining lifetime. Under the current plan, a refresh waiting behind another refresh still performs its own exchange using the latest locked refresh token. The earlier proposal to reuse a replacement after waiting has been superseded.

On success, the backend saves the access token, refresh token, and access-token expiration for every matching row before returning. It saves the complete result even when the refresh-token string is unchanged. Expiration is calculated from the time immediately before the token request plus Zoom's returned lifetime.

The two exchanges remain separate: one exchanges an authorization code, and the other exchanges a refresh token. The refresh exchange uses the current stored refresh token and the backend's client credentials. The current-user profile lookup is needed for connection and reconnection, but not for ordinary reuse or refresh.

If the current refresh token is definitively rejected under the exact rules below, the backend deletes every matching credential row. It commits that deletion before returning authorization-required HTTP 403. Raising the HTTP error before the database transaction finishes would undo the deletion, so the order matters.

Configuration problems, temporary failures, and timeouts preserve credentials. Database failures also prevent reporting a successful save.

### Access-token rejection by another Zoom API

The current plan distinguishes refreshing before a request from responding to a rejected request. If a Zoom meeting or other resource API explicitly reports that its access token is invalid or expired, the backend returns HTTP 403 with the fixed explanation Zoom authorization required.

The frontend then starts authorization again. Credentials stay stored until reauthorization replaces them, unless a separate refresh attempt definitively rejects the refresh token and deletes them.

The calling feature must recognize the endpoint's documented token-rejection response. A permission error, missing permission, rate limit, or temporary failure does not automatically mean the user must authorize again. The exact matching rules for each meeting endpoint's resource errors still belong to the meeting implementation plan.

### Accepted limits

Connection exchanges and the identity lookup happen before locking the saved identity rows. A first connection may have no matching row, and another connection may arrive during a refresh. These rare overlaps are accepted for the MVP; signing in again can recover access.

Zoom token issuance and our database transaction cannot be undone together. A crash, cancellation, failed identity lookup, or failed database save after issuance may leave old saved tokens unusable. The current design recovers through authorization again.

## Exact token-exchange error decisions

These rules apply to Zoom's token endpoint. They use the HTTP status, the operation being performed, and exact top-level response fields. Matching is case-sensitive, and the first matching row wins.

| Zoom response | Exchanging an authorization code | Exchanging a refresh token |
| --- | --- | --- |
| HTTP 400 and error equals invalid_grant | Return controlled 422 for an invalid or expired code. | Treat refresh as rejected; commit shared deletion, then return 403. |
| HTTP 401, error equals invalid_request, and reason equals exactly Invalid Token! | Return controlled 502. | Treat refresh as rejected; commit shared deletion, then return 403. |
| HTTP 400 or 401 and error equals invalid_client, unauthorized_client, unsupported_grant_type, or invalid_scope | Return controlled 500 and preserve credentials. | Same. |
| Other HTTP 400 or 401 responses whose error equals invalid_request | Return controlled 500 and preserve credentials. | Same. |
| Any response outside those matches, or an unreadable or unusable response | Return controlled 502 and preserve credentials. | Same. |
| Network timeout | Return controlled 504 and preserve credentials. | Same. |
| Other connection or transport failure | Return controlled 502 and preserve credentials. | Same. |

For HTTP 400 with invalid_grant, the reason field may be absent or contain another explanation; the operation tells us whether the rejected grant was a code or refresh token. The legacy HTTP 401 invalid_request match requires the exact reason Invalid Token!, including punctuation and capitalization.

HTTP 401 with invalid_grant is outside the accepted rejection match. HTTP 403, 429, or server errors remain failures even if their body says invalid_grant. An error body returned with HTTP 200 is an unusable success response. A successful token response must contain both nonempty tokens and a positive whole-number expiration lifetime.

Numeric-only responses, including 4711 and 4737, use the controlled 502 fallback. Zoom's numeric error table does not establish their complete response format. In particular, the scope-mismatch meaning of 4711 is not permission to delete shared credentials.

Cancellation stops the operation and releases the database transaction through normal cleanup. Fixed frontend messages appear in the response table below.

## Finding a scheduled meeting: POST /zoom/meeting/check

The frontend sends the usual Ingenious user_id and an args object containing zoom_number. The caller must be an existing user with a usable Zoom connection.

The backend checks Zoom access, then reads every page of the connected user's scheduled-meeting list through /users/me/meetings. We rely on that endpoint's stated behavior of listing the user's hosted scheduled meetings; the check API does not add a separate host-ID comparison.

For each listed entry, the number used for matching is its PMI when that field is present. Otherwise it is the entry's API id. This accepts the number the user recognizes from the invitation. A PMI-based entry is matched by PMI rather than additionally by its API ID.

For fixed-time recurring series that match the number, the backend obtains meeting details to read the scheduled occurrences. It returns only available future occurrences with concrete scheduled start times. Ordinary scheduled entries use their scheduled start time and have a null occurrence ID. Both paths require a future scheduled time; a list filter called upcoming is insufficient by itself because Zoom can include live meetings in that list.

The successful response is HTTP 200 with a meetings collection. Each candidate includes:

| Returned information | Purpose |
| --- | --- |
| Zoom title | Helps the user identify the meeting; it is not the title we later save for display. |
| Scheduled start time | Lets the user choose the intended appointment or occurrence. |
| zoom_number | The recognizable invitation number, using PMI when present. |
| api_meeting_id | The API id needed to retrieve and verify the selected scheduled entry. |
| Nullable occurrence_id | Selects a scheduled occurrence within a fixed-time recurring series. |

Candidates are ordered by scheduled start time. More than one matching candidate is a normal successful check result. An absent or unavailable match returns a controlled HTTP 422.

The API meeting ID and occurrence ID are selection information. They remain available to the frontend during check and add, while ordinary meeting display uses zoom_number as the visible Zoom identifier.

## Registering the selected meeting: POST /zoom/meeting/add

The frontend sends the usual Ingenious user_id and these arguments:

| Argument | Meaning |
| --- | --- |
| org_id | Organization that will own this meeting record. |
| meeting_visibility | Required choice of all or executives. |
| title | User-defined title to store and display in Ingenious. |
| zoom_number | Invitation number selected through check. |
| api_meeting_id | Zoom API id of the selected scheduled entry. |
| Optional occurrence_id | Selected recurring occurrence; ordinary non-recurring entries use no occurrence ID. |

The caller must currently be an Executive or Leader in the chosen organization. The connected Zoom user must be the meeting host. This endpoint compares the returned host_id with the connected Zoom user ID because a direct meeting lookup does not inherit the check endpoint's host-specific list selection.

The backend checks Zoom access and retrieves the selected meeting directly by api_meeting_id. When occurrence_id is provided, it includes that identifier in Zoom's supported occurrence query parameter. It uses the returned meeting to verify that the supplied zoom_number belongs to the same selected meeting, using PMI when present and API id otherwise.

When occurrence_id is omitted, the backend requests the meeting by API ID alone. If the response contains the occurrences field, it returns HTTP 422 requiring an explicit occurrence selection, regardless of how many occurrences are present. This replaces the earlier suggestion that one remaining occurrence could be accepted without an occurrence ID.

The selected meeting or occurrence must be available and scheduled in the future. The backend requires exactly one eligible match. An absent, unavailable, past, unscheduled, or ambiguous selection returns controlled HTTP 422. A check response is a preview rather than a reservation: add uses fresh Zoom information, and the current scheduled time and join URL win if they changed.

The stored title always comes from the frontend's title argument. Strip surrounding whitespace, reject a blank result, preserve capitalization, and apply no declared length limit. A changed Zoom title does not replace the user-defined title.

The organization row is locked before final database permission and duplicate checks, following existing organization-owned mutation rules. The local meeting insertion completes in one transaction. Success returns HTTP 201 containing the new internal meeting_id after commit.

## Meeting identifiers, stored information, and duplicates

| Identifier | Meaning and use |
| --- | --- |
| meeting_id | Our database identity for one registered meeting record. |
| zoom_number | Number returned for normal meeting display and recognized from invitations. |
| api_meeting_id | Zoom's scheduled meeting identity used in later Zoom API verification calls. |
| occurrence_id | Optional identity of the selected scheduled recurring occurrence. |
| meeting_zoom_uuid | Identity of the actual session; initially null when registered in advance. |

For an ordinary scheduled meeting using an automatically generated number, zoom_number and api_meeting_id have the same value. For a scheduled PMI appointment, zoom_number is the reusable PMI while api_meeting_id identifies that scheduled entry. Fixed-time recurring entries share an API meeting ID and are distinguished by occurrence ID.

Both meeting numbers and API meeting IDs are whole numbers large enough for Zoom's 64-bit identifiers. Occurrence IDs remain strings rather than being interpreted as dates or numbers.

The registration stores the owning organization, historical registrant, user-defined title, selected Zoom identifiers, current join URL, and scheduled time. The actual start time and meeting UUID begin empty, and has_happened begins false. Transcript and summary states begin pending.

Within one organization, at most one row for a given zoom_number may have has_happened false. Enforce that rule in the database for pending rows, with an API duplicate check returning HTTP 409. It applies to ordinary meetings, recurring series, and PMI appointments alike. Registration sets has_happened false; completing or deleting the row allows a later registration of the same number in that organization.

Different organizations may each register the same Zoom number while their meetings are pending. They have distinct internal meeting IDs and may select the same or different scheduled entries or occurrences. Do not enforce pending uniqueness globally across organizations or separately by Ingenious user or Zoom host.

This pending org_id and zoom_number rule replaces the earlier org_id, api_meeting_id, and nullable occurrence_id duplicate rule. API meeting and occurrence IDs remain stored for registration verification. The manual APIs use a frontend-selected actual session UUID and verify its Zoom number and connected host before associating the selected meeting.

The earlier globally unique meeting UUID is incompatible with these separate records. When the actual session UUID is saved, it may appear on rows in multiple organizations. The manual retrieval handler updates only the selected internal meeting ID. A matching UUID in another organization does not prevent or automatically receive that manual update.

Normal meeting display continues to show the user-defined title and zoom_number. Actual start time remains a separate value from the scheduled time. Existing meeting reads display actual start time when available, otherwise scheduled time.

## Listing actual sessions: POST /zoom/meeting/sessions

The frontend sends the usual user_id envelope with org_id and the internal meeting_id. The caller must currently be an Executive or Leader in that organization, and the meeting must belong to it. Use the caller's current Zoom connection through check_zoom_access.

Read zoom_number from the registered meeting, rather than trusting another frontend-supplied number. Call /v2/past_meetings/{zoom_number}/instances to obtain ended-session UUIDs. Then retrieve /v2/past_meetings/{uuid} for each instance to obtain actual start and end times. Use normal Zoom UUID URL encoding. Only return sessions whose returned Zoom number matches the registration and whose host_id matches issuer_user_id from the caller's Credentials row joined by user_id.

Return HTTP 200 with a sessions collection containing uuid, start_time, and end_time, ordered by actual start time. An empty collection means no eligible ended session was found. The frontend lets the user select the intended actual session. This is read-only: do not save a UUID, mark the meeting happened, or store a transcript during listing.

The same PMI or recurring series can have many actual sessions. Selection is explicit; do not infer the intended session from a scheduled UUID, occurrence ID, closest scheduled time, or most recent session. Each organization selects independently.

## Retrieving a selected transcript: POST /zoom/meeting/transcript

The frontend sends user_id and args containing org_id, internal meeting_id, and the selected uuid. Only a current Executive or Leader in that organization may perform this operation. The meeting must belong to that organization. This endpoint is both the initial manual retrieval path and the manual error-retry path.

First call check_zoom_access for the caller. Its issuer_user_id is the actual connected Zoom user ID, not account_id. Fetch /v2/past_meetings/{uuid} and verify the returned actual UUID, host_id against that issuer_user_id, and meeting id against the registration's zoom_number. Do not trust a UUID merely because it was returned by an earlier sessions request, and do not add a stored Zoom host-ID column.

After successful session verification, recheck current organization authority and save the selected meeting_zoom_uuid and actual_time in a database transaction for this one internal meeting_id. The meeting is now happened, using the existing actual_time-based has_happened value. Commit this association before retrieving the summary. Summary unavailability or failure does not undo the verified happened state. The session's actual start time comes from Zoom; the scheduled time and frontend-defined title stay unchanged.

Retrieve /v2/meetings/{uuid}/meeting_summary using the usable access token. If needed after the earlier request, use check_zoom_access again before summary retrieval. Require its returned content to concern the selected UUID and use summary_content as the transcript. Use Zoom's user-level meeting:read:summary permission. A host must have an assigned eligible paid license, enable Meeting Summary with AI Companion, and start summarization manually or configure automatic start. Meetings without a generated summary can remain without a ready transcript; E2EE meetings are not supported by that source.

This manual request updates only the selected internal meeting_id. Do not update other organizations' registrations or other rows merely because they share the Zoom number or UUID. A later authorized request may select a different valid session and replace this meeting's association and transcript. The existing pending uniqueness rule remains one not-yet-happened meeting per organization and Zoom number.

### Manual transcript storage and failures

Keep TRANSCRIPT_DIRECTORY resolved under core/ for a relative setting, independently of the working directory. Save the original summary_content as UTF-8 Markdown in {meeting_id}.md directly under that directory. Use a temporary file and atomic replacement. Offload blocking filesystem work using the existing asyncio.to_thread convention. Do not add a per-meeting transcript-storage wrapper or an organization-specific directory.

After the file is saved, update this meeting's transcript_status to ready in a database transaction, committing before returning empty HTTP 204. Do not mark the separate summary_status ready. No task processing or newly generated Ingenious summary is included.

Process every authorized manual request regardless of transcript_status. Existing files can be replaced, including after ready or error states. Do not skip the request as a duplicate or compare Zoom summary modification times. Overlapping requests have no guaranteed request-arrival ordering.

Retain the earlier storage failure rules for this single selected meeting. After the session has been verified and associated, missing, non-string, or blank summary_content records transcript_status error where possible and returns controlled HTTP 400. File or database failures return controlled HTTP 500 and attempt error status in a separate transaction after rollback. If the database is unavailable, status recording is not guaranteed. Already written files may remain after a failed status update; their existence alone does not prove successful receipt for that request.

Confirmed summary unavailability returns controlled HTTP 503, records transcript error where possible, and preserves the happened state; the frontend can request retrieval again later. Provider authorization, transport, timeout, and unrecognized-response failures retain the existing controlled Zoom error policy. The exact upstream response matches still need the meeting-resource error mapping described below. Session/host/number mismatch is controlled HTTP 422 before changing the meeting association or transcript. Missing Zoom access returns the existing authorization-required 403.

## Ideas retained for later

Free DNS hostnames, HTTPS tunnels, and managed OAuth services remain possible future deployment or connection options. None is required or selected for the manual MVP. The following webhook design is retained as deprecated reference, not an implementation instruction.

## Request parsing and logging

Frontend APIs use parse_api_request to check the shared user_id and args shape, verify the caller exists, and log safe request information. The request ID is generated for logging and request ownership in memory.

The log includes the request identifier, fixed operation name, known user ID, arrival time, and HTTP status or exception class when available. Request bodies, prompts, authorization codes, state values, tokens, secrets, raw Zoom responses, callback query strings, and redirect response addresses stay out of these request logs.

The callback has its own small query-handling path because it receives browser query parameters. Both manual APIs use parse_api_request. The separate webhook parser belongs only to the deprecated webhook design.

The removal of permanent request auditing is a complete change described in [request_logging.md](request_logging.md). It includes direct user ownership of chat messages, chat history reads and writes, database conversion, and regression updates. Renaming the parser alone does not complete it. Chat messages remain permanent user-owned conversation history.

Expected Zoom failures are translated to the approved fixed messages before shared error logging. The existing rule allowing an unexpected HTTP failure's original exception and traceback once still applies; routine Zoom failures use controlled explanations.

## Responses and frontend actions

| Situation | HTTP result | Frontend behavior or fixed explanation |
| --- | --- | --- |
| Normal iOS callback success or denial | 302 | Return to the fixed iOS callback address. |
| Successful code-only test callback | 204 | Empty response after saving for the configured test user. |
| Successful POST /zoom/connect | 204 | Connection is saved; tokens remain on the backend. |
| Successful meeting check | 200 | Display the candidate collection for selection. |
| Successful meeting add | 201 | Retain the returned internal meeting_id. |
| Successful manual session list | 200 | sessions containing uuid, start_time, and end_time; an empty list is valid. |
| Successful manual transcript retrieval | 204 | Empty response after file storage and ready-status commit. |
| Manual session does not match the registered number or connected host | 422 | No association/transcript change. |
| Missing, non-string, or blank summary_content after manual association | 400 | Attempt transcript error; preserve happened state. |
| Confirmed unavailable summary | 503 | Attempt transcript error; preserve happened state and allow a later manual request. |
| Manual transcript file/configuration/database failure | 500 | Attempt transcript error where possible; preserve verified session association. |
| Malformed frontend JSON | 400 | Existing controlled malformed-request explanation. |
| Missing credentials, definitively rejected refresh token, or explicitly rejected access token from a resource API | 403 | Zoom authorization required. The frontend starts authorization again. |
| Invalid or expired authorization code under the accepted match | 422 | Zoom authorization code is invalid or expired. |
| Invalid callback | 422 | Invalid Zoom authorization callback. |
| Missing or blank connection code | 422 | code must be a nonempty string. |
| Unknown Ingenious user | 422 | User not found. |
| Invalid registration arguments, insufficient authority, unavailable meeting, ambiguous selection, or required occurrence missing | 422 | Controlled explanation for the failed validation. |
| Existing pending registration of the same Zoom number in the organization | 409 | Controlled duplicate-registration explanation. |
| Missing configuration, recognized client/request configuration errors, or unexpected backend failure | 500 | Internal server error. |
| Unrecognized or unusable Zoom response, rate limit, temporary server failure, or non-timeout connection failure | 502 | Unable to communicate with Zoom. |
| Zoom timeout | 504 | Zoom request timed out. |

Error responses contain one detail string. Meeting resource errors still need their endpoint-specific matching rules; the token-endpoint table is not automatically reused for other Zoom endpoints. Reauthorization is triggered by the exact authorization-required explanation, rather than by every permission or server error.

## Deprecated webhook design

Retained for reference only. Do not implement, register, or configure these routes for the current manual MVP. Their multi-organization matching, signatures, challenges, and response codes do not govern manual APIs. The old IP-only notification addresses are unverified against Zoom's documented domain-name requirement; free DNS/tunnel ideas are deferred.

### Deprecated: Zoom webhook endpoints and shared handling

Use two separate HTTPS POST endpoints on the backend:

| Endpoint | Zoom event | Purpose |
| --- | --- | --- |
| /webhook/zoom/end_meeting | meeting.ended | Associate an actual session with pending registrations and record that it happened. |
| /webhook/zoom/meeting_summary | meeting.summary_completed | Store Zoom's completed summary as the transcript for registrations already associated with that session UUID. |

The configured development addresses are https://34.46.152.14/webhook/zoom/end_meeting and https://34.46.152.14/webhook/zoom/meeting_summary. These are event notification addresses, separate from GET /oauth/zoom/callback.

Both handlers verify the signature using ZOOM_WEBHOOK_SECRET_TOKEN, the original request bytes, and Zoom's signature and request-timestamp headers before trusting fields or acting on the event. An invalid signature or expired request timestamp returns HTTP 401. Malformed JSON or missing required event fields returns HTTP 400. A validly signed unrelated event is ignored with empty HTTP 204.

Both endpoints also handle Zoom's endpoint-validation challenge using its required validation response. That response is a protocol exception to the empty 204 used for ordinary successful or ignored notifications. The HTTPS endpoints must be validated in Zoom's event subscriptions.

Receiving and verifying these events does not require a host access-token lookup or check_zoom_access. The host must have authorized the app as required by Zoom's event subscription. ZOOM_WEBHOOK_SECRET_TOKEN is an application setting, separate from the per-user OAuth tokens.

These handlers process their file and database changes directly. Their acknowledged outcome follows the transactions below. Durable notices, outgoing-work records, workers, and downstream task processing are outside this webhook design.

### Deprecated: Recording an ended meeting

POST /webhook/zoom/end_meeting receives meeting.ended. Zoom's payload.object supplies id, uuid, host_id, start_time, and end_time, along with other meeting information. The id is the Zoom number used for matching, including the PMI for a personal-room session. The uuid identifies the actual session; start_time supplies the actual start time. The handler does not require a scheduled occurrence ID.

Match by zoom_number alone. Do not compare the webhook host ID with stored credentials and do not add a Zoom host-ID column to meetings for this workflow. Registration still verifies the connected Zoom host through check and add as described above.

An already recorded session UUID is an ignored duplicate, returning empty HTTP 204 without completing newer registrations. Otherwise, find every row with the event's Zoom number and has_happened false, across all organizations. In one database transaction, save the same meeting_zoom_uuid and actual_time from start_time on all those rows, and set has_happened true. Existing completed rows are left unchanged. Commit before returning empty HTTP 204. No pending match also returns empty HTTP 204. A database failure returns HTTP 500.

Each organization has at most one pending registration for that number, but different organizations may have selected different occurrences or scheduled PMI entries. The next ended session with the number completes all matching pending registrations regardless of their selected occurrence or scheduled time. This is the accepted association rule. Do not call Zoom to reconstruct the scheduled entry, compare actual and scheduled start times, or select the closest occurrence.

Once a registration is completed or deleted, its organization can register that Zoom number again. A registered meeting that never happens must be deleted before another pending registration for that organization and number can be added. An unseen delayed event or an unrelated session using the same number can complete a pending registration; the rule accepts that consequence.

### Deprecated: Receiving a completed summary as the transcript

The source is Zoom's Meeting Summary with AI Companion. Ingenious calls this source content a transcript, including its transcript_status and TRANSCRIPT_DIRECTORY names. The separate summary_status and SUMMARY_DIRECTORY continue to refer to later Ingenious processing output; receiving Zoom's summary does not mark that later processing complete.

Zoom sends meeting.summary_completed after a meeting's summary becomes available. The payload.object uses meeting_uuid for the actual session UUID, meeting_id for the Zoom number, meeting_host_id for the host user, and meeting_start_time and meeting_end_time for the session times. It also supplies summary_content, the complete summary as Markdown, and summary creation and modification times. Older summary_overview, summary_details, and next_steps fields are not the chosen storage source.

The host must have Pro or higher and enable Meeting Summary with AI Companion. The feature does not depend on cloud recording or cloud-recording audio transcription. Free-account live captions are not the selected source. Our existing paid-account requirement follows the chosen Zoom summary source.

The webhook already carries summary_content. Use that content directly; do not fetch it again through /v2/meetings/{meetingId}/meeting_summary for this handler. That API remains a possible separate manual-retry concern, outside this handler's design.

Find all meeting rows whose meeting_zoom_uuid equals the event's meeting_uuid, across organizations. Match only by UUID: do not check has_happened, current transcript_status, Zoom number, host credentials, or scheduled occurrence. The ended handler normally supplies the UUID, but an extra ended-state check is not required here.

If no UUID matches, treat the transcript as not arrived. Leave meeting states unchanged and return HTTP 503 so Zoom can retry. This includes a summary notification arriving before the ended notification has been processed. Automatic delivery retries can be exhausted; a separate manual-retry feature is outside this design.

Process every matching summary delivery regardless of the current transcript_status. Pending, ready, and error rows are all eligible. Repeated deliveries replace files and update the database again, including rows that already have a transcript. Do not reject an older delivery based on Zoom's summary timestamps: arrival order determines the content retained.

#### Deprecated: Transcript files and database completion

TRANSCRIPT_DIRECTORY is supplied through the existing environment and launcher. Resolve its configured relative path under the backend root core/, independently of the working directory. With data/transcript/ configured, the resulting directory is core/data/transcript/. Do not hard-code an alternative directory or read .env inside application code.

Each matching internal meeting_id gets its own Markdown file named {meeting_id}.md directly under TRANSCRIPT_DIRECTORY. Different organizations have separate meeting IDs and therefore separate files. Duplicated content across these files is intentional. The raw Zoom UUID is not used as a filesystem path.

After identifying the matching rows, require summary_content to be a nonblank string. Preserve its Markdown content when saving; do not substitute the Zoom topic, legacy summary fields, or a newly generated summary.

The handler uses a for loop to write every matching meeting's copy. Finish each file through a temporary file and atomic replacement. Do not introduce a separate per-meeting transcript-storage function. All required file writes must finish before the successful database update begins.

Then, in one database transaction, update transcript_status to ready for all matching meeting IDs selected for this delivery. Do not commit success one row at a time. Commit before returning empty HTTP 204. Do not modify the user-defined meeting title or mark the separate summary_status ready.

If a file write or the database update fails, no selected row is committed as successfully received by that delivery. Files already written may remain, but a file alone does not count as arrival: the database is the authority. Subsequent webhook deliveries can overwrite those files and try the database update again. No filesystem rollback or cleanup is required here.

#### Deprecated: Summary failures

After identifying the matching meetings, any failure in validation, file storage, or database completion records transcript_status error for the selected meetings where the database permits. Failure handling must not leave a partially committed set of ready states for that delivery. If the success transaction fails, roll it back before attempting to record error status separately.

A missing, non-string, or blank summary_content produces HTTP 400 and error status for the identified meetings. File-storage failures, database failures, and other unexpected processing failures produce HTTP 500. If the database is unavailable, recording error status cannot be guaranteed; the handler still returns failure rather than acknowledging successful arrival.

These state changes also apply when a prior delivery had already marked the transcript ready: the current delivery is processed again and can record error. A later valid webhook can replace the content and restore ready. Stored transcript text, secrets, and raw event payloads remain excluded from logs.

## Decisions still open

Manual selection and retrieval are the active design, including host/number verification, happened-state commit before summary retrieval, and replacement/retry of the selected meeting. Automatic delivery, polling, later task processing, and artifact cleanup/retention are not included.

The meeting implementation plan also needs exact Zoom response matches for missing meetings, invalid occurrences, permission failures, and rejected access tokens. The agreed frontend outcomes above remain the intended behavior.

## Decisions to exclude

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
