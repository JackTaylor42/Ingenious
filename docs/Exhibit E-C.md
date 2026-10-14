# Exhibit E-C: Agreed Feature Designs and Ruled-Out Options

**MVP success criteria:** The MVP succeeds when a student organization can use the mobile app to turn available content from registered Zoom meetings or uploaded meeting minutes and transcripts into structured summaries and correctly linked tasks, then retrieve meeting decisions, task ownership, current status, and task history through the backend agent. Clear assignments and updates must be processed automatically, uncertain assignments and source failures must be reported, duplicate automated transcripts must be ignored, and task changes must retain history for manual undo. Members must be able to manage meetings and tasks within their authority, receive the agreed due-date reminders, and use Google Calendar availability to support scheduling, with human approval for agent-created or cancelled Zoom meetings. Access must follow the agreed organization, department, individual, block, and assignment rules across direct viewing and agent retrieval. Shared tasks must remain consistent across organizations, while private information and availability opt-outs remain protected. Together, these capabilities must make meeting information accessible to authorized members and make delegated work easier to identify, follow, and complete.

## 1. Settled designs

### Product and mobile experience

- The app serves student organizations through meeting scheduling, task tracking, structured meeting summaries, and a searchable organizational memory bank.
- All AI processing runs in the backend. The mobile app provides the user interface, accepts prompts, and displays streamed responses from the backend agent.
- The agent calls an LLM to process user requests.
- The skeletal product receives and processes Zoom-generated meeting summaries. The MVP processes meeting minutes or transcripts.
- The functionality targets remain 50% basic interface and create, retrieve, update, and delete operations; 25% advanced functionality using an AI capability or individual third-party integration; and 25% novel functionality combining integrations, deeply embedded AI, or a custom algorithm.
- The central AI capability is automatically identifying tasks and relevant people using existing task and member records, maintaining task information, and retrieving it accurately when queried.

### Organizations, membership, and roles

- Users sign in and initially belong to no organization. They apply to join an organization, and its leader approves membership.
- Any user can create an organization. The founder automatically becomes the leader, who's an executive and receives organization-wide access.
- A user may belong to multiple organizations and multiple departments within an organization.
- Each organization has exactly one leader, who is an executive. The leader can transfer leadership to another member and remain an executive. The leader must transfer leadership before leaving the organization.
- Executives can appoint executives and department leaders. Their authority over content access is defined below.
- Executives can withdraw department leader appointments. Only the leader can withdraw executive appointments.
- Executive appointment automatically adds the member to the Board department; withdrawal removes that Board membership.

### Access to meetings, transcripts, and tasks

- Access is managed through department and individual grants and explicit blocks. It applies to meeting calendar entries, associated transcripts and summaries, and tasks.
- Executives have mandatory visibility of all meetings and tasks in their organization. Department leaders have mandatory visibility of those labeled with their departments. These role-based rights must be retained when access settings change.
- A department grant gives access to everyone in that department. Meetings and tasks can have multiple department labels.
- Explicit inclusion in a meeting's people field grants access to that meeting, its transcript, and its generated tasks, including when the member lacks access to its department.
- Meeting creators can see their meetings. If neither departments nor people are specified, the creator and the organization's executives have access.
- Task assignees always have access to their assigned tasks. Assignment alone does not grant access to a restricted source meeting or its transcript.
- Current task permissions govern access to the overview and all historical task records sharing the same task identifier, regardless of when access was granted.
- Access records include the organization identifier so grants issued by each organization can be distinguished.
- Organization membership and content permissions are enforced through hard filters before retrieval. Relevance scoring cannot grant access to otherwise inaccessible information.
- Organization identifiers associate meetings, summaries, and tasks with the organizations allowed to access them.

### Task access inherited from meetings

- A generated task inherits its meeting's department and individual access grants, combined with the task's existing grants. A new task has no prior grants to combine.
- When a later meeting mentions an existing task, its department and individual access grants expand that task's access. Regranting access through a later meeting restores previously removed task access.
- Removing someone from a meeting's access does not withdraw the access already inherited by its tasks.
- Leaving a department withdraws access obtained through that department because department grants are evaluated against current membership. Individual grants and access through retained task assignments remain.

### Managing access, blocks, and assignments

