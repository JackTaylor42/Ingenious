# RAG tests before implementation

These tests specify the approved behavior in `core/implementation/rag.md` and `chunk_description.md`. They deliberately fail for missing implementation. This change adds no runtime code, schema, dependencies, or model downloads. Existing tests change only where the planned interfaces change or a shared fixture must support a new caller.

## Test layers

| Files | Responsibility |
| --- | --- |
| test_rag_chunking.py | Exact meeting boundaries, task rendering, token limits, original-source offsets, and real splitter integration |
| test_rag_embedding.py | Local model validation, inference output, batch size, concurrency, cancellation, and shield return values |
| test_rag_sql.py | SQL helper inputs, parameterization, caller-owned transactions, empty inputs, and propagation of database failures |
| test_rag_indexing.py | Preparation, complete-source writes, generated IDs, commit ordering, failure isolation, and keyword publication |
| test_rag_keyword.py | Native Tantivy schema, composite identities, replacement/deletion, eligibility, and the complete hit-100 tie group |
| test_rag_ranking.py | RRF arithmetic, cosine MMR, three-history limits, deterministic ties, and overlap unions |
| test_rag_retrieval.py | Candidate collection, filters, independent search failures, query sizing, combined history restriction, and late passage loading |
| test_rag_sources_tools.py | Exact file reads, reusable history assembly, native tool schemas/results, caller identity, authorization, and failed tool messages |
| test_rag_handlers.py | Every affected mutation handler's post-commit indexing/deletion calls and meeting replacement ordering |
| test_rag_chat.py | App workflow and terminology in the system prompt, timezone parsing, explicit agent construction, bound caller context, optional resource startup, and complete tool persistence without new SSE events |
| test_rag_postgres.py | Actual constraints, transactions, pgvector ranking, access and metadata filters, cascades, passage reconstruction, and source API success after inference failure |
| test_rag_pipeline.py | Source-to-index-to-hybrid-search composition with real PostgreSQL, Tantivy, tokenizer, splitters, and files; only model output is scripted |

Unit tests replace external boundaries, not the algorithm under test. Ranking expectations use explicit mathematical cases. Native integration tests exercise real libraries and storage. Missing implementation is a failure, including when it prevents fixture setup; it is never an xfail or dependency skip. Only an unavailable native prerequisite or the existing explicit database opt-in can skip its integration cases.

## Function and branch map

