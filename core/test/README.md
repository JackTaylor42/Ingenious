# Backend tests

The suite has two implementation stages:

| Stage | Function and test map | Execution |
| --- | --- | --- |
| Server and Chat | [plan.md](plan.md) | Default suite; implemented runtime |
| Information | [information.md](information.md) | Enable through `--information-step 1` to `--information-step 12` |

Information tests follow the 12 implementation steps in the design document. Each step includes unit tests for its functions and integration tests once their dependencies exist. Earlier steps remain selected as later ones are enabled. Missing selected functions fail; future steps are explicitly deselected. The default preserves the Server and Chat regression suite while Information is implemented.

Run from the repository root using the existing environment:

- Server and Chat: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test -q`
- Both stages through Information step 5: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 5 -q`
- All unit cases: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 -m "not integration" -q`
- Integration cases: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 -m integration --database -q`
- Full coverage: `core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test --information-step 12 --database --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing`

Native database tests use only an explicitly supplied dedicated `TEST_DATABASE_DSN` and the actual initialized schema. Without `--database` they skip. Offline tests prohibit external network connections and require no credentials. Tests never create a database, replace a schema, install dependencies, or call a live model provider.

[validation.md](validation.md) records actual results. Collection proves that tests can be discovered; it does not prove that unimplemented functions pass. The Information suite defines documented branches ahead of implementation. Actual full branch coverage requires running the completed functions and reviewing the coverage report.