- Executives and department leaders can change access settings for meetings and tasks they can access, but only for people subordinate to them. Executives manage department leaders and ordinary members within their organization; department leaders manage ordinary members within their own departments.
- Explicitly removing a person's access adds them to the block list and removes their individual access grant. The block prevents access through a department grant, while mandatory executive and department-leader visibility remains protected.
- Granting access adds an access grant and removes the corresponding block.
- Explicitly blocking someone on a task also removes their assignment. Removing an assignment alone preserves access.
- Assignment changes require the same subordinate-only authority as access changes. Assigning someone grants task access. Regranting access does not restore an earlier assignment; reassignment requires a separate action.
- Losing department-based access does not automatically remove an assignment. A retained assignee continues to have task access through the assignment.
- When a member leaves an organization, all their assignments on that organization's tasks and all access grants issued by that organization are removed. Access grants issued by other organizations remain.
- For shared meetings and tasks, an organization's managers can manage access and assignments only within their own organization's authority.

### Private groups for selecting people

- Every user can define and save private groups of people in the database. Each group is private to its creator.
- When managing access, a user can select departments, individual people, or their saved groups.
- Selecting a group copies its current members into the selection. The resulting grants apply to those individuals rather than to a continuing group relationship; later group edits do not change existing grants.
- Group selection is subject to the same subordinate-only authority as selecting people individually.

### Meeting calendar and Zoom operations

- Any member can create or register a meeting in organizations they belong to. They may select more than one of those organizations.
- A meeting's detail page shows its title, start and end times, Zoom link, and optional departments and people. Multiple departments can be selected.
- Members can enter meeting details in the app, and the backend uses the Zoom API to create the meeting and add it to the app's calendar.
- The agent can also arrange Zoom meeting creation and calendar placement, subject to human approval.
- Members can cancel meetings they created. Executives can cancel any meeting in their organization. Agent-assisted cancellation requires human approval and must obey the same cancellation permissions.
- Existing Zoom meetings can be registered by providing a meeting link and selecting the organization or organizations. Departments and people can be added within the app.
- Registration has two states: calendar-only registration, and registration enabled for automatic meeting-content retrieval. Metadata is obtained through authorized Zoom access where available; calendar-only registration supports manually supplied details when automatic retrieval is unavailable.
- Automatic retrieval depends on the necessary Zoom host or account authorization and on content being available.

### Shared meetings and tasks across organizations

- A meeting registered with multiple organizations remains one event, associated with each selected organization.
- Authorized members of those organizations see the same transcript, and processing produces the same shared tasks.
- Shared tasks have a common completion state, overview, and assignee list. An authorized change is reflected across the participating organizations.
- Members from either organization who meet the task's editing permissions can manage it.

### Automatic content reception and duplicate handling

- Members may connect their Zoom accounts through their own OAuth authorization. These connections provide authorized access; the meeting's explicit organization associations determine where its content belongs.
- Only meetings created or registered in the app are candidates for automatic content reception. Meetings created through the app receive their organization associations at creation.
- Zoom notifies the backend when transcript content is ready. The backend fetches and processes the content automatically.
- Incoming content is checked against meeting-instance identifiers and transcript metadata to prevent duplicate storage and processing.
- Once a transcript is stored for the same meeting instance UUID, a later automatically received Zoom transcript is ignored and does not replace it, including when the stored transcript came from a manual upload.
- Zoom transcript arrival notifications are part of the design, including when content has already been supplied for that meeting.

### Missing content and deliberate uploads

- If transcript retrieval fails or content is unavailable, the meeting's summary record contains a source-error entry, including the unavailable-content message and API error code. Metadata identifies it as a source error rather than meeting content.
- The member who created or added the meeting is notified about the retrieval problem.
- Source-error records remain retrievable with their meeting metadata, allowing the agent to identify the relevant meeting and explain why its content is unavailable.
- Members can manually upload transcripts for meetings they created or added at any time. Uploads support metadata such as title, start and end times, organization, and departments; meeting time and organization are required.
- A deliberate upload can supply or revise meeting content and triggers processing that may update task states.
- Uploaded content attached to a shared meeting is available under that meeting's existing organization and visibility rules.
- When meeting content is unavailable, authorized members can still create tasks manually and supply assignees, completion state, and an overview.

### Structured summaries and task processing

- The backend processes meeting content into structured summaries organized around tasks, preserving relevant topics, decisions, and people.
- Summary chunks link meeting evidence to the tasks they discuss. If the content describes a new task, the system creates a task record; existing tasks are identified using the current task database.
- Each task records its name, assignees, completion state, and brief overview. Tasks can belong to multiple departments and have an optional due date.
- Clear task extraction and updates occur automatically without confirmation for every change.
- Uncertain assignments remain unresolved instead of becoming confirmed assignments. The agent seeks clarification when the intended person or the commitment to perform the task is unclear.
- After processing meeting content into a summary and tasks, the agent provides a brief report containing the meeting's topic and details, including title, time, departments, and people; the number of new tasks added; and any problems, including source errors or unresolved assignments.