| Function or changed caller | Cases and test files |
| --- | --- |
| count_tokens | Empty, ordinary, Unicode, excluded special tokens, and a tokenizer previously configured to truncate: chunking |
| meeting_bodies | Empty, empty headings, preamble, unheaded body, orphan subheading, section lead-in, repeated heading occurrences, fenced/quoted/list-nested headings, unsupported headings, and Unicode line separators: chunking |
| chunk_meeting_summary | 499/500/501 tokens, heading tokens excluded, inherited metadata, oversized splitter output, repeated text positions, UTF-8 characters, LF/CRLF/CR, and exact byte recovery: chunking |
| render_task_snapshot | Empty and nonempty fields, preserved whitespace/order/Unicode, exact labels, no added final newline, no mutable metadata, and no input mutation: chunking |
| chunk_task_snapshot | Whole snapshots, exact 499/500/501 content-token thresholds, oversized plain-text splitting, and character-offset recovery: chunking |
| load_embedding_model | Missing local files, valid session, invalid input names/output width, failed session construction, and offline real-model smoke test when provisioned: embedding |
| _embed_batch | CLS versus pooled output, padding different lengths, normalized 384-vectors, NaN/infinite/zero/wrong-width/wrong-batch output, and 510/511 content tokens including specials: embedding |
| embed_texts | Empty input, absent model, batches of 1/4/5/9, output order, one active call across callers, first failed batch, cancellation while waiting, and cancellation during native work: embedding |
| shield_operation | Return a value, return None, preserve the original exception; inference and writer integration also verify waiting for blocking work before releasing ownership: embedding, indexing; existing guard tests remain applicable |
| save_meeting_chunks, save_task_chunks | Caller connection, bound values, RETURNING IDs, empty input, execute/fetch failure and cancellation, generated integer IDs, invalid ranges/vectors/parents, unique task ranges, and whole-batch rollback: SQL, PostgreSQL |
| delete_meeting_chunks | Caller transaction, parameterized meeting identity, row-count operation, execute failure and cancellation; guarded replacement deletes old rows: SQL, handlers |
| load_visible_chunk_keys | Empty scope, bound organization/date/assignment/timezone data, execute/fetch failure and cancellation, and cascading source deletion: SQL, PostgreSQL |
| load_chunks | Empty keys, caller transaction, source identity lookup, execute/fetch failure and cancellation, missing/deleted rows, and accessible task despite inaccessible source meeting: SQL, PostgreSQL |
| load_chunk_passages | Task character offsets versus meeting bytes, source identities and organization metadata, historical label, complete/incomplete status, nullable due date, assignees, visibility, and meeting/manual provenance from the selected history rather than the latest row, no model-facing chunk IDs, caller-local timestamps, missing file omission, empty input, and no second authorization check: PostgreSQL; selected-only loading: retrieval |
| load_task_histories | Requested history IDs rather than task IDs, duplicate/missing IDs, empty input, and unchanged caller transaction: SQL, PostgreSQL |
| insert_task | Both manual and meeting-created tasks return task and first-history IDs while retaining snapshot insertion/failure behavior: updated test_information_sql.py; task creation and extraction callers use that result: handlers and affected existing tests |
| open_keyword_index | New and reopened index, indexed-but-unstored body, exact identity fields, and invalid directory: keyword |
| delete_keyword_chunks | Each source type, whole source versus selected chunk IDs, other sources preserved, and no internal commit: keyword and indexing |
| upsert_keyword_chunks | Exact identity replacement, same chunk ID in other sources preserved, delete before add, no internal commit, and no input mutation: keyword |
| search_keyword_chunks | Zero terms, unmatched terms, 0/1/99/100 hits, 145 equal scores crossing 100, descending-score boundary termination, eligible-key filtering before cutoff, and application tie order: keyword |
| prepare_task_chunks, prepare_meeting_chunks | Complete embeddings attached in order without IDs/input mutation, embedding failure propagates without a partial result: indexing |
| embed_index_task_history | Deduplicated source IDs, empty/deleted inputs, all-source preparation, actual saved IDs published after commit, preparation/save/commit/keyword failures, later sources still attempted, cancellation stops later work, safe logs: indexing |
| embed_index_meeting_summary | Success, preparation/save/keyword failures, no readiness mutation, and post-commit publication: indexing; existing guard and ready-source ordering: handlers |
| publish_keyword_changes | Successful delete/upsert/one commit/reload, lock held through reload, each failure stage, rollback before commit only, no retry, and cancellation waits for native completion: indexing |
| load_search_scope | All permitted organizations, explicit permitted or inaccessible org, Member/Executive roles, current task visibility, and task/meeting visibility independence: retrieval, PostgreSQL |
| keyword_search_chunks | All dependency failure stages return empty, tie extension survives the history restriction, filters forwarded, and no source-text loading: retrieval, pipeline |
| semantic_search_chunks | SQL failure returns empty, exact cosine competition across both source types, readiness/access filters, hard global 100 before history cap, indexed assignee/due dates, caller-local creation dates, and registration rather than occurrence time: retrieval, PostgreSQL |
| reciprocal_rank_fusion | Neither/one/both rankings, exact reciprocal-rank sums, configurable constant, full composite identity, equal weights, meeting-first/chunk-ID ties, and no input mutation: ranking |
| limit_task_histories | Empty/count limits, first three distinct histories, multiple chunks per admitted history, later tasks and meetings retained, no grouping by parent ID alone, and stop consuming at the output limit: ranking |
| select_mmr_chunks | Empty pool, zero/small/large result limits, cosine rather than RRF relevance, diverse alternative to a duplicate, vector scale invariance, negative redundancy clamping, weak matches retained, and no input mutation: ranking |
| merge_passage_ranges | Task/meeting overlap, all permutations of a transitive overlap, contained ranges, contributing chunk IDs, and empty/disjoint/touching/different-source/different-history/repeated-heading separation: ranking |
| search_chunks | Successful/empty/failed legs, query embedding failure and keyword fallback, semantic SQL failure with usable query vector, cancellation at each async boundary, 510 accepted/511 rejected, blank query, reversed dates, filter forwarding, combined three-history limit, maximum ten selections, and recovery after MMR only: retrieval |
| read_task_history | Shared query, ordered current/historical labels, organization metadata, caller role, linked-meeting visibility and existing editor/assignee resolution: sources/tools and updated test_information_tasks.py |
| handle_read_task_history | Existing request/session/ID/access errors, connection ownership, complete fields plus organization/status additions, and empty history: updated test_information_tasks.py and existing information handler cases |
| load_meeting_markdown | Full file and selected byte range, Unicode, LF/CRLF preserved, missing file, incomplete byte read, invalid UTF-8, and only one supplied bound: sources/tools |
| build_tools and search_information | Six native tools including existing weather, hidden actor/resources/timezone/runtime, exposed search filters, no-argument organization discovery, and forwarded filters with bound caller/timezone: sources/tools |
| get_task_history | Full source with caller-local timestamp and unchanged due date, controlled access error, real invocation ID, and unexpected error left to chat: sources/tools |
| get_meeting_summary | Only IDs and complete Markdown, access error, pending source avoids file read, and expected file/decode/range errors become failed native tool messages: sources/tools |
| get_my_organizations | Bound user identity, only organization IDs/names, and controlled expected failure: sources/tools |
| get_organization_roster | Membership check before roster read, caller identity, member positions including Leader/Executive, controlled denied result, and native graph continuation after failure: sources/tools |
| lifespan | Independent model/index startup failures preserve ordinary backend resources and shutdown; existing required-resource failures remain covered: chat and existing test_lifetime.py |
| parse_chat_input | Valid timezone families, missing/invalid timezone types/names, original prompt preservation, unchanged prompt validation, and ignored frontend overrides: chat and updated test_input.py |
| handle_chat | Admission/guard/profile/input/history order; failure or cancellation at each stage; busy/unknown user behavior; timezone-bearing ASGI requests: updated test_chat.py, test_backend.py, and native chat cases |
| run_agent | Tools assembled once, visible profile/timezone with backend-only request ID omitted, complete tool result persistence and unchanged assistant text SSE; fallback, cancellation, budget, saving and cleanup branches remain in test_streaming.py and test_server_chat_branches.py |
| build_agent | Exactly three required positional-or-named arguments, supplied prompt/tools including an empty list, provider variants, construction and cleanup failures/cancellation: chat, updated test_build_agent.py and test_summary_agent.py |
| run_summary_agent | Explicit extraction prompt/submission tools, fallback, failure after submission, repeated submissions, cancellation/budget and owned-client cleanup: updated test_summary_agent.py and test_summary_integration.py |
| handle_create_task; handle_change_task_overview/to_dos/due_date/status/visibility/assignees | Every route indexes exactly the newly returned history IDs after source commit and preserves HTTP results: handlers; existing validation/transaction branches remain in information tests |
| handle_generate_meeting_summary; handle_change_meeting_visibility | Generated-task histories indexed after commit; linked visibility snapshots only when requested; ready status unchanged: handlers and existing summary/information tests |
| handle_zoom_meeting_transcript | Old chunks deleted during guarded replacement, saved Markdown and ready status precede embedding, guard retained until indexing completes, normal 204: handlers; existing source-save/error branches remain in Zoom tests |
| handle_change_member_role; handle_remove_member; handle_leave_organization; handle_delete_user | Assignment-cleanup snapshots indexed after commit; existing source/API behavior preserved: handlers and affected existing membership/user tests |
| handle_delete_task; handle_delete_meeting; handle_delete_organization | Source IDs captured before cascade and Tantivy deletion after commit; meeting deletion preserves task history: handlers, PostgreSQL and pipeline |

