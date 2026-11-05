# Chat backend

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

## Start

From the repository root:

```sh
./core/bin/db_create.sh
./core/bin/start.sh
```

Creation runs `db/create.sql` and seeds dev user **ingenious admin** (user ID **1**), organization **Ingenious**, and the user's Executive membership and leadership. It fails if the database already exists. `start.sh` runs the backend in the foreground at `http://127.0.0.1:8000`. Wait for `Application startup complete`; use another terminal for calls.

All scripts load their environment through `source.sh`. They accept an optional environment-file path, for example `./core/bin/start.sh /absolute/path/to/environment-file`.

## API

`POST /chat` accepts an existing integer user ID and `args.prompt`:

```sh
curl --no-buffer --show-error \
  --header 'Content-Type: application/json' \
  --data '{"user_id":1,"args":{"prompt":"Reply with exactly: READY"}}' \
  http://127.0.0.1:8000/chat
```

Responses stream text through SSE, followed by `event: done` with `{"error": false}` after saving. Failures after streaming starts send `event: error`, then `done` with `{"error": true}`. Malformed JSON returns HTTP 400; valid JSON with invalid chat fields returns 422, unknown users 422, and an already-active user 409. A valid envelope is recorded before prompt validation; an invalid prompt leaves a Request record without Messages. Later calls with the same ID reuse saved history. Provider/model selection is configured by the backend.

This is the only application API. FastAPI documentation is available at `/docs`, `/redoc`, and `/openapi.json`.

## Stop or reset

In another terminal, from the repository root:

```sh
./core/bin/stop.sh
./core/bin/db_delete.sh
```

`stop.sh` waits for backend exit. `db_delete.sh` runs `db/delete.sql` and permanently removes the configured application database and its data; it fails if connections remain. PostgreSQL itself stays running. To start fresh, run `db_create.sh` and `start.sh` again. For a normal restart that preserves history, omit `db_delete.sh` and `db_create.sh`.
