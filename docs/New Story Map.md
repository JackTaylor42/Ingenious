# Story Map — Ingenious

Zoom meetings become shared understanding, tracked tasks, and permission-aware answers for student organizations.

This map records the current project scope agreed on November 19, 2026. Skeletal Product, MVP, and Stretch Goals describe cumulative product scope, not implementation progress. Inclusion in a tier does not claim that a feature is implemented. This document accompanies [the current story-map image](story-map-project-scope.png); [the original Story Map](Story%20Map.md) remains unchanged.

The product includes the native SwiftUI app in frontend/ and its backend in core/. Users create an Ingenious account and sign in independently of connecting Zoom. The journey below begins with an existing signed-in user.

## 1. User journey and scope

| Scope | 1 · Connect | 2 · Organize & register | 3 · Capture | 4 · Digest | 5 · Govern | 6 · Track | 7 · Ask |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **User goal** | Connect my Zoom account | Choose my organization and meeting | Bring the meeting summary into Ingenious | Learn what was decided and who owes what | Let the right people see the right things | See each task's current state and history | Ask questions with useful context |
| **Skeletal Product** | Zoom Authentication; Zoom Token Renewal | Create/Delete/Read an Organization; Join/Leave an Organization; Create/Delete/Read a Meeting | Get Zoom Summary | Zoom Summary Task Extraction | Role-Based Visibility | Create/Delete/Read a Task | — |
| **MVP** | — | — | — | Cited Chunk Reference | Change Task Visibility; Change Meeting Visibility; Changing Member Role | Task History | Embedded Agent; Permission-Filtered Semantic Search (RAG) |
| **Stretch Goals** | — | — | Zoom Notice Intake | — | Leadership Transfer | — | Conversation History & Input Budgeting |

There are 19 feature cards: nine Skeletal Product, seven MVP, and three Stretch Goals. Card names follow the Trello board. Labels and membership on Trello carry tier, sprint, and assignment information; description text carries the core clauses and related code links.

The skeletal flow is: connect Zoom → select an organization → register a hosted meeting → select its completed session → fetch and store Zoom's summary → extract topics, decisions, people, and tasks → read the resulting meeting and tasks under current access rules. The app requests extraction after a successful summary fetch. Retrieval and extraction remain separate backend operations, allowing extraction to be retried from the stored source.

## 2. Skeletal Product

### Zoom Authentication

**WHEN:** a user authorizes their Zoom account.  
**THEN:** Ingenious verifies the Zoom identity and saves or replaces their connection for subsequent Zoom operations.

Ingenious account activation does not depend on Zoom authorization. Authorization links an existing Ingenious user to a verified Zoom user. The app checks callback state; the backend exchanges the authorization code and stores credentials. Several Ingenious users may connect the same Zoom identity, with shared credential updates.

### Zoom Token Renewal

**WHEN:** a Zoom operation needs an access token with one minute or less remaining.  
**THEN:** Ingenious refreshes and saves the replacement credentials for all users connected to that Zoom identity.

Definitive refresh rejection requires authorization again; temporary failures preserve the stored connection. Credentials stay on the backend.

### Create/Delete/Read an Organization

**Create — WHEN:** a user creates an organization with a unique name.  
**THEN:** the organization is created with that user as its Leader.

**Delete — WHEN:** the Leader deletes an organization.  
**THEN:** its memberships, meetings, tasks, and task histories are permanently deleted while user accounts are preserved.

**Read — WHEN:** a member reads their organization.  
**THEN:** its name and current roster are returned with each person's Member, Executive, or Leader role.

The Leader is an Executive membership identified as the organization's leader. Organization names are normalized and unique.

### Join/Leave an Organization

**Join — WHEN:** a user joins an organization they do not already belong to.  
**THEN:** they become a Member.

**Leave — WHEN:** a Member or Executive leaves an organization.  
**THEN:** their membership and current task assignments are removed while historical records are preserved.

Users discover organizations through search and join themselves. A Leader must transfer leadership before leaving. Departure preserves the user account, conversation, historical task snapshots, registered meetings, and memberships elsewhere.

### Create/Delete/Read a Meeting

**Create — WHEN:** a Leader or Executive selects an eligible scheduled Zoom meeting they host.  
**THEN:** it is registered in the organization with their chosen title and visibility.

**Delete — WHEN:** a Leader or Executive deletes a meeting.  
**THEN:** its registration is permanently deleted while linked tasks and their histories are preserved.

**Read — WHEN:** a member reads an accessible meeting.  
**THEN:** its details, retrieval and extraction statuses, available summary, and currently accessible linked tasks are returned.

Registration belongs to exactly one organization and verifies the connected Zoom host. Scheduled one-time meetings and selected fixed-time recurring occurrences are supported; personal meeting rooms are excluded. Ingenious registers an existing Zoom meeting rather than creating or cancelling it in Zoom.