The map describes contract branches, not measured execution coverage. Code does not yet exist for most planned functions, so exhaustive implementation-branch coverage cannot be certified now. Once implemented, run branch coverage on the affected modules and add cases for any uncovered meaningful branches. Do not count missing functions, skipped native tests, or collection as passing coverage.

## Fixture contracts

`rag_support.py` supplies ordinary dictionaries and boundary doubles, not a second RAG implementation. Candidate identities are `(source_type, parent_id, chunk_id)`. Test candidate dictionaries use `score`, one-based `rank`, and fused `rrf_score`; task candidates include `task_id` and `task_history_id`. Prepared chunks include transient `text`; saved chunk results supply generated `chunk_id` and ranges. Recovered passages expose source metadata and text without embeddings or internal scores.

Public task passages use Task completion status as complete or incomplete and always include Task due date, using None/JSON null when absent. Return Assignee user IDs as the snapshot's user-ID list and Task visibility as all or executives. Return Produced by as meeting or manual edition, Source meeting ID, and Editor user ID; include both ID keys and set the inapplicable one to None/JSON null. All values belong to the selected snapshot, independently of its current/historical label. The roster tool returns Organization ID and Members; member keys are User ID, Username, First name, Last name, and Position. The effective leader is displayed as Leader/Executive, with other positions unchanged. Chunk IDs remain internal and are omitted from public task and meeting passages.

