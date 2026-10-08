# Exhibit E-H: Initial Implementation Scope and Constraints

This exhibit summarizes the features selected in [Scoping.pdf](C:/Users/22070/Downloads/Scoping.pdf), with the applicable constraints from the latest [Exhibit E-D](Exhibit%20E-D.md) design. The PDF defines a **meeting-summary base scope**, an **optional RAG extension**, and an **optional task-tracking extension**. Those boundaries are retained: task matching and versioning belong to the task-tracking extension, while embeddings and semantic retrieval belong to the RAG extension. **UI/UX is excluded**, including screen design, navigation, visual presentation, and mobile interaction design. Backend operations, stored data, authorization, and AI processing remain in scope.

## 1. Features selected by the scoping document

### Base scope: Meeting summary

| Feature | Scoped behavior | Applicable constraints |
| --- | --- | --- |
| **zoom_oauth** | Connect the member's Zoom account to the backend/harness API through OAuth so authorized meeting transcripts can be received. The PDF requires this connection during account creation. | Account creation must enforce successful Zoom authorization. The connection belongs to the member and does not by itself select an organization or guarantee that a transcript exists. Retrieval must use authorization sufficient for the relevant Zoom meeting content. |
| **zoom_webhook_ingestion** | Receive a Zoom transcript-ready event, obtain the transcript, and convert it into a stored structured summary organized into task-specific chunks. | Only app-registered meetings are processed. Resolve the meeting's owning organization explicitly; authenticate incoming callbacks; prevent duplicate automated storage and processing. Each chunk describes exactly one task. Task matching and state updates are extension work, not a requirement to implement the full task tracker in the base. |
| **rbac_access_filtering** | Control full-meeting and task-related information using executive-only or everyone-in-the-organization visibility. | Enforce current organization membership and role. Meetings and tasks have independent visibility. Only executives of the owning organization can change visibility. Task-chunk access follows the task, not the source meeting. |

### Extension 1: RAG

| Feature | Scoped behavior | Applicable constraints |
| --- | --- | --- |
| **task_chunk_embedding** | Convert each stored task chunk into an embedding and persist its vector with the chunk using pgvector. | Keep the vector linked to the correct chunk, task reference, and organization. Query and stored vectors must use compatible embedding representations. Source-error entries are not substantive task chunks. |
| **semantic_vector_search** | Embed the user's query and retrieve the top-k task chunks by vector similarity, with duplicate results removed. | Apply membership, current-role, and task-visibility filters before ranking and selecting results. De-duplicate repeated results for the same chunk; distinct historical chunks for the same task remain distinct evidence. The PDF does not set k, a similarity threshold, or an embedding model. |
| **rbac_access_filtering** | Prevent retrieval of chunks outside the member's permitted visibility. | Reuse the base authorization rules. An otherwise permitted task chunk remains retrievable when its source meeting is executive-only. Permission to retrieve that chunk does not expose the full meeting or unrelated task chunks. |
| **rag_context_answering** | Supply the retrieved task chunks to the LLM and instruct it to answer from that context. | Include only authorized context. When retrieval produces no supporting content, report insufficient available information rather than inventing an answer. Role changes must affect subsequent retrieval and context construction. |

### Extension 2: Task tracking

| Feature | Scoped behavior | Applicable constraints |
| --- | --- | --- |
| **llm_task_versioning** | Use tasks extracted from summaries to identify existing tasks, update their current state, and create new tasks for unmatched items. Link chunks to task IDs. Store a summarized task list containing **ID, task name, due date, assignees, and to-dos**. | Match only within the source meeting's organization. Preserve one task per chunk, independent task visibility, timestamped state history, and chronological interpretation of meeting evidence. Assignees must be members of the task's organization and eligible to view its visibility class. |

The PDF's new-task clause appears to say that matching items create new tasks. This exhibit interprets it as **matched items update existing tasks; unmatched items create new tasks**, consistent with the existing design in E-D. No matching algorithm or confidence threshold is specified.

## 2. Authorization and organization constraints

