# Chunking, storage, and retrieval design decisions

> The [custom-role change plan](custom_roles.md#function-changes) defines the planned role-based eligibility predicates and final source access check.

## Shared rules

Decided to use BAAI/bge-small-en-v1.5 for embeddings and run it locally on the backend. Store its 384-number vectors in PostgreSQL using pgvector.

Decided to use ONNX Runtime for local embedding inference with the matching fixed model/tokenizer artifacts, CLS pooling, and normalization. No model change or quantized export is approved.

Decided to use one embed_texts function for passages and queries. A query is a one-item batch. Process at most 4 texts in each native call and allow only 1 active inference call across queries and indexing on the 1 GB server. Do not wait for four texts to arrive. Keep the inference slot until a started native call actually finishes, including on cancellation. Decided NOT to add a separate query embedding function, batches of 32, or four concurrent inference calls.

Decided to count tokens locally with the tokenizer published with the model. A token is a piece of text the model reads. Count the title prefix together with each source fragment before the model adds its special tokens. The combined input is limited to 500 tokens for both meeting and task chunks, leaving room under the model's 512-token input limit.

Decided to allow up to 64 tokens of overlap when splitting oversized text. A fragment may repeat text from the end of the previous fragment. The repeated text counts toward the 500-token limit. The splitter may carry over less than 64 tokens or none when the available boundaries do not fit.

Decided to split text and save its source range when building the index. Each range includes its first position and excludes its end position. Search can read the saved range without rerunning the splitter.

Decided NOT to use a prompted model to choose chunk boundaries, require exactly 64 tokens of overlap, or add overlap between independent source bodies or task history rows.

Decided NOT to send meeting or task text to a hosted embedding provider, use a separate vector database, or store another copy of the source text in the chunk tables.

## Meeting summaries

Decided to use the saved Zoom summary Markdown as the meeting source. Use markdown-it-py to locate the second- and third-level headings in the original file. A second-level heading gives the section title, and a third-level heading starts a subsection. Text directly under a section heading forms its own body, including text before the first subsection. Treat preamble, entirely unheaded content, and nested or unsupported headings as normal body text. Bodies outside recognized sections have absent heading metadata. Skip empty bodies and reject incomplete source-range reads.

Decided to keep each heading occurrence separate and process the bodies in file order. Keep a body within the 500-token budget remaining after its meeting-title prefix as one chunk. For an oversized body, use the Markdown splitter from semantic-text-splitter on that body alone. It reports where each fragment begins within the body. Add the body's starting position and convert the resulting range to UTF-8 byte offsets in the original file.

Decided to keep the headings in the original Markdown and store their titles in the meeting chunk table. Each fragment inherits the heading and subheading of its body, when present. The saved range covers only the body text; the embedding and keyword index include the meeting title before that text.

Decided to store the meeting ID, chunk ID, heading, subheading, start index, end index, and embedding. The meeting ID and chunk ID together identify the row. Deleting the meeting deletes its chunk rows.

Decided to index the general meeting text independently of task extraction. Meeting passages are eligible even when they produced no task. Meeting access still follows the current organization membership and meeting visibility.

Decided to use the existing meeting guard when replacing a Zoom summary and its chunks. Set transcript status to pending and delete old chunks in one transaction before replacing the file. After the new Markdown is saved successfully, set transcript status to ready independently of embeddings. Generate all source embeddings before inserting any new chunks, then insert the complete chunk batch in one transaction. Embedding/indexing failure leaves the saved source successful and ready for task extraction but without its failed chunk batch in RAG. Search skips non-ready meetings and meetings with no chunk rows.

Decided NOT to use LangChain's Markdown header splitter to obtain source ranges. It normalizes the section text, so offsets into that text do not point directly into the original file.

Decided NOT to run the Markdown splitter on the whole file, combine adjacent sections to fill the token budget, or merge sections because they have the same heading. Decided NOT to put headings in the embedded text or create separate files for chunks.

Decided NOT to require links between tasks and meeting passages. Meeting chunks can be retrieved directly, and tasks do not determine meeting chunk boundaries.

Decided NOT to store a file revision or recheck a chunk's identity after reading its file range. A search that already selected an old chunk before replacement may read its old range against the new file. This is an accepted limitation for now.

## Task history

Decided to attempt embedding every task history row, accepting that a failed source can remain absent from RAG. Render only the overview and ordered to-dos as source text. Keep the task name as metadata and prefix it to each fragment when embedding and keyword indexing.

Decided to use a fixed rendering format: Overview followed by its text on the next line, a blank line, and To-dos followed by one dash-prefixed item per line. Each label ends with a colon. Keep labels even when their fields are empty, preserve field text and to-do order, use newline characters consistently, and omit the final newline.

Decided to keep a rendered snapshot within the 500-token budget remaining after its task-name prefix as one chunk. Use the plain text splitter from semantic-text-splitter for longer snapshots. It prefers blank lines and line breaks, with smaller boundaries available when needed. Each fragment belongs to the same history row.

Decided to store the task history ID, chunk ID, start index, end index, and embedding. The task history ID and chunk ID together identify the row. The range uses character positions in the rendered snapshot. Keep each range unique within its history row, save all fragments of a snapshot together, and delete its chunks when the history row is deleted.

Decided to return the task name as metadata from the indexed history row. Use the same rendering format when reading the stored range. A rendering change invalidates affected ranges, so existing chunks must be reindexed.

Decided NOT to split a normal snapshot into separate chunks for its overview or individual to-dos, force every line to stay whole, or shorten an oversized snapshot to make it fit one chunk.

Decided NOT to copy the task name into the chunk table or include status, due date, assignees, visibility, or source details in the embedded text. Those fields remain available from the existing records.

## Search storage and updates

Decided to use database-generated incremental chunk IDs, with one sequence per chunk table and no reset per meeting or history. Obtain the actual saved IDs before publishing Tantivy documents. Keep the agreed parent-ID/chunk-ID primary keys. Decided NOT to generate UUID chunk IDs or add repeated-preparation/reindex repair for this phase.

Decided to keep meeting chunks and task history chunks in separate PostgreSQL tables, with the source ranges and embedding stored together on each row.

Decided to store the embedding vector on each chunk row. Decided NOT to add a shared vector table to deduplicate identical text across snapshots.

Decided to use Tantivy through its Python bindings for BM25 keyword search over the same chunks used for vector search. Keep its index in a local directory separate from PostgreSQL. Tantivy is an embedded library, not another database server.

Decided to index each source title with its chunk text in Tantivy without storing a retrievable copy of that text. Store the source type, meeting or task history ID, and chunk ID so that hits can be matched to PostgreSQL rows. The search index still contains words and their search information; the original Markdown or rendered task history remains the source for returned passages.

Decided to use English word tokenization, lowercase conversion, and stemming for BM25. This search tokenization is separate from the embedding model's tokenizer used to enforce chunk sizes.

Decided to update Tantivy explicitly when PostgreSQL chunks are added or replaced. Deleting a PostgreSQL chunk also triggers deletion of its Tantivy entry, including chunks removed with their parent records. PostgreSQL and Tantivy updates are separate operations, not one shared transaction.

Decided to keep indexing in handlers after their source transactions commit. Snapshot insert functions continue returning their existing history IDs without running embeddings or Tantivy operations. Task creation additionally exposes its first history ID to its caller. Preserve the normal successful source response even when later embedding, chunk insertion, or keyword publication fails; the source still exists and a failed chunk batch remains absent from RAG.

Decided to call the complete indexing operations embed_index_task_history and embed_index_meeting_summary. Both publish Tantivy changes after their PostgreSQL chunk writes commit. Compute every embedding for a snapshot or meeting before saving any of its chunks, and save each source’s chunks atomically. Process snapshot IDs independently: an ordinary failure does not stop later IDs; cancellation stops further work without retry. Publish a complete source batch in one Tantivy commit, separately from PostgreSQL. Decided NOT to pass request IDs through these indexing functions or keyword publication solely for logging.

Decided to separate Tantivy deletion from upsert. Delete by meeting or task history ID, optionally narrowed to chunk IDs. Upsert deletes the matching composite chunk identity before adding its replacement, without a separate conflict lookup. The publication function owns one writer lock, commit, and reader reload for the batch. Discard pending writer operations on a pre-commit failure; a post-commit reader-reload failure leaves the already committed changes persisted.

Decided NOT to collect all individual chunk IDs before whole-source deletion, add load_chunk_keys, retain a combined low-level update_keyword_index, or commit an upsert's deletion separately from its insertion.

Decided to check keyword hits against current PostgreSQL rows and access rules during candidate search. Ignore hits whose chunk no longer exists or is inaccessible when that search validates them.

Decided NOT to retry failed Tantivy updates automatically or implement rebuild, backfill, or other maintenance functions for now. An update failure can leave keyword search incomplete or stale, and no new maintenance repair path is included in this phase.

Decided NOT to centralize mutations in a shared write context, pass a collected-change dictionary into database writes, or run embeddings inside snapshot insert functions.

Decided NOT to use BM25S, PostgreSQL full-text ranking, or an additional stored copy of each chunk as the selected keyword-search design.

## Retrieval candidates and ranking

Decided to expose retrieval as an agent tool. The model supplies a search query suited to the user's question. Search all organizations the user can currently access, checking current membership and each source's visibility.

Decided to search all task history rows, including historical snapshots. Apply current task visibility to the task's history independently of the visibility of meetings linked to it.

Decided to retrieve the initial top 100 eligible hits from each method across meetings and task history together. Keep the semantic limit at 100; for BM25, include every additional entry tied with the raw score of the 100th hit. Apply the history restriction within those lists, then retain up to 30 candidates from each method. These counts are not per source type. Their combined pool contains at most 60 distinct chunks before final selection. Limit each task to its top 3 distinct history IDs per leg and again in the combined pool; multiple chunks from each retained history remain allowed. Rank each history by its best chunk. Decided NOT to collapse identical snapshot text or guarantee at least ten distinct tasks.

Decided to identify duplicate hits by source type, parent ID, and chunk ID. For meetings the parent is the meeting ID; for task snapshots it is the task history ID. A chunk found by both searches appears once and receives contributions from both rankings. Distinct history rows remain separate candidates even when their text is identical.

Decided to put keyword_search_chunks and semantic_search_chunks in search/retrieval.py. Both return eligible chunk rows with their ranks and match scores, without referenced source content. keyword_search_chunks accepts query text, calls the Tantivy helpers, and resolves matches through the PostgreSQL load_chunks helper. semantic_search_chunks ranks all eligible chunk rows using exact cosine similarity.

Decided to combine the two rankings with reciprocal rank fusion, called RRF. Give each search equal weight. Each search contributes one divided by the sum of 60 and the chunk's rank, starting at rank one; add those contributions for shared hits. Keep this combined ranking for ordering MMR ties and ranking histories for the combined history limit. A missing search rank contributes zero. For equal search scores, prefer meetings, then ascending chunk_id. Semantic SQL applies this before its 100-hit cutoff. Keyword search includes the whole boundary-score tie group before this ordering and the history/30-candidate limits; use the same deterministic fallback for fused-score ties.

Decided to select at most 10 final chunks using maximal marginal relevance, called MMR. Use cosine similarity between the query and chunk embeddings for relevance, and cosine similarity between chunk embeddings to discourage repeated information. Give relevance and diversity equal weight at 0.5 each. Treat negative chunk-to-chunk similarity as zero when measuring repetition.

Decided to let meeting and task chunks compete freely, without reserving places for either type or organization. MMR may select different snapshots of the same task when their content warrants it; it does not enforce one result per task.

Decided to apply the three-history limit to the initial semantic list or keyword list expanded through the complete boundary-score tie group, then retain up to 30 candidates. Use one Tantivy searcher snapshot for additional tie pages and compare raw scores exactly. Decided NOT to fetch lower-scoring hits to refill a filtered list. A method may therefore contribute fewer than 30 candidates. The keyword pool no longer has a hard row or memory bound; a large tie group can exceed 100 by any amount, and paging does not cap native query memory. The semantic hit limit bounds returned rows; exact semantic search still scores the eligible vectors in PostgreSQL. Semantic eligibility has no minimum similarity score; keyword results must match the keyword query.

Decided NOT to use the RRF score as MMR's relevance score, add a separate confidence gate, or omit weak matches through a score threshold. Return up to 10 eligible chunks even when the remaining matches are weak.

Decided to return an empty list from an unavailable, failed, zero-term, or unmatched candidate search and combine whatever candidates remain. Return an empty final list if none remain, including if both legs fail. Decided NOT to distinguish search failure from no matches in the returned shape or report partial-search notices. Log actual failures safely. Search-only resource failures do not prevent ordinary API startup.

Decided to use keyword rank without MMR when the query cannot be embedded. If the query vector exists but semantic SQL fails, MMR can still use the keyword candidates.

Decided to check the final query encoding against the 512-token model input capacity without truncation. A normal single query without a prefix has two special tokens, leaving up to 510 content tokens. Chunk content remains capped at 500.

Decided NOT to add a separate RAG context-token budget or truncate retrieval results to the model's output-token limit. The embedding input limit and generation output limit serve different purposes.

## Search filters and caller timezone

Decided to expose optional org_id, creation_start_date, creation_end_date, due_start_date, due_end_date, and assignee_ids on the search tool and pass them to both candidate legs. Apply them before candidate limits. Combine different filters with AND; match any listed indexed-snapshot assignee. Omitted or empty assignee_ids adds no restriction. Due-date bounds or a nonempty assignee filter restrict results to tasks. Organization filtering only narrows organizations already permitted to the caller.

Decided to filter creation dates using task_history_ts for task snapshots and meeting_registered_time for meetings. The frontend sends required caller timezone on the existing chat request. Validate its IANA name, bind it to tools, and have PostgreSQL convert creation timestamps to dates in that timezone before inclusive start/end comparison. Return timestamp metadata in the same timezone with its local UTC offset. Compare the indexed snapshot’s due_date directly without timezone conversion; missing due dates do not match active due-date filters.

Decided NOT to expose caller timezone or authenticated actor identity as model-selected tool arguments. The model may supply assignee IDs as search criteria, which never change the authenticated caller. The timezone transport change adds no frontend screen or display behavior.

## Returned passages and full-source tools

Decided to return source identifiers and organization IDs and names with retrieved passages. Task results include the task ID, task history ID, task name, completion status as complete or incomplete, and due date. Always include the due date; use None in Python and null in JSON when no due date is set. Take completion status and due date from the retrieved history row, including when it is historical. Task results also include assignees as a user-ID list, task visibility, and produced_by as meeting or manual edition. Always include source meeting ID and editor user ID; the applicable ID comes from the retrieved snapshot and the other is null. Show these fields to the model as Source meeting ID and Editor user ID. Return an empty assignee list for an unassigned snapshot. Preserve historical assignments, visibility, and provenance rather than replacing them with current values. Recorded source IDs remain useful provenance after source deletion; fetching the full source still requires its existing access checks. Meeting results include the meeting ID and applicable heading and subheading.

Decided NOT to return chunk IDs to the model. Keep them internally for indexing, ranking, and merging overlapping passages. Returning task status, due date, assignments, visibility, and provenance as metadata does not add them to the embedded text or chunk tables.

Decided to return every meeting row field with meeting passages, including title, visibility, scheduled and actual times, registration time and registering user ID, Zoom identifiers and link, and transcript/summary processing states. Use the readable labels from the mapping; show the meeting row's user_id as Registered by user ID. Database columns retain their existing names. Also return heading and subheading. Return missing nullable values as None in Python and null in JSON. Convert all returned meeting timestamps to the caller timezone. Source fields remain metadata outside embedded text and chunk storage.

Decided to omit start and end indices from meeting passages shown to the model. Keep those byte offsets in storage and internal descriptors for recovery and overlap merging. Task passages still show Source start index and Source end index for their merged character range, with an exclusive end. The database/internal names map to readable model-facing labels in rag.md under Model-facing passage field mapping. Use Task history/snapshot ID for task_history_id, Zoom summary processing status for transcript_status, and Summary/task extraction processing status for summary_status.

Decided to put load_chunk_passages in utils/db/chunks.py and call it only after MMR selects the chunks. search_chunks merges overlapping ranges in retrieval.py before calling this loader, which loads referenced source records and metadata and recovers exact passages without repeated overlapping text. Decided NOT to load referenced source content for every candidate or reconstruct it in load_chunks.

Decided NOT to repeat access checks during selected-passage loading. Candidate searches already enforce access. A membership or visibility change between candidate selection and passage loading is accepted for now. Missing sources are still omitted. Separately invoked full-history and full-meeting tools continue checking current access.

Decided to name the selected-snapshot loader load_task_histories and keep its history-ID input distinct from the whole-history reader's task-ID input. The whole-history reader is named load_one_task_full_history. Extract shared authorized history response assembly for the HTTP handler and agent tool rather than calling an HTTP handler from a tool.

Decided to label each task passage as the current or a historical status of the task for the model. Determine the current snapshot by the highest task history ID at retrieval time. Add this label when returning the passage, outside the stable rendered text used for embeddings and source ranges.

Decided to combine overlapping retrieved ranges from the same meeting body or task history row when presenting their text. Preserve the contributing chunk identities, and do not repeat the overlap. Do not combine passages from different snapshots or independent meeting bodies.

Decided to let the model fetch a task's whole history or a meeting's full summary when selected passages suggest that more detail is needed. Reuse the task history query and authorized response assembly, adding organization ID and name to task history. The full-meeting tool checks current access and readiness, reads the full saved Markdown through load_meeting_markdown, and returns only Meeting ID, Organization ID, and Zoom summary Markdown.

Decided to check current access again for independently invoked full-source tools. Only include linked meeting details in task history when the user can access that meeting. Catch expected lookup/access/source exceptions and return a controlled native failed tool response rather than terminating chat; skip an unavailable individual RAG passage and keep the others.

Decided NOT to add read_meeting_source or read_meeting_detail wrappers for the full-meeting tool or refactor the existing meeting-detail HTTP handler. The full-meeting tool does not return linked tasks, extracted summary fields, or display metadata.

Decided NOT to return a broader list of task or meeting IDs from discarded candidates. The model discovers sources through the MMR-selected results and can request more detail through the full-source tools.

Decided NOT to restrict initial task retrieval to the latest snapshot or require a separate search before historical snapshots become eligible.

## Chat history, streaming, and citations

Decided to add get_my_organizations, returning the authenticated caller’s organization IDs/names, and get_organization_roster, taking org_id and checking current membership before returning its roster. Return each roster member's user ID, username, first name, last name, and position. Display the leader's position as Leader/Executive, and the other positions as Executive or Member. This tool display does not change database roles or permission checks. Reuse the existing organization and roster query helpers; add no extra factory or query wrapper.

Decided to explain the app in the chat system prompt: after a meeting finishes, a user can download its Zoom summary to the server and then extract descriptive meeting fields and tasks for organization members to complete. Explain that task history and task snapshot mean the same saved version. Distinguish Zoom summary download status, summary/task extraction status, and task completion status.

Decided to use readable result labels consistently in full task history, full meeting summary, and organization discovery as well as RAG and the roster. Keep tool input arguments, database columns, and HTTP responses unchanged. Full history uses Task history with entries labeled Task history/snapshot ID, Task completion status, Task due date, Snapshot recorded at, and the other matching task labels. Preserve editor and assignee person details with readable nested labels and explicit user IDs. Only return source meeting identity/title when the shared authorized history reader supplies them; hidden meeting details stay omitted.

Decided to move the existing build_tools function to utils/harness/toolbox.py and define/bind the retrieval tools there alongside the weather tool. Chat imports it directly; agent.py only constructs the supplied agent and retains message helpers. LangChain handles their schemas, argument validation, execution, and responses. Decided NOT to add build_retrieval_tools or another tool factory. Backend-owned user identity, timezone, and resources are not model-visible arguments. The default chat tool list contains search, full task history, full meeting Markdown, caller organizations, organization roster, and the existing weather tool.

Decided to let each caller select the complete tool list before constructing an agent. Chat calls build_tools with its backend-owned request state, then passes its prompt and returned tool list to build_agent. Meeting extraction passes its own prompt and existing submission tool directly.

Decided to give build_agent three required inputs: candidate, system_prompt, and tools. The candidate selects the provider/model configuration, the system prompt supplies instructions, and the tools list determines the functions the agent may call. An empty list permits no tools. Allow both positional and named arguments.

Decided NOT to pass candidate_state or a tool-builder function to build_agent, build tools inside it, retain implicit prompt/tool defaults, or keep the keyword-only separator in its signature. Update both chat and meeting-extraction callers to the new inputs; preserve their existing execution and persistence behavior.

Decided to load the authenticated caller’s ID and display name from PostgreSQL and include them as JSON profile data in the per-request chat system prompt, alongside timezone and current local date. This lets the model understand “my tasks”; access checks still use the backend-bound identity. Add no separate identity tool.

Decided to change only the prompt for answer sufficiency: use a related retrieved task or meeting to fetch more detail when useful, and tell the user when available records remain insufficient. Add no strict initial-passage requirement, confidence gate, or score threshold.

Decided to save complete retrieval and full-source tool results in the existing chat message history, including the assistant tool calls and corresponding tool responses. Keep the existing save-after-successful-agent-completion behavior.

Decided NOT to replace stored tool results with compact references or introduce separate storage for retrieval traces for now.

Decided NOT to reauthorize/redact saved chat replay or add a new refresh protocol for a membership scope that becomes stale before ranking. Those review issues were explicitly left unhandled; retained tool and assistant text can remain in later model context after source access changes.

Decided to retain the current streaming behavior. Assistant text before and between tool calls and the final answer are appended to the same frontend answer bubble. Tool calls and tool results return to the agent and are saved in history, but are not sent to the frontend. A normal tool call is followed by another model round.

Decided NOT to add a citation tool, a model-submitted source list, a source-list SSE event, or frontend citation display in this phase. Source identifiers returned to the model remain useful for full-source tools; they do not create a frontend citation list.

Decided NOT to implement inline citation markers, links on specific phrases, answer-text citation offsets, or a terminal answer-and-citations submission. These were discussed as possible future approaches, not approved work for this phase.

## Deferred work

Decided to keep a brief purpose docstring for each added or changed function in the implementation plan and to omit unchanged functions from its work catalog.

Decided NOT to settle testing in this design review. Testing and quantitative tuning of the candidate counts and ranking settings will be considered separately. The initial retrieval settings are 100 initial raw hits with all boundary-score ties included for BM25, followed by at most 30 candidates per search, an RRF rank constant of 60, at most 10 final chunks, and equal relevance and diversity weights.

Decided NOT to treat unconfirmed deployment proposals as accepted decisions. Exact artifact paths, the proposed reduced Tantivy writer heap, and literal natural-language query handling remain labeled as proposals in rag.md. No quantized-export change or runtime memory-fit claim is approved.
