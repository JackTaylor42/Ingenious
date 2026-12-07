# Chat, Information, and Zoom backend


Assumes PostgreSQL 18 is running and `psql` is on PATH.

## Configure once

On macOS or Linux, install uv with its [official standalone installer](https://docs.astral.sh/uv/getting-started/installation/), then run these commands from the repository root:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
uv sync --project core
```

Skip the installer if uv is already installed. `uv sync --project core` creates `core/.venv` and installs the project's declared dependencies. The scripts below activate that environment automatically through `source.sh`.

Keep `core/pyproject.toml` and `core/uv.lock` in Git, along with `.python-version` if used; virtual environments, caches, and `.env` stay local.

Create a PostgreSQL login role named `ingenious` with `CREATEDB` permission. In the ignored `core/.env`, set:

- `DATABASE_DSN` with the correct host, port, database name, user (`ingenious`), and password if required. The database name must be an application database, not `postgres` or a template database.
- At least one configured provider key: `CEREBRAS_API_KEY`, `GROQ_API_KEY`, `MISTRAL_API_KEY`, `NVIDIA_API_KEY`, or `OPENROUTER_API_KEY`.

For `create_db.sh` and `delete_db.sh`, supply `host`, `port`, `dbname`, and `user` as space-separated keyword settings with unquoted values containing no spaces. An optional `password` setting is passed through `PGPASSWORD`; otherwise supply authentication through the environment.

## Local development

Start your local PostgreSQL 18 instance and configure `DATABASE_DSN` in the local, ignored `core/.env` to use that database. Keep at least one provider key configured for chat. Create the database with `./core/bin/create_db.sh` only if it does not exist yet.

From the repository root, start the local backend:

```sh
./core/bin/start_local.sh
```

This activates `core/.venv`, loads `core/.env`, and runs one Granian worker in the foreground at `http://127.0.0.1:8000`. It uses local HTTP without systemd, sudo, or TLS certificates. Open `http://127.0.0.1:8000/docs` or send API requests from another terminal:

```sh
curl --no-buffer --show-error \
  --header 'Content-Type: application/json' \
  --header "Authorization: Bearer ${SESSION_TICKET}" \
  --data '{"user_id":1,"args":{"prompt":"Reply with exactly: READY","timezone":"America/Detroit"}}' \
  http://127.0.0.1:8000/chat
```

Stop it from another terminal:

```sh
./core/bin/stop_local.sh
```

Both local scripts accept an optional environment-file path, such as `./core/bin/start_local.sh /absolute/path/to/environment-file`. The ignored `core/.backend.pid` prevents duplicate local launches and identifies the supervisor to stop. Shutdown gives the worker three seconds to stop gracefully before terminating it, so active test streams may be interrupted. After Ctrl+C or an unclean exit, a stale PID file can remain; the next start replaces it when the process no longer exists. The local backend does not restart automatically.

## Server startup

Install the Ubuntu service once:

```sh
sudo install -m 644 core/ingenious.service /etc/systemd/system/ingenious.service
sudo systemctl daemon-reload
sudo systemctl enable ingenious.service
```

From the repository root:

```sh
./core/bin/create_db.sh
sudo systemctl start ingenious.service
```

Creation runs `db/create.sql` and seeds dev user **ingenious admin** (user ID **1**), organization **Ingenious**, and the user's Executive membership and leadership. It fails if the database already exists. Run creation only for an absent database. On Ubuntu, systemd runs `start.sh` from `core/` to launch Granian on HTTPS port 443 with HTTP/2 support, using `core.crt` and `core.key` from the repository root. The service runs as `ubuntu` with only the port-binding capability. It starts after a VM reboot and restarts after a clean, unrequested exit. A crash or startup failure leaves it stopped; HTTP errors do not restart a running backend.

The service launcher loads `core/.env` through the Bash-only `source.sh` and is intended only for systemd on the Linux server. The database scripts retain their optional environment-file argument. Start and stop the service directly with `systemctl`; neither operation requires activating your shell's Python environment. View service state with `sudo systemctl status ingenious.service`.

## Search setup

Provision pgvector for PostgreSQL 18 and the Python libraries `markdown-it-py`, `semantic-text-splitter`, `onnxruntime`, `tantivy`, `tokenizers`, and `numpy` in the backend environment. For a new database, use the existing creation command with a database role authorized to create the vector extension. For an existing database, use psql to apply only the vector extension and the `meeting_chunks` and `task_chunks` definitions from [db/create.sql](db/create.sql) in one transaction before running this code.

Set `EMBEDDING_MODEL_DIRECTORY` to a local directory containing the matching `tokenizer.json` and unquantized `model.onnx` for `BAAI/bge-small-en-v1.5`. Set `SEARCH_INDEX_DIRECTORY` to a writable Tantivy directory. Absolute paths and paths relative to `core/` are supported. The server test paths are `.rag/model` and `.rag/index`, both ignored by Git. The provisioned artifacts come from the same [BAAI model revision](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a). The backend loads resources from disk and uses one active inference call with batches of at most four texts.

Tantivy uses its native query syntax and default writer heap. The application can start with either search resource unavailable. Searchable chunks are created for new committed sources after setup. Existing sources and failed indexing batches receive no automatic backfill or rebuild.

## Accounts and authenticated requests

Create an account through `/users/create` with args.user_name, args.first_name, args.last_name, and args.password. Creation returns user_id without logging in. Then call `/users/login` with args.user_name and args.password to receive user_id, ticket, and end_time. Both public calls need only an args object. Names are stored lowercase; usernames allow at most 30 characters after lowercasing. Passwords preserve exact characters, require 8–20 characters without whitespace, and are stored as salted scrypt hashes.

Every other frontend POST requires `Authorization: Bearer <ticket>` and the existing user_id/args body. Set SESSION_TICKET from your login response for the chat command above; do not commit credentials. Each admitted call commits a sliding one-hour expiration refresh before domain work. Later endpoint errors do not undo it. Login replaces only that user's previous ticket. `/users/logout` requires empty args and deletes the matching session before returning 204. Missing, expired, incorrect, or replaced tickets return 401. Already-admitted streams and summary operations may finish after logout. Both Zoom browser callback branches remain ticket-free. See [API usage](<API usage.md>) for exact request and response contracts.

Fresh setup requires users.password_hash and sessions. create.sql contains only the seeded admin password's salted hash. Editing it does not update an existing database; startup performs no schema changes. Reconstruction requires separate authorization and removes saved data. The runtime requires the new schema before deployment.

## API overview

The backend exposes 39 application endpoints. Frontend APIs use `POST` and the JSON envelope described below; the Zoom OAuth callback uses `GET`. Reads and previews return JSON, creation returns the new identity, and mutations return an empty response. Chat streams its response through server-sent events (SSE).

| Endpoint | Description | Success status |
| --- | --- | --- |
| `/oauth/zoom/callback` (GET) | Forward the authorization result to the fixed iOS callback URI. | 302 |
| `/zoom/connect` | Connect the caller to their verified Zoom identity. | 204 |
| `/zoom/meeting/check` | Find future scheduled Zoom meetings and occurrences. | 200 |
| `/zoom/meeting/add` | Register a selected meeting in an organization. | 201 |
| `/zoom/meeting/sessions` | List verified actual sessions from the past month. | 200 |
| `/zoom/meeting/transcript` | Retrieve, retry, or replace the selected session's transcript. | 204 |
| `/chat` | Send a prompt and named IANA timezone using the caller's saved conversation and stream the assistant's response. | 200 (SSE) |
| `/organizations/read` | Read organization details and its people. | 200 |
| `/organizations/list` | List organizations the caller belongs to. | 200 |
| `/organizations/search` | Find an exact organization name, or list all organizations. | 200 |
| `/organizations/register` | Create an organization with the caller as Leader. | 201 |
| `/organizations/add-member` | Join an organization as a Member. | 204 |
| `/organizations/member-role-preview` | Preview assignments removed by a role change. | 200 |
| `/organizations/member-role` | Change another member's role. | 204 |
| `/organizations/transfer-leadership` | Transfer leadership to another member. | 204 |
| `/organizations/remove-member` | Remove an ordinary Member. | 204 |
| `/organizations/leave` | Leave the caller's organization membership. | 204 |
| `/organizations/delete` | Permanently delete an organization. | 204 |
| `/meetings/list` | List accessible meeting occurrences. | 200 |
| `/meetings/read` | Read meeting information, stored summary fields, and current linked tasks. | 200 |
| `/meetings/summary` | Extract summary fields and new tasks from the stored transcript. | 204 |
| `/meetings/visibility-preview` | Preview the effect of applying meeting visibility to linked tasks. | 200 |
| `/meetings/visibility` | Change meeting visibility and optionally linked task visibility. | 204 |
| `/meetings/delete` | Permanently delete a meeting record. | 204 |
| `/tasks/list` | List current accessible tasks in incomplete and complete groups. | 200 |
| `/tasks/create` | Create an incomplete task manually. | 201 |
| `/tasks/read` | Read a task's current information. | 200 |
| `/tasks/history` | Read complete task snapshots and their sources or editors. | 200 |
| `/tasks/overview` | Replace a task's overview. | 204 |
| `/tasks/to-dos` | Replace a task's to-do list. | 204 |
| `/tasks/due-date` | Set or clear a task's due date. | 204 |
| `/tasks/status` | Complete or reopen a task. | 204 |
| `/tasks/visibility` | Change task visibility and record resulting assignment changes. | 204 |
| `/tasks/assignees` | Add and remove assignees. | 204 |
| `/tasks/delete` | Permanently delete a task and its history. | 204 |
| `/users/create` | Create an account without logging in. | 201 |
| `/users/login` | Verify credentials and replace the account session. | 200 |
| `/users/logout` | Delete the matching session. | 204 |
| `/users/delete` | Delete the caller's account after leaving every organization. | 204 |

See [API usage](<API usage.md>) for request and response structures, field types, permissions, errors, and detailed endpoint behavior.

## Stop or reset

In another terminal, from the repository root:

```sh
sudo systemctl stop ingenious.service
./core/bin/delete_db.sh
```

`systemctl stop` deliberately stops the service and waits for backend exit. It stays stopped until `sudo systemctl start ingenious.service` or the next VM reboot. To keep it stopped across VM reboots, run `sudo systemctl disable --now ingenious.service`. `delete_db.sh` runs `db/delete.sql` and permanently removes the configured application database and its data; it fails if connections remain. PostgreSQL itself stays running. To start fresh, run `create_db.sh` and `sudo systemctl start ingenious.service` again. For a normal restart that preserves history, run `sudo systemctl restart ingenious.service` without the database scripts.

## Zoom configuration and Local Test

The existing launcher exports `ZOOM_CLIENT_ID`, `ZOOM_CLIENT_SECRET`, and `ZOOM_REDIRECT_URL`. Runtime code reads only environment variables. Chat startup does not require Zoom settings. `ZOOM_REDIRECT_URL` must be the trusted HTTPS backend URL ending in `/oauth/zoom/callback`.

Use a Zoom user-managed General App with the confidential authorization-code flow and user-level `user:read:user` scope. For Local Test use development credentials. Register the same HTTPS redirect URL in Zoom's OAuth Redirect URL and allow list, use it in the iOS authorization request, and supply it through `ZOOM_REDIRECT_URL`. The iOS app opens `ASWebAuthenticationSession`, generates/retains state, handles `ingenious://oauth/zoom/callback`, compares state, and sends the returned code to `/zoom/connect`. The backend forwards state without authenticating it. Do not display or copy codes/tokens into logs or support messages.

Both launchers omit Granian access logging. Any ingress/proxy must also omit query strings and Location headers before live OAuth testing. Tokens are stored in user-owned Credentials rows; matching Zoom identities share one current token pair after committed changes. Backend operations use the internal `check_zoom_access`; there is no access-check, connection-status, disconnect, refresh-scheduler, or webhook endpoint.

The current prototype setup reconstructs its database explicitly from core/db/create.sql through the existing delete/create SQL workflow. That file already declares Credentials and the Zoom meeting columns and pending-number index. Historical conversion/addition scripts are not required for this current setup. Reconstruction removes saved data and Zoom credentials; authorize again afterward. Startup never performs schema changes.

## Code-only Marketplace testing (user-approved extension)

GET /oauth/zoom/callback with a nonblank code and **no state parameter** now calls the same connect_zoom helper as POST /zoom/connect. It verifies the Zoom identity, commits the actor association and shared token update, and returns empty 204 without an iOS redirect. No frontend is required for this test path. A 204 is the success response; no HTML success page, tokens, or profile is returned.

Set server-only ZOOM_TEST_USER_ID to an existing Ingenious integer user ID. There is no default. This server explicitly uses **1**, configured by /etc/systemd/system/ingenious.service.d/zoom-marketplace-test.conf. This setting is independent of Zoom credentials and does not modify the credential file. Each successful Marketplace authorization replaces that Ingenious test user's Zoom connection; separate testers do not get separate Ingenious ownership through this branch. Missing/malformed/out-of-range configuration returns generic 500; an unknown configured user returns 422 before any Zoom exchange. Remove the setting to disable successful code-only testing.

Callbacks **containing state** keep the original iOS redirect flow. Empty state, repeated protocol fields, code/error mixtures, and denial without state remain 422. Do not add a fabricated state to a Marketplace callback. Start a fresh Marketplace authorization attempt; the new branch exchanges its newly issued code directly. Existing code/refresh OAuth error classification and metadata-only logging remain unchanged.


## Manual Zoom workflow

Connection/access, meeting registration, manual session listing, and guarded transcript retrieval are implemented. Deployment requires the current create.sql schema; startup never updates an existing database. No webhook route or polling worker is registered.

| Route | Input in args | Success |
| --- | --- | --- |
| /zoom/meeting/check | zoom_number | 200 with future scheduled candidates |
| /zoom/meeting/add | org_id, meeting_visibility, title, zoom_number, api_meeting_id, optional occurrence_id | 201 with internal meeting_id |
| /zoom/meeting/sessions | meeting_id | 200 with actual uuid/start_time/end_time candidates from the past month |
| /zoom/meeting/transcript | meeting_id, uuid | 204 after summary content is saved as the transcript |

All use the existing user_id envelope. Manual routes derive org_id from the internal meeting ID and require Executive/Leader authority. Transcript retrieval checks summary_status alongside access and rejects ready with 409. A separate process-local meeting guard prevents overlapping retrieval for the same internal meeting; it does not block chat.

After checking Zoom access and verifying the selected session's host and number, reject with 409 if a different internal meeting in the same organization already uses that UUID, regardless of its artifact statuses. Check under the existing short organization lock before committing the UUID, actual start, and transcript_status pending. Retries on the same internal meeting and reuse across organizations remain allowed. Release the organization lock before fetching the summary. Save summary_content to core-relative TRANSCRIPT_DIRECTORY/{meeting_id}.md, then commit ready. Failures preserve the happened state and attempt error status. Only that internal meeting changes; already generated Ingenious summaries/tasks are protected by the summary_status ready rejection.

The manual workflow additionally needs user-level meeting:read:list_meetings, meeting:read:meeting, meeting:read:list_past_instances, meeting:read:past_meeting, and meeting:read:summary; users reauthorize after scope changes. The host needs an assigned paid license and actual summarization started manually or automatically. Participants may be Basic users. Use the complete [API contracts](API%20usage.md), [design decisions](implementation/zoom_description.md), and [implementation plan](implementation/zoom.md) for the complete contracts.

Meeting-resource HTTP 401 becomes authorization-required 403. Missing meeting/session or invalid occurrence becomes 422 with Zoom meeting is unavailable.; missing summary after verification becomes 422 with Zoom summary is unavailable. Other failures use fixed step-specific 502 or timeout 504. Do not inspect numeric Zoom resource codes or forward provider error text. Token exchange retains its own implemented classification.

## Manual summary extraction

POST /meetings/summary requires user_id with args.meeting_id and args.timezone, a named IANA timezone such as America/Detroit. Required timezone, local-date model input, and broader task grouping are implemented. Missing/invalid timezone returns 422 without model execution or status/file changes. The backend derives the organization and requires Executive/Leader authority, summary_status pending/error, and transcript_status ready. A missing/unreadable ready source file changes transcript_status to error, leaving summary_status unchanged.

The handler converts stored actual_time into the supplied timezone using standard-library zoneinfo.ZoneInfo and extracts its calendar date. A standalone model receives the full stored Zoom summary, this local meeting_date as YYYY-MM-DD, internal meeting ID, and roster IDs/names. It receives no UTC timestamp to convert. Keep the configured model pipeline, standalone prompt/tool, and absence of chat history, Messages, frontend SSE, and Zoom calls. The revised prompt uses a few short broad topics and groups related committed actions by project outcome, with concrete actions in to_dos and incidental chat excluded. Clear relative deadlines use the supplied local date; store resulting PostgreSQL date values without converting them again for viewers. Keep the stored start instant unchanged and add no timezone column.

The tool writes core/data/tmp/summary/{submitted_meeting_id}.json. After model completion, validate the requested-ID file and current member IDs. Any invalid ID or model/tool error fails extraction. For executives-only meetings, skip only tasks containing Member assignees and put them in not_applied. Other tasks become new incomplete tasks with inherited visibility and meeting-sourced initial histories; no existing-task matching is performed.

Insert applicable tasks/histories in one transaction, save SUMMARY_DIRECTORY/{meeting_id}.json with only topics, decisions, people_mentioned, and not_applied, set summary_status ready, and commit before empty 204. Roll back task inserts on failure and attempt summary error separately. Final files may remain after database failure. Clean only the requested temporary file afterward; wrong-ID leftovers and unguarded overlapping files remain accepted limitations.

/meetings/read returns stored person objects for people_mentioned and skipped-task assignees, no error_reason, and skipped-task entries with null task/history IDs. Created tasks remain database-owned and show their latest assignments/names from the existing task query. The full prompt, exact five-function extension, storage/status rules, exclusions, and implementation stages are in [zoom.md](implementation/zoom.md) and [zoom_description.md](implementation/zoom_description.md). Execution results and remaining limitations are recorded in core/test/validation.md.

## Excluded Zoom choices

- Decided to not implement the retained deprecated webhook design, periodic polling, or automatic session selection in this MVP.
- Decided to not require a purchased domain or select the deferred free-DNS/tunnel/managed-OAuth ideas for manual retrieval.
- Decided to not add frontend org_id to manual requests or expose the current selected UUID in normal reads.
- Decided to not assign an actual UUID to another internal meeting in the same organization.
- Decided to not replace processed meetings, fan out transcript changes to other organizations, or allow same-meeting concurrent retrieval.
- Decided to not add automatic processing or task matching; manual summary/new-task extraction is implemented. Distributed guards, legacy-data conversion, and separate schema-update programs remain excluded.
- Deployment and test results are recorded separately in test/validation.md; the full exclusion list remains at the end of the Zoom design document.
- Decided to not keep error_reason/general diagnostics, store created-task copies in the summary file, or refresh stored mentioned/skipped-task names on every read.
- Decided to not add extraction guards, initial stale-file cleanup, or request-specific temporary directories now. Backend conversion using the required named request timezone is approved.
- Decided to not default missing/invalid timezone input, derive the reference date from UTC/server/request time, ask the model to convert timestamps, or add a timezone-bearing due date.
- Decided to not retain exhaustive topic lists or split related grouped work solely because its actions have different owners/deadlines.