### Task history, editing, and removal

- Task state changes are saved as new timestamped versions. Previous states remain available for history and manual undo rather than being overwritten.
- The agent compares the dates of the underlying meeting evidence when deciding the current state and generating the task overview. Uploading an older transcript later should add historical evidence without automatically reverting a more recent state.
- Task assignees, leaders of any department associated with the task, and executives can change its completion state or overview. Manual changes also create new versions.
- Relevant department leaders and executives can remove tasks they do not want their organization to track. Removal takes the task out of that organization's active tracking while retaining its history in the memory bank and leaving other organizations' tracking unaffected.
- For tasks with a due date, assignees receive a daily push reminder beginning seven days before the due time.

### Search and organizational memory

- Retrieval combines semantic search, BM25 keyword search, and additional metadata scoring, within the access restrictions described above.
- Meeting-summary chunks provide historical evidence. Searchable task records provide the task's current state and overview. Meeting schedules are also embedded and searchable.
- Queries can use personnel, task, department, and time information to locate relevant records. Meeting metadata also supports finding a meeting whose content is represented by a source-error entry.
- At ingestion, chunks receive term-frequency information and vector embeddings stored with pgvector. Document-frequency statistics are maintained across the chosen search collection as content is ingested.
- Retrieved information and the user's conversation history with the agent provide context for the LLM's answer.
- If no meeting summaries exist, retrieval returns no summary content. The system does not assume an existing organizational memory at first use.

### Availability heat map and Google Calendar

- Members can authorize Google Calendar access to synchronize their schedules for an availability heat map on a separate page.
- Synchronization runs daily at midnight. A manual update action triggers the backend to retrieve the latest schedules.
- The heat map can be filtered by departments or individual members.
- Executives can see availability for all participating members in their organization. Department leaders can see availability for members of their departments. Ordinary members cannot access the heat-map page.
- Members can opt out at any time. Opted-out members are excluded from the heat map.

## 2. Agreed exclusions and ruled-out options

- **Other content platforms:** Ingestion from meeting platforms other than Zoom, integration with external communication platforms including GroupMe and Discord, and external chat histories in the agent's context will not be implemented in the current design. These options are excluded for now.
- **Implicit organization routing:** Inferring a meeting's organization or sharing it across organizations solely from a connected Zoom account or the user's memberships is ruled out. Meetings require explicit organization associations.
- **Link-based content authorization:** Treating possession of a Zoom join link as authorization to retrieve its transcript is rejected. The required Zoom authorization must be obtained separately.
- **Zoom always taking precedence:** Automatically replacing an uploaded transcript with a later Zoom transcript is no longer considered. The later automated duplicate is ignored.
- **Treating retrieval failures as meeting evidence:** Summarizing source-error entries as substantive meeting content or extracting tasks from them is ruled out. These entries only explain unavailable content.
- **Approval as a permission override:** Using human confirmation to bypass the acting user's permissions is rejected. Approval cannot authorize an otherwise forbidden action.
- **The earlier access levels:** The Everyone / Department / None access-level scheme will not be implemented. It is replaced by department and individual grants, explicit blocks, and mandatory role visibility.
- **Access limited by the date of authorization:** Restricting task history to records after a member gained access is no longer considered. Historical access windows will not be implemented; current task access permits the full overview and all task versions.
- **Live group permissions:** Ongoing grants tied to private group membership will not be implemented. Groups only select their current members; later group edits do not update existing grants.
- **Automatic withdrawal of inherited task access:** Revoking inherited task access solely because meeting access was removed is ruled out. Existing task access remains.
- **Permanent removal despite later inheritance:** Keeping removed task access permanently denied despite a later meeting regranting it is rejected. Later inheritance can restore access.
- **Removing assignment whenever department access is lost:** Automatically removing an assignment solely because department membership or department-based access was lost is no longer considered. The assignment continues to grant task access unless the person is explicitly blocked or leaves the organization.
- **Coupling assignment removal to access removal in both directions:** Automatically revoking access when an assignment is removed, or automatically restoring an assignment when access is regranted, is ruled out. Reassignment requires a separate action.
- **Assignment as a way around access-management authority:** Using assignment to bypass subordinate-only access-management authority is rejected. Assignment changes must follow the same authority limits as access grants.
- **Withdrawing grants from every organization on departure:** Removing grants issued by other organizations when a member leaves one organization is ruled out. Only the departing organization's grants are withdrawn.