Public meeting passages return every meetings row field through the readable label mapping, including Registered by user ID for the row's user_id; database columns retain their existing names. Include heading/subheading, nullable fields as None/JSON null, and scheduled/actual/registration timestamps in the caller timezone. Public passage dictionaries use the readable model-facing keys from the mapping, while SQL/candidate descriptors retain their internal names. Meeting offsets are omitted; task offsets use Source start index and Source end index. Task history IDs use Task history/snapshot ID. Processing fields use Zoom summary processing status and Summary/task extraction processing status. The exact mapping and examples are in core/implementation/rag.md. Native passage tests cover nullable and populated meeting fields, all three summary processing states, both visibilities, and caller-local timestamps.

Shared resources use `session`, `tokenizer`, `index`, `writer`, `inference_lock`, and `writer_lock`; index preparation constructs splitters within the token budget remaining after each title. The fixture scope maps each organization ID to allowed visibility values. Caller state includes authenticated identity, pool, validated timezone, profile, and shared search resources. These concrete fixture names make the planned Python contracts executable without adding a configuration or data-transfer class.

The tiny in-memory tokenizer has two special tokens and predictable whitespace-delimited content tokens. It tests arithmetic and thresholds without downloading model artifacts. The provisioned-model case separately checks real ONNX output; it does not claim retrieval quality or a measured fit in 1 GB RAM.

## Running the scoped checks

Run from the repository root with the existing environment:

```sh
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_rag_*.py --collect-only -q
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_rag_*.py -m 'not integration' -q
core/.venv/bin/python -m pytest -c core/test/pyproject.toml core/test/test_rag_*.py -m integration -q
```

Database cases use the existing `--database` opt-in and dedicated `TEST_DATABASE_DSN`; no application-database fallback. After the user provisions PostgreSQL/pgvector, use the existing isolated-schema wrapper:

```sh
source ./core/bin/source.sh
python core/test/run_database.py -m 'rag and database'
```

The wrapper prepares only its temporary schema from the current create.sql and removes that schema afterward. It does not implement the new chunk schema. Until runtime/schema implementation, these cases remain red even when the database is reachable. Never display connection settings or credential file contents.

After implementation, add `--cov=utils.search --cov=utils.db.chunks --cov=utils.information.tasks --cov=utils.information.meetings --cov=utils.common.guards --cov=handlers.chat --cov=utils.harness.agent --cov=utils.harness.toolbox --cov-branch --cov-config=core/test/pyproject.toml --cov-report=term-missing` to the selected pytest runs, and review uncovered branches against this map. Mutation handler coverage also uses the affected existing Information/Zoom cases with `--information-step=12 --zoom-step=17`.