- **Two member roles:** Executives and ordinary members. The organization's leader remains an executive with the existing leadership responsibilities; department membership is metadata, not another authorization role.
- **Two visibility settings:** Executive-only and everyone-in-the-organization. Everyone means approved members of that organization, not the public or all app users.
- **One organization per record:** Each meeting and task has exactly one owning organization. Summary chunks and linked source records must remain within that same organization. Multi-organization meetings and shared tasks are outside this scope.
- **Role-based viewing:** Executives can see all meetings and tasks in their organization. Ordinary members can see everyone-visible meetings and tasks. Current task access includes the task's full information, history, and all related chunks.
- **Independent meeting and task access:** A member can see a task's chunks from an executive-only meeting when the task is everyone-visible. This does not grant access to the full source transcript, full meeting summary, or unrelated chunks. A source meeting's visibility change or later mention of a task does not automatically change the task's visibility.
- **Executive-only visibility management:** Only an executive of the owning organization can change meeting or task visibility. Creator identity, department labels, named meeting people, private groups, and assignee identity do not override the selected visibility.
- **Current-role enforcement:** Promotion grants executive-only visibility; withdrawal removes it on subsequent reads and retrieval. Everyone-visible task chunks remain accessible even if their source meeting is restricted. Previously retrieved executive-only information cannot be reused to bypass current permissions.
- **Assignment eligibility and cleanup:** Ordinary members cannot be assigned executive-only tasks. An executive must first make the task everyone-visible. Changing a task to executive-only automatically removes ordinary assignees. Demotion removes the member's executive-only task assignments but preserves their everyone-visible assignments. Human assignment changes require executive authority; automated assignment processing must also obey eligibility rules.
- **Separate assignment and visibility changes:** Removing an assignment does not change task visibility. Making a task everyone-visible again or promoting a member does not restore removed assignments automatically.
- **Organization departure:** Remove the departing member's assignments and access in that organization. Their memberships, roles, and assignments in other organizations remain unaffected.

The necessary membership and role checks are prerequisites for this scope. Implementing a complete organization-management interface is not included.

## 3. Ingestion, summaries, and data integrity constraints

- **Backend AI execution:** Transcript processing, LLM calls, embedding generation, retrieval, and task updates run in the backend.
- **Explicit meeting registration:** A connected Zoom account does not authorize importing every accessible meeting. The backend needs an app meeting record, the Zoom meeting-instance identity, and its one owning organization before automatic ingestion.
- **Authorization and availability are separate:** A join link alone is not transcript authorization. Successful OAuth is not evidence that the required transcript has been generated or is accessible. Missing content must be handled as a failure condition rather than fabricated meeting content.
- **Idempotent automated ingestion:** Use meeting-instance UUID and transcript metadata to recognize duplicate content. A later automated transcript for an already populated meeting instance must not replace its stored transcript or trigger duplicate task updates, including when the existing transcript was supplied manually. Repeated callback handling must not duplicate processing.
- **Source failures remain identifiable:** Preserve a source-error summary entry with the unavailable-content message, API error code, and meeting metadata. Report the failure without summarizing its error message as discussion or extracting tasks from it. Task-chunk vector search does not require embedding source-error messages as task evidence.
- **One task per chunk:** Every structured task chunk describes and identifies exactly one task. Mixed-task chunks are outside the design, and unrelated confidential information is not part of the defined chunk content. This scope does not introduce a separate classifier for such information.
- **Stable relationships:** Retain the relationship between each chunk, its source meeting, its task reference, and its owning organization. Minimal task identity and independent visibility are needed for task-chunk authorization even before full task matching and versioning are implemented.
- **Uncertain extraction:** Do not invent a confirmed assignee when the person or commitment is unclear. Preserve an unresolved result and report the uncertainty. Clear task updates, when the task-tracking extension is included, proceed automatically without approval for each change.
- **Processing result:** Preserve the agreed brief result containing meeting topic/title, time, departments and people when present, the number of new tasks created when task tracking is enabled, and source or assignment problems. A notification interface or mobile report screen is not required by this scope.

### Minimum information that must be retained

