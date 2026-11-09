# Manual summary extraction unit and integration tests

The summary runner uses one model invocation and the sole summary_submission tool. test_summary_agent.py covers input/prompt/tool contracts, native submission failures, repeated submissions, startup fallback, timeout, and cleanup. Native summary integration retains timezone and persistence coverage.


POST /meetings/summary and the meeting reader are implemented, including required timezone, date-only model context, and the broader grouped-task prompt. The contracts below verify this behavior; actual execution results are recorded in validation.md. These contracts follow [zoom.md](../implementation/zoom.md#manual-summary-extraction-implementation) and [zoom_description.md](../implementation/zoom_description.md#manual-summary-extraction-post-meetingssummary). Actual execution, coverage, and deployment evidence is recorded in validation.md. Static syntax checks alone do not establish passing behavior or coverage.

## Stages and selection

The existing --zoom-step option remains cumulative and defaults to 0. Steps 1–12 select implemented Zoom behavior. Step 13 is documentation maintenance. The extraction contracts select steps 14–17; step 18 in the implementation plan is documentation maintenance, not a runtime test stage.

| Step | Runtime work | Prepared tests |
| --- | --- | --- |
| 14 | Configurable build_agent prompt/tools, run_summary_agent, native summary_submission | test_summary_agent.py; test_summary_tools.py |
| 15 | insert_meeting_snapshot and set_meeting_summary_status | test_summary_sql.py; test_summary_postgres.py |
| 16 | handle_generate_meeting_summary and explicit POST route | test_summary_handlers.py; test_summary_routes.py; test_summary_integration.py |
| 17 | Four-field summary reader and current-assignee query projection | Revised test_information_helpers.py, test_information_meetings.py, test_information_integration.py and test_information_postgres.py; test_summary_postgres.py and test_summary_integration.py |
| 18 | Documentation maintenance | No execution stage or runtime coverage claim |

Updated Information reader cases carry both their existing information marker and zoom(17); enable --information-step 12 and --zoom-step 17 to include all of them. The old diagnostic-filter tests are removed, not retained as backward-compatibility requirements. Existing non-reader Information and chat contracts remain in place. Their historical validation counts are unchanged.

Selected missing functions/modules/routes are failures, never skips or xfails. New modules are loaded inside test bodies so an absent implementation is explicit rather than a collection-time import error. Native database cases still require --database and TEST_DATABASE_DSN; without the native option they are the existing explicit database skips. No test provisions dependencies or calls a live Zoom/model provider.

## Function and branch map

| Function | Unit contract | Integration contract |
| --- | --- | --- |
| build_agent, modified | test_summary_agent.py: custom prompt/tools, empty custom tools without the weather registry, unchanged chat defaults, provider/construction cleanup; existing test_build_agent.py retains provider/error branches | Native scripted graph receives only summary_submission through the standalone runner |
| summary_submission, new | test_summary_tools.py: native input schema, string-list decisions/to_dos, complete round-trip JSON, empty lists/unassigned/null dates, wrong meeting ID accepted, repeated overwrite, invalid typed inputs, file failure/cancellation, no submitted content in success result | Real native tool graph in test_summary_agent.py and full API workflow in test_summary_integration.py |
| run_summary_agent, new | test_summary_agent.py: configured ordering, startup fallback/exhaustion, invocation timeout, client cleanup and cleanup failure | Native model/tool execution: full source/local-date/ID/roster inputs without a UTC timestamp, exact revised approved prompt, repeated submissions, unknown/invalid/malformed tool calls, tool failure followed by correction, provider failure/cancellation after submission, no fallback after effects |
| insert_meeting_snapshot, new | test_summary_sql.py: complete state, meeting source, no copied ID/editor/timestamp, caller-owned SQL, execute/fetch errors and cancellation | test_summary_postgres.py: actual source constraint, generated history metadata, date/text[] values, transaction rollback; API-generated histories with editor NULL |
| set_meeting_summary_status, new | test_summary_sql.py: pending/ready/error, selected internal ID, affected and zero rows, caller ownership, execute failure/cancellation | test_summary_postgres.py: selected-row-only updates, rollback with tasks and separate error commit |
| handle_generate_meeting_summary, new | test_summary_handlers.py: request IDs/types, current roles, missing/processed meeting, pending/error source, unavailable-ready-source transcript-only error, eligible retries, required named timezone and 422/no-mutation validation, UTC/local day boundaries and historical daylight-saving dates, date-only full inputs, no DB connection during model call, result validation, current member check, individual visibility skip, final-file-before-ready order, status/file/DB/config failures, cleanup, cancellation, core-relative directories | test_summary_integration.py: actual parser, route, local-date context, unchanged stored start/date-only deadlines, grouped-action persistence/whole-group visibility skips, invalid timezone with unchanged artifacts/statuses, agent runner, tool execution, files, native SQL, all/executives task visibility, no chat writes, processed rejection, source history, rollback of whole task batch, no orphan ownership rows, retry without duplicate tasks, retained final file after failed status, no matching existing tasks, selected meeting only |
| load_meeting_summary, modified | Revised Information helper cases: four fields, stored people, skipped-task shape/null IDs, removed error_reason, malformed fields/persons/dates, empty/unavailable fields, core-relative paths and cancellation | Real artifact reader with stable skipped-task ordering; full generation followed by meeting read |
| load_organization_tasks, modified | Existing SQL caller-ownership/filter tests remain; the baseline row-shape assertion allows only the added assignee_people projection | test_summary_postgres.py: current ordered/deduplicated names, missing/deleted identities, empty latest assignment; test_summary_integration.py: changed assignment and renamed user appear in the existing query |
| handle_read_meeting, modified | Revised test_information_meetings.py: current access/counts/latest snapshots, stored mentioned/skipped-task people, no error_reason, no diagnostic lookup or per-task name lookup | Stored names remain unchanged after users are renamed; created tasks show their latest state and current names |
| Explicit route registration | test_summary_routes.py: one POST route with correct handler/204, real common-parser errors before model, method errors | Actual main.app registration is used by native API workflows |

SQL function tests receive a caller-owned connection and may not commit, create connections, or translate provider/permission errors. Handler tests audit model/SQL calls rather than recreate membership, visibility, or persistence business logic. Native PostgreSQL tests establish SQL meaning and transaction behavior separately from the boundary doubles.

## Invocation and fixture contracts

The revised runner is called as run_summary_agent(runners, transcript, meeting_id, meeting_date, members). meeting_date is a Python date calculated by the handler from the stored actual_time and required args.timezone; the model receives its YYYY-MM-DD representation, without the UTC timestamp. Fixture requests explicitly include UTC where timezone conversion is not the subject, preserving unrelated expectations; this is not an API fallback. Its provider construction uses build_agent(candidate, state, system_prompt=the_fixed_prompt, tools=the_native_tool_list), retaining the original chat defaults when those options are absent. This makes the model boundary replaceable in tests without a production dependency-injection layer.

The tool is a native callable tool named summary_submission, exercised through ainvoke and its native input schema. It declares exactly meeting_id, topics, decisions, people_mentioned, and tasks; task fields are task_name, overview, to_dos, assignees, and due_date. Status, IDs, ownership and visibility remain backend-controlled.

summary_support.py supplies fixed non-secret source data, roster/person/task examples, SQL/model boundary spies, and a scripted native model that supports both asynchronous invoke and streaming. It never substitutes production validation or task-application logic. Existing test-only construction and PostgreSQL fixtures are reused.

Filesystem cases replace module file-location anchors and environment directory settings so every source, temporary submission, and final artifact stays inside pytest tmp_path. Relative-path cases use the same core-root rule as production. No test writes submissions under the deployment's real core/data. Native cases use the dedicated fresh-schema wrapper and its existing cleanup; they never reset application rows.

## Approved state and persistence boundaries

- Current Executive/Leader authority; summary pending/error only; ready rejects before generation.
- Require a valid IANA args.timezone. Missing, blank, wrong-type, unknown, or raw-offset inputs return 422 without model execution, file replacement, task creation, or either status update.
- Convert the actual start instant to the requested named zone before extracting its date; cover UTC, previous/next local days, and winter/summer dates so a current fixed offset cannot replace the historical zone rules. Do not use scheduled time or a frontend meeting_date override.
- Transcript pending/error rejects without status changes. An unavailable ready source file changes transcript_status to error and leaves summary_status unchanged.
- Any model/tool/result error, invalid organization user ID, or application failure prevents success and attempts summary error after rollback.
- Unknown user IDs are not silently removed. An executives-only task with any ordinary Member assignee is skipped as a whole; other tasks proceed. Empty tasks/all skipped are valid ready outcomes.
- All applicable task ownership/history rows, final-file save, and ready status precede one successful transaction commit. Histories identify the meeting, not a manual editor.
- A failed transaction leaves no task/history batch or orphan task ownership. A final file may remain after database failure and be replaced on retry.
- Final JSON contains only topics, decisions, stored people_mentioned and visibility-skipped not_applied. It contains no created tasks or error_reason. Skipped IDs are null.
- Mentioned people and skipped-task assignees retain generation-time IDs/names. Created tasks show their latest assignments/names from the database query.
- Requested temporary files are cleaned at the end. Wrong-ID files may remain; repeated successful tool calls overwrite their meeting-ID path.
- Dates remain PostgreSQL date values and stored start instants remain unchanged. Decisions/to_dos are string lists. The exact revised prompt resolves relative deadlines from the supplied local date and groups related commitments into broader outcomes, keeping concrete actions in to_dos and using short topics. The tests verify prompt/data wiring and persistence of scripted grouped output, not live model judgment or deadline arithmetic.

## Commands

Use these commands to verify the revised contract; actual runs are recorded in validation.md. Historical validation remains distinct from verification of the timezone/date-input and revised prompt.

- Implemented baseline: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin --information-step 12 --zoom-step 12.
- New function units and native graph cases through stage 14: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 core/.venv/bin/python -m pytest -p pytest_asyncio.plugin -c core/test/pyproject.toml core/test/test_summary_agent.py core/test/test_summary_tools.py --zoom-step 14.
- All offline contracts: PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 core/.venv/bin/python -m pytest -p pytest_asyncio.plugin -c core/test/pyproject.toml core/test --information-step 12 --zoom-step 17 -m "not database".
- Full native regression: source core/bin/source.sh, then PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python core/test/run_database.py -p pytest_asyncio.plugin --information-step 12 --zoom-step 17.
- Statement/branch coverage: add -p pytest_cov --cov=core --cov-config=core/test/pyproject.toml --cov-branch --cov-report=term-missing to that full regression command.

Record actual execution results separately in validation.md. Prepared branch cases and syntax checks are not measured coverage; implementation may expose additional branches that need meaningful cases.

## Excluded testing claims

- Decided to not execute or collect tests, call providers, install dependencies, inspect credential contents, or modify runtime code during this preparation.
- Decided to not claim that timezone/date-input or revised grouping behavior passes without execution evidence.
- Decided to not use live LLM output to establish deterministic extraction quality; scripted output verifies the prompt/data/tool/storage contract.
- Decided to not require task matching, automatic workers/webhooks, another Zoom access check, a timezone database column, or per-viewer due-date conversion. Backend conversion using the required named request timezone is now part of the contract.
- Decided to not introduce tests demanding new summary/transcript coordination, initial stale-file deletion, per-request folders, or race/crash/ambiguous-commit duplicate guarantees.
- Decided to not enforce submitted/requested meeting-ID equality before writing, reject repeated valid calls, or clean wrong-ID leftovers.
- Decided to not preserve obsolete diagnostic messages, string-only mentioned people, error_reason, or created-task copies in final JSON as compatibility behavior.


## Scope of this test revision

Only summary_support.py, test_summary_agent.py, test_summary_handlers.py, test_summary_integration.py, test_summary_routes.py, and this guide are changed. Dedicated SQL, submission-schema, reader, OAuth, chat, and other Information test files are outside this revision and were not opened or changed. Their persistence/schema behaviors did not change.

The native graph uses scripted submissions. It establishes that the revised approved prompt is supplied and that grouped tasks/actions/assignees survive the pipeline; it does not demonstrate an LLM's ability to distinguish incidental chat or infer the intended grouping from arbitrary source text.
