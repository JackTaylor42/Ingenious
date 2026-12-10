# Backend tests

The suite covers the implemented backend and manual summary extension:

| Stage | Function and test map | Execution |
| --- | --- | --- |
| Server and Chat | [plan.md](plan.md) | Default suite; implemented runtime |
| Information | [information.md](information.md) | Enable through `--information-step 1` to `--information-step 12` |
| Zoom connection/access and meeting contracts | [zoom.md](zoom.md) | Implemented stages through 12; select with --zoom-step 12 |
| Manual summary extraction and revised meeting reads | [summary.md](summary.md) | Implemented; select stages 14–17 with --zoom-step 17 and --information-step 12 |
| RAG | [rag.md](rag.md) | Tests before implementation; select test_rag_*.py or -m rag; native database cases still require --database |

Information tests follow the 12 implementation steps in the design document. Each step includes unit tests for its functions and integration tests once their dependencies exist. Earlier steps remain selected as later ones are enabled. Missing selected functions fail; future steps are explicitly deselected. The default preserves the Server and Chat regression suite. Revised Information reader tests additionally require Zoom step 17; their obsolete diagnostic/string-people contracts have been replaced. Missing selected extraction functions fail rather than skip or xfail.

Run from the repository root using the existing environment:

- Server and Chat: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test -q`
- Both stages through Information step 5: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 5 -q`
- All unit cases: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 -m "not integration" -q`
- Integration cases: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 -m integration --database -q`
- Implemented baseline coverage: core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 --zoom-step 12 --database --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing
- All extraction/read contracts: use --information-step 12 --zoom-step 17 with the full suite and native wrapper below. New test files, per-function branches, isolation, and commands are in summary.md.

Native database tests use only an explicitly supplied dedicated `TEST_DATABASE_DSN`. Without `--database` they skip. The direct pytest commands above require the selected test schema to be initialized already; the workflow below prepares a fresh schema from the current SQL before running them. Offline tests prohibit external network connections and require no credentials. Pytest fixtures never create a database, replace an existing schema, install dependencies, or call a live model provider.

## Test database workflow

Use a running PostgreSQL 18 instance and an existing dedicated test database, separate from the application database. The user provisions this database and an account allowed to create schemas in it. The shared `core/.venv` must already contain the project dependencies.

Use the `TEST_DATABASE_DSN` default in `core/config.toml` or override it in the ignored `core/config.local.toml` with the test database's connection information. `DATABASE_DSN` is the application setting and is never a test fallback. The lifecycle scripts `core/bin/create_db.sh` and `delete_db.sh` act on `DATABASE_DSN`; they do not automatically create or reset the test database.

From the repository root, source `core/bin/source.sh` to activate the shared interpreter. The database test runner reads the TOML configuration. Source an explicit legacy environment file only during migration. Do not display credentials, dump connection values, or enable shell tracing.

The following wrapper is the fresh-schema workflow used for database verification:

1. Connect using `TEST_DATABASE_DSN` and create a uniquely named schema inside that database.
2. Execute the schema/seed transaction body from `core/db/create.sql`. Its `CREATE DATABASE` and psql `\connect` commands are excluded because the test database already exists.
3. Override `TEST_DATABASE_DSN` only in the pytest child environment, setting `search_path` to that schema. Application/test environment files and existing schemas remain unchanged.
4. Run Server and Chat tests and the selected Information milestones with `--database`. Fixtures create and clean up their own rows inside the selected schema.
5. Drop only the wrapper-created schema in `finally`, including after failing tests, and return pytest's exit status. Pytest owns rows; this external wrapper owns schema setup and cleanup.

```sh
source ./core/bin/source.sh
python core/test/run_database.py
```

This extraction assumes `create.sql` retains its outer `BEGIN;`/`COMMIT;` schema transaction. A setup error rolls that transaction back. The wrapper does not modify runtime/test files or existing public tables. Forced termination can prevent cleanup; if that happens, remove only the generated schema identified in its output from the dedicated test database.

To include implemented Information milestones, run `python core/test/run_database.py --information-step 1`. Extra arguments are forwarded to pytest. For native Information cases only, use `python core/test/run_database.py --information-step 1 -m "information and database"`. Advance the step only when its required functions exist; deselected or skipped cases do not establish correctness. Add the coverage options shown above when measuring coverage.

If `TEST_DATABASE_DSN` already selects a schema initialized from the current `create.sql`, a direct run is also supported:

```sh
source ./core/bin/source.sh
python -m pytest -c core/test/pyproject.toml core/test --database -q
```

That direct command does not apply schema changes or create/drop schemas. An old schema can produce misleading results after SQL changes, so use the fresh-schema wrapper for current-schema verification. No backend server, running worker, provider key, or real model call is required for these tests.

[validation.md](validation.md) records actual results. Collection proves that tests can be discovered; it does not prove that unimplemented functions pass. The Information suite defines documented branches ahead of implementation. Actual full branch coverage requires running the completed functions and reviewing the coverage report.

## Current preparation status

Manual extraction tests and revised stale reader cases are prepared on the server before implementation. This revision does not run pytest, collection, the native schema wrapper, or live services. Static syntax/document checks are not execution results. Keep validation.md's historical counts unchanged; record future runs there only after execution.

The new contracts do not demand concurrency safeguards, request-specific temporary folders, task matching, or timezone conversion that the approved MVP excludes.
