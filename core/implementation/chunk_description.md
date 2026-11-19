# Chunking and embedding design decisions

## Shared rules

Decided to use BAAI/bge-small-en-v1.5 for embeddings and run it locally on the backend. Store its 384-number vectors in PostgreSQL using pgvector.

Decided to count tokens locally with the tokenizer published with the model. A token is a piece of text the model reads. Count only the text sent as chunk content, before the model adds its special tokens. The limit is 500 tokens for both meeting and task chunks, leaving room under the model's 512-token input limit.

Decided to allow up to 64 tokens of overlap when splitting oversized text. A fragment may repeat text from the end of the previous fragment. The repeated text counts toward the 500-token limit. The splitter may carry over less than 64 tokens or none when the available boundaries do not fit.

Decided to split text and save its source range when building the index. Each range includes its first position and excludes its end position. Search can read the saved range without rerunning the splitter.

Decided NOT to use a prompted model to choose chunk boundaries, require exactly 64 tokens of overlap, or add overlap between independent source bodies or task history rows.

Decided NOT to send meeting or task text to a hosted embedding provider, use a separate vector database, or store another copy of the source text in the chunk tables.

## Meeting summaries

Decided to use the saved Zoom summary Markdown as the meeting source. Use markdown-it-py to locate the second- and third-level headings in the original file. A second-level heading gives the section title, and a third-level heading starts a subsection. Text directly under a section heading forms its own body, including text before the first subsection. Skip empty bodies.

Decided to keep each heading occurrence separate and process the bodies in file order. Keep a body of 500 tokens or fewer as one chunk. For an oversized body, use the Markdown splitter from semantic-text-splitter on that body alone. It reports where each fragment begins within the body. Add the body's starting position and convert the resulting range to UTF-8 byte offsets in the original file.

Decided to keep the headings in the original Markdown and store their titles in the meeting chunk table. Each fragment inherits the heading and subheading of its body, when present. The saved range and the embedding cover only the body text.

Decided to store the meeting ID, chunk ID, heading, subheading, start index, end index, and embedding. The meeting ID and chunk ID together identify the row. Deleting the meeting deletes its chunk rows.

Decided to index the general meeting text independently of task extraction. Meeting passages are eligible even when they produced no task. Meeting access still follows the current organization membership and meeting visibility.

Decided to use the existing meeting guard when replacing a Zoom summary and its chunks. Set the transcript status to pending and delete the old chunks in the same transaction before replacing the file. After saving the new file and generating the embeddings, insert the new chunks and set the status to ready in one transaction. Search skips meetings whose transcript status is not ready.

Decided NOT to use LangChain's Markdown header splitter to obtain source ranges. It normalizes the section text, so offsets into that text do not point directly into the original file.

Decided NOT to run the Markdown splitter on the whole file, combine adjacent sections to fill the token budget, or merge sections because they have the same heading. Decided NOT to put headings in the embedded text or create separate files for chunks.

Decided NOT to require links between tasks and meeting passages. Meeting chunks can be retrieved directly, and tasks do not determine meeting chunk boundaries.

Decided NOT to store a file revision or recheck a chunk's identity after reading its file range. A search that already selected an old chunk before replacement may read its old range against the new file. This is an accepted limitation for now.

## Task history

Decided to embed every task history row. Render the task name, overview, and ordered to-dos as text. Put the name and overview in separate paragraphs and each to-do on its own line.

Decided to keep a rendered snapshot of 500 tokens or fewer as one chunk. Use the plain text splitter from semantic-text-splitter for longer snapshots. It prefers blank lines and line breaks, with smaller boundaries available when needed. Each fragment belongs to the same history row.

Decided to store the task history ID, chunk ID, start index, end index, and embedding. The task history ID and chunk ID together identify the row. The range uses character positions in the rendered snapshot. Keep each range unique within its history row, save all fragments of a snapshot together, and delete its chunks when the history row is deleted.

Decided to return the task name as metadata from the indexed history row. Use the same rendering format when reading the stored range. Rebuild affected chunks if that format changes.

Decided NOT to split a normal snapshot into separate chunks for its overview or individual to-dos, force every line to stay whole, or shorten an oversized snapshot to make it fit one chunk.

Decided NOT to copy the task name into the chunk table or include status, due date, assignees, visibility, or source details in the embedded text. Those fields remain available from the existing records.

## Scope of this design

Decided to store the embedding vector on each chunk row. Decided NOT to add a shared vector table to deduplicate identical text across snapshots.

Decided NOT to settle the local inference runtime or retrieval behavior in this document. Searching the latest task snapshot by default and offering a separate history search tool are proposals for the retrieval design. Testing will be considered separately.