| Record | Information required by the scoped behavior |
| --- | --- |
| Account and organization membership | Member identity, Zoom connection, approved organization membership, and executive or ordinary role for each organization. |
| Meeting | App meeting identity, Zoom meeting-instance identity, one organization, independent visibility, and available title/time/source metadata. Department and people fields remain descriptive metadata when supplied. |
| Structured task chunk | Chunk identity and text, exactly one task reference, source meeting identity, and organization association. Task visibility must be resolvable independently of the meeting. |
| Embedding, when RAG is included | Stored vector, its chunk association, and enough embedding configuration information to keep query and chunk vectors compatible. |
| Task, when tracking is included | Stable task ID, name, one organization, independent visibility, current completion state and overview, optional due date, assignees, and to-dos. The ID/name/due-date/assignees/to-dos list is explicitly required by the PDF. |
| Task revision, when tracking is included | Task ID, timestamped state, and the dates of the underlying meeting evidence, preserving previous versions instead of overwriting them. |
| Source-error entry | Source-error classification, unavailable-content message, API error code, and associated meeting metadata. |

## 4. Additional constraints for the task-tracking extension

- Match and resolve tasks against existing records from the same organization. Resolve people against that organization's member records; do not use similarly named members or tasks from another organization.
- Save changes as new timestamped task versions. Older meeting evidence uploaded or received later adds historical evidence without automatically replacing a more recent state. The LLM's update context must include the relevant evidence dates.
- Retain enough state history for the already agreed manual undo behavior. A new undo interface is not part of this backend scope.
- Any manual corrections made through an existing backend operation must follow the agreed editing rules: assignees and executives with task access can change completion state or overview, while visibility changes remain executive-only. Corrections retain version history; this scope does not add a separate manual-editing workflow.
- Keep the task's independent visibility when a later meeting mentions it. LLM extraction and matching cannot silently make an executive-only task everyone-visible to accommodate an ordinary assignee.
- The summarized task list must retain the PDF's to-dos field rather than reducing the output to names and assignees alone. Due dates remain optional; no new mandatory due-date rule is introduced.

## 5. Scope boundaries and dependencies

- **Base dependencies:** An authenticated member, an approved organization context, current roles, a registered meeting with one owning organization, Zoom authorization, stored summaries/chunks, and an LLM processing boundary. These are supporting data and backend operations, not an expansion into the entire E-D product.
- **RAG dependencies:** Base task chunks and their visibility relationships, embedding generation, pgvector persistence, permission-filtered top-k vector retrieval, and an LLM answering boundary. Full task-state versioning is not a prerequisite for storing and retrieving task-oriented chunks.
- **Task-tracking dependencies:** Base summaries, organization-scoped task and member records, stable task identifiers, assignment validation, and append-only task revisions. The PDF does not require RAG as the task-matching algorithm.
- **UI/UX will not be implemented in this scope:** No screen layouts, navigation, chat presentation, heat-map presentation, or mobile streaming interface is included.
- **Other integrations and scheduling are not selected:** Google Calendar synchronization, availability heat maps, Zoom meeting creation/cancellation, agent booking workflows, external chat platforms, and shared cross-organization records are not included as implementation features. Existing meeting registration is only the prerequisite mapping needed for authorized ingestion.
- **Additional product workflows are not selected:** A standalone manual-upload workflow, push-notification delivery, daily due-date reminders, group-management workflows, and a complete membership/leadership-management interface are not added by this PDF. Existing source identities and relevant role changes must still be handled correctly where they affect ingestion or authorization.
- **Hybrid search is not selected for this step:** BM25, term/document-frequency indexing, metadata-based ranking, meeting-schedule embeddings, and a general agent conversation-history workflow remain outside this scoped implementation. The earlier hybrid-search design is not rejected for the overall product; this PDF selects task-chunk semantic retrieval.
- **Unspecified parameters remain unspecified:** The scope does not set embedding or LLM providers, model names, k, matching or similarity thresholds, initial visibility defaults for new records, latency targets, or a deployment stack. This exhibit does not invent those choices.