### Get Zoom Summary

**WHEN:** a Leader or Executive selects a completed session of a registered meeting they host.  
**THEN:** its Zoom-generated summary is retrieved and stored as the source for Ingenious summary and task extraction.

The source is Zoom's generated summary, not a full audio transcript. The selected session is verified and associated with the registration. Retrieval can be retried or replaced before extraction completes; an already processed meeting cannot be processed again through this flow.

### Zoom Summary Task Extraction

**WHEN:** a summary is fetched from Zoom.  
**THEN:** Ingenious saves topics, decisions, mentioned people, and new tasks grouped by work outcome, with supported to-dos, assignees, and deadlines, skipping tasks whose assignees conflict with the meeting's visibility.

Related commitments are grouped by a concrete work outcome, even across owners or action deadlines. Action-specific owners and deadlines remain in to-do text; a task's due date is an explicitly supported whole-task deadline or null. Relative dates use the meeting's actual date in the caller's supplied timezone. Incidental discussion and unsupported facts do not become tasks.

People are matched against the current organization roster. Invalid member references fail extraction. An executives-only meeting's proposed task with any ordinary Member assignee is recorded as not applied; other eligible tasks are created. New tasks start incomplete, inherit meeting visibility, and receive meeting-sourced initial history entries. Extraction creates new task identities; matching or updating existing tasks is outside this feature.

### Role-Based Visibility

**WHEN:** a user accesses organization meetings or tasks.  
**THEN:** their current membership and role determine access: Members can access everyone-visible records, while Executives and the Leader can also access executives-only records.

Access is organization-specific and evaluated from current database state. Being an assignee or registrant does not grant extra authority. Meeting and task visibility are independent. The latest task snapshot's visibility governs the whole task and its history; an older everyone-visible snapshot does not bypass a later restriction.

### Create/Delete/Read a Task

**Create — WHEN:** a Leader or Executive creates a task.  
**THEN:** an incomplete task is saved with its details, visibility, eligible assignees, and initial history entry.

**Delete — WHEN:** a Leader or Executive deletes a task.  
**THEN:** the task and its entire history are permanently deleted.

**Read — WHEN:** a member reads an accessible task.  
**THEN:** its latest details, status, due date, to-dos, assignees, and history count are returned.

Task lists support All tasks and My tasks, grouped as incomplete or complete. Leaders and Executives can edit overview, ordered to-dos, due date, status, and eligible assignees, including on completed tasks. Accepted changes append complete manual history snapshots. Identical submitted values are conflicts and create no new snapshot.

## 3. MVP

### Chunk Embedding

**WHEN:** a saved meeting summary or task history snapshot is indexed.  
**THEN:** its text is divided into source-referenced chunks of at most 500 tokens, embedded locally, and stored with the source ranges needed to retrieve the original passages.

This retains the current Trello title. Its detailed design covers chunking, embedding, and source references; a separate citation-opening API or interface is not specified by that design.

Meeting chunks follow section and subsection bodies in the original Zoom-summary Markdown. Task chunks render each history snapshot's name, overview, and ordered to-dos. Oversized bodies or snapshots are split with up to 64 tokens of overlap; independent source bodies and history rows are not combined. Local BAAI/bge-small-en-v1.5 produces 384-dimensional vectors stored in PostgreSQL with pgvector.

Chunks store source ranges rather than another copy of the source text. Meeting chunks use UTF-8 byte ranges in the saved file; task chunks use character ranges in the rendered snapshot. Meeting passages can be indexed independently of task extraction and follow meeting access. Task-history chunks follow current task access.

### Change Task Visibility

**WHEN:** a Leader or Executive changes a task's visibility.  
**THEN:** the change is recorded in its history and restricting it to executives removes ordinary-member assignees.

Visibility and resulting assignment cleanup are saved in one complete snapshot. Reopening access does not restore removed assignments or change source-meeting visibility.

### Change Meeting Visibility

**WHEN:** a Leader or Executive changes a meeting's visibility.  
**THEN:** it is updated and, if requested, the same visibility is applied to all linked tasks, recording task changes and removing ineligible assignees.

The optional application covers every task linked through any historical meeting association, including completed tasks. A preview shows resulting task and assignment changes. Without this option, task visibility remains independent. Meeting and selected task changes are saved together.

### Changing Member Role

**WHEN:** the Leader changes another member's role between Member and Executive.  
**THEN:** their permissions are updated and demotion removes their current executives-only task assignments.

The Leader cannot change their own leadership through this operation. Demotion preserves everyone-visible assignments and records affected task snapshots; promotion does not restore previously removed assignments. A preview lists assignment consequences.

### Task History