No new live-provider test is required. Native integration prerequisites are the approved parser/splitters, Tantivy, NumPy/ONNX Runtime and local matching model artifacts, plus PostgreSQL/pgvector. They are user-provisioned; these tests install nothing.

## Deliberate limits

No tests introduce rejected features: citations, conviction gate, weak-match cutoff, revision checks, saved-chat reauthorization, a new stale-scope protocol, retries, rebuild/backfill, reindexing repair, snapshot collapse, extra RAG token budgets, or guaranteed distinct-task counts. Literal keyword parsing, exact artifact paths, and writer heap sizing remain deployment choices; tests do not silently settle them.

The Swift timezone payload change is not executed by Python tests. Backend parsing and the timezone-bearing ASGI contract are covered; native iOS execution still needs its own environment. The existing unrelated server-chat plan-document audit is excluded from the affected regression command rather than rewritten as part of this work.

## Recorded execution, December 6, 2026

The new suite collects 316 parameterized cases. Before implementation its execution reports 204 failed assertions/contracts, 34 fixture setup errors, 2 passes, and 76 skipped cases. Missing planned modules/functions account for the setup failures; unavailable native libraries and the database opt-in account for skips. These results are an intentional red baseline, not successful RAG validation.

The scoped affected regression run reports 700 passed, 73 failed, 26 skipped and one unrelated plan-document audit deselected. Its selected files are test_build_agent.py, test_summary_agent.py, test_summary_integration.py, test_summary_handlers.py, test_information_sql.py, test_information_tasks.py, test_information_members.py, test_information_organizations.py, test_information_users.py, test_information_meetings.py, test_zoom_meeting_handlers.py, test_chat.py, test_input.py, test_backend.py, test_streaming.py, test_server_chat_branches.py, test_lifetime.py and test_contract_surface.py. The failures include the intentionally changed constructor, profile/timezone and first-history-ID contracts awaiting runtime edits. Use `--information-step=12 --zoom-step=17 --deselect=test_contract_surface.py::test_test_plan_covers_the_current_catalog` for that selection.

The native database wrapper was also attempted after loading the authorized environment. It stopped with OperationalError because the dedicated server refused the connection, before schema preparation or test execution. NumPy, ONNX Runtime, Tantivy, semantic-text-splitter, and markdown-it-py are unavailable in the current interpreter. No dependency was installed or runtime file changed. Python syntax checks and `git diff --check` pass.

## Server verification, December 7, 2026

Applied the readable task/meeting metadata, nullable dates, snapshot provenance, complete meeting fields, hidden meeting offsets/chunk IDs, roster positions, and app-context system prompt to /home/ubuntu/Ingenious on the server. The local checkout was restored to its last commit; existing server implementation work was preserved.

The focused test_rag_chat.py, test_rag_sources_tools.py, and test_rag_retrieval.py run passed 85 tests. The dedicated-database wrapper passed all 67 RAG database integration tests, including source recovery and hybrid search, and removed its temporary schema afterward. No live model-provider call or production-data rewrite was needed. Changed Python syntax and scoped diff checks passed.

Restarted ingenious.service and verified an HTTP 200 response from the backend HTTPS OpenAPI endpoint. Earlier red-baseline results above remain the historical test-first record.

## Consistent full-source tool labels

get_task_history, get_meeting_summary, and get_my_organizations use the same readable naming style as RAG and roster results. Tests check exact top-level keys, nested task/person labels, editor/assignee IDs and names, nullable due dates, caller-local timestamps, original Markdown preservation, empty history, no source-result mutation, and continued omission of inaccessible meeting details. The shared HTTP reader remains unchanged and is covered separately by existing history endpoint tests.

Verified full-source/discovery label alignment on the server: 166 focused tests passed across test_rag_sources_tools.py, test_rag_chat.py, test_rag_retrieval.py, and test_information_tasks.py with Information step 12 and Zoom step 17. These checks cover readable nested history/person fields, preserved meeting-source visibility, nullable due dates, caller-local timestamps, unchanged tool input schemas, and unchanged task HTTP responses. Database columns and shared HTTP readers were not modified.
