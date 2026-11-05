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

For `create_db.sh` and `delete_db.sh`, supply `host`, `port`, `dbname`, and `user` as space-separated keyword settings with unquoted values containing no spaces. An optional `password` setting is passed through `PGPASSWORD`; otherwise supply authentication through the environment.

## Start

Install the Ubuntu service once:

```sh
sudo install -m 644 core/ingenious.service /etc/systemd/system/ingenious.service
sudo systemctl daemon-reload
sudo systemctl enable ingenious.service
```

From the repository root:

```sh
./core/bin/create_db.sh
./core/bin/start.sh
```

Creation runs `db/create.sql` and seeds dev user **ingenious admin** (user ID **1**), organization **Ingenious**, and the user's Executive membership and leadership. It fails if the database already exists. Run creation only for an absent database. On Ubuntu, `start.sh` starts the systemd-managed Granian backend on HTTPS port 443 with HTTP/2 support, using `core.crt` and `core.key` from the repository root. The service runs as `ubuntu` with only the port-binding capability. It starts after a VM reboot and restarts after a clean, unrequested exit. A crash or startup failure leaves it stopped; HTTP errors do not restart a running backend.

All scripts load their environment through `source.sh`. The managed backend loads `core/.env`; configure an alternate file as an argument to `ExecStart` in `ingenious.service`, then reinstall the unit and reload systemd. The other scripts retain their optional environment-file argument. View service state with `sudo systemctl status ingenious.service`.

## API

`POST /chat` accepts an existing integer user ID and `args.prompt`:

```sh
curl --no-buffer --show-error \
  --cacert core.crt \
  --header 'Content-Type: application/json' \
  --data '{"user_id":1,"args":{"prompt":"Reply with exactly: READY"}}' \
  https://34.46.152.14/chat
```

Responses stream text through SSE, followed by `event: done` with `{"error": false}` after saving. Failures after streaming starts send `event: error`, then `done` with `{"error": true}`. Malformed JSON returns HTTP 400; valid JSON with invalid chat fields returns 422, unknown users 422, and an already-active user 409. A valid envelope is recorded before prompt validation; an invalid prompt leaves a Request record without Messages. Later calls with the same ID reuse saved history. Provider/model selection is configured by the backend.

This is the only application API. FastAPI documentation is available at `/docs`, `/redoc`, and `/openapi.json`.

## Stop or reset

In another terminal, from the repository root:

```sh
./core/bin/stop.sh
./core/bin/delete_db.sh
```

`stop.sh` deliberately stops the systemd service and waits for backend exit. It stays stopped until `start.sh` or the next VM reboot. To keep it stopped across VM reboots, run `sudo systemctl disable --now ingenious.service`. `delete_db.sh` runs `db/delete.sql` and permanently removes the configured application database and its data; it fails if connections remain. PostgreSQL itself stays running. To start fresh, run `create_db.sh` and `start.sh` again. For a normal restart that preserves history, omit `delete_db.sh` and `create_db.sh`.