**WHEN:** a member reads an accessible task's history.  
**THEN:** complete saved versions are returned newest first, including their editors or accessible source meetings, with the newest version defining the current task.

The highest task_history_id defines current state, not meeting evidence time or insertion timestamps. Each snapshot contains the full task state and identifies a manual editor or a source meeting. Source-meeting details are omitted when that meeting is inaccessible or deleted. Historical identities survive deletion of their original account or meeting. The app compares adjacent snapshots to describe changes.

### Embedded Agent

**WHEN:** a signed-in user sends the assistant a message.  
**THEN:** the backend processes it with their saved conversation and available tools, streams the response, and saves the completed exchange.

Conversation ownership belongs to the user across organization memberships. Backend model execution, tool use, and SSE delivery serve the native app. The feature does not itself define permission-filtered meeting/task retrieval or an evidence-only answering contract; semantic search is a separate feature. Conversation text does not grant permission to newly retrieved organization records.

### Permission-Filtered Semantic Search (RAG)

**WHEN:** the assistant searches meeting and task information for a user's question.  
**THEN:** it returns the closest matching chunks from records the user can currently access, applying membership and visibility restrictions before ranking.

Meeting and task sources retain their respective current access rules. The core scope is access filtering before semantic ranking. Candidate limits, result counts, latest-versus-history search tools, and final answer/citation behavior are not settled by the current chunking design; this map adds no such implementation contract.

## 4. Stretch Goals

### Zoom Notice Intake

**WHEN:** Zoom notifies Ingenious that a summary has been generated for a registered meeting.  
**THEN:** Ingenious automatically fetches and stores that summary and extracts its tasks.

This extends the summary-fetch and extraction journey with an automatic trigger. The agreed product outcome does not specify the older transcript-completion queue, worker, outbox, retry, or recovery design. Those mechanisms require their own design before implementation.

### Leadership Transfer

**WHEN:** the Leader transfers leadership to another current member.  
**THEN:** that member becomes Leader and the former Leader remains an Executive.

The recipient is promoted to Executive when necessary, and the leadership change is saved together. The organization always has one Leader. Related membership management allows the Leader or an Executive to remove another ordinary Member with organization-scoped assignment cleanup; an Executive must first be demoted, and the current Leader cannot be removed.

### Conversation History & Input Budgeting

**WHEN:** the conversation context approaches the model's input limit.  
**THEN:** older context is compressed into a concise summary while recent exchanges are retained and the full conversation remains saved.

Compression changes model input, not the user's permanent conversation. This scope does not fix the original 8,000-token recent-history budget or 1,000-token summary budget. Detailed thresholds and compression-failure behavior remain to be designed.

## 5. Shared design boundaries

- Users authenticate to Ingenious independently of Zoom. Connecting Zoom does not create organization membership or grant access to organization records.
- Organizations own meetings and tasks. A user's conversation remains user-owned across organization memberships.
- Member and Executive are stored membership positions; Leader is derived from the organization's leader identity. Everyone and Executives only are record audiences.
- Current membership, role, and current record visibility govern access. Historical assignments or earlier public snapshots do not grant access.
- New tasks inherit their creating meeting's visibility. Subsequent task visibility is independent unless an Executive or Leader explicitly applies meeting visibility to linked tasks.
- Task edits and assignment cleanup append complete snapshots. Current task state is selected by highest history ID.
- Summary extraction creates new tasks. Automatic cross-meeting task matching and updates are not included in this map.
- Source text, prompts, provider responses, and credentials are not placed in routine logs. Secrets and Zoom credentials stay on the backend.
- The map does not introduce extra recovery workers, durable job machinery, citation endpoints, or input-budget constants beyond the current agreed feature scope.

## 6. Design references

The current feature clauses and tier placement come from the agreed Trello descriptions and revised project-scope image. Detailed contracts are recorded in:

- [Information API design](../core/implementation/information_description.md): organizations, membership, meetings, tasks, visibility, history, and account management.
- [Zoom design](../core/implementation/zoom_description.md): account connection, token renewal, registration, source retrieval, and summary/task extraction.
- [Chunking and embedding design](../core/implementation/chunk_description.md): meeting and task chunk boundaries, source ranges, local embeddings, and storage.
- [Server and chat design](../core/implementation/server_chat.md): backend agent execution, tools, user-owned conversation persistence, and SSE.
- [Session design](../core/implementation/session_description.md): Ingenious account creation, sign-in, and session handling.
- [Database design](../core/implementation/database.md): ownership, complete task snapshots, and source/editor identity.

Some earlier implementation documents describe chunking, search, or automatic ingestion as outside their own implementation scope. Their absence from that runtime is not an exclusion from this project's MVP or Stretch scope. Detailed retrieval, context compression, and automatic summary-notice mechanisms remain open where noted above.
