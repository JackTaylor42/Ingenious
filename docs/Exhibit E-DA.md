# Exhibit E-DA: UX Interactions Specification (iOS)

**Team:** Ingenious · **App name (prototype):** Ingenious Meetings · **Version:** 11 (including user policy and display decisions of October 13, 2026) · **Platform:** iPhone, portrait, current iOS and the previous major version, Apple Human Interface Guidelines · **Look and feel:** neutral system look

---

## 1. What this document is

This is the plain-text specification of the app's screens and how people move between them. It says what each screen is for, what is on it, what happens at each tap, how the screen changes when something goes wrong, and how the prototype behaves so it can be tested. It contains no code and no finished artwork. Simple Mermaid diagrams show the main flows.

**What the app does.** A student organization registers its Zoom meetings. When a meeting ends, the service behind the app reads the transcript and produces a plain-language summary and a list of tasks with the people responsible. Executives see everything. Ordinary members see only what has been opened to everyone. Members ask questions in everyday language and get answers that cite the tasks they came from, or are told plainly that the records do not say.

**Sources.** The Project Proposal deck (value proposition on slides 6 to 8, functionality on slides 9 to 11), the StoryMap's sixteen cards (SM-01 to SM-16), and the platform and look-and-feel choices above. Citations to slides and cards in the rationale lines explain why a screen exists; they are not needed to build it.

---

## 2. Scope: what is designed and what is left out

| StoryMap card | What the person does in the app |
| --- | --- |
| SM-01 Zoom account connection | Must connect Zoom before using the app; checks or reconnects it later |
| SM-02 Meeting registration and organization routing | Registers a Zoom meeting for their organization |
| SM-03, SM-04 Notice intake, transcript storage | Sees whether a meeting is waiting, processing, ready, or has a problem |
| SM-05 Structured summary and task chunks | Reads the meeting summary, the tasks it produced and a short processing report |
| SM-06 Role-based visibility | Sees only what their role allows; executives see an "Executives only" label |
| SM-07 Resilient processing and recovery | Sees what went wrong with a meeting, is told about it, and asks for another try |
| SM-08 Cross-meeting task matching | Sees that a meeting updated an existing task or created a new one |
| SM-09 Executive controls and assignment rules | Changes visibility, assigns people, edits who is an executive |
| SM-10 Task tracking with dated versions | Reads a task's current state and its dated history |
| SM-11, SM-12 Embedding and search | No screen of their own; used by the Ask screen |
| SM-13 Grounded answering | Asks a question and reads a cited answer |
| SM-14 Conversation history (Stretch) | Asks follow-ups in a saved conversation |
| SM-15 Current-task enrichment (Stretch) | An answer shows the task's current state |
| SM-16 Leadership transfer and member removal (Stretch) | Leader hands over leadership; an executive removes a member; a member leaves |

**Left out on purpose.** Account sign-up, sign-in and password reset (a demo user replaces them); creating or choosing an organization (one organization is active); adding people to an organization; bug reporting; reviews and feedback; payments and subscriptions; push notifications and reminders; creating events, a calendar view and calendar integration (the StoryMap excludes calendar sync and meeting creation); availability heat maps; chat-app integrations; points systems and third-party event trackers; editing summaries, uploading files and organizing files; iPad and landscape; editing a task's state, due date or to-dos by hand (tasks reflect what was said in meetings; the only manual change is who is assigned); security, scale and reliability hardening beyond the visible behavior described here. The StoryMap also excludes manual transcript upload and a full membership-management interface.

**Stretch-only behavior** (not part of the baseline build): Conversations and Start over on Ask, follow-up questions, the "Right now" line in answers (SM-14, SM-15); Transfer leadership, Remove from organization, Leave, and the Remove option for non-leader executives (SM-16); swipe to delete a conversation.

---

## 3. Rules that apply to every screen

1. **Structure.** A bottom tab bar with four tabs. Each tab holds its own navigation stack. Tab root screens use a large title that shrinks when the list scrolls; pushed detail screens use a small inline title that names the kind of screen ("Meeting", "Task", "Source", "History", "People", "Processing details", "Zoom connection") and show the item's full name as the first line of content, so a long name never competes with the Back label. Creating or deciding something opens a sheet from the bottom with Cancel at top left and the confirming action at top right. A sheet may hold its own navigation stack.
2. **Navigation.** A detail screen is pushed onto the stack of the tab the person is in. **The app never switches tabs by itself.** Back returns to the previous screen of the same tab; tapping the selected tab icon returns to its root. A person may move from a task to a meeting to a task without limit; Back retraces the steps. The Zoom connection screen (SCR-16) can be pushed from the Meetings banner, from the Organization tab, from Processing details, or inside the Register sheet.
3. **Controls.** Standard system controls: lists, disclosure groups, segmented controls (short labels), text fields, buttons, alerts, action sheets and sheets. A row that pushes a screen shows a right-pointing chevron, with its current value on the right where it has one; an action row that pushes a screen (Connect Zoom, Reconnect Zoom) has a blue title and a chevron. A row that expands in place shows a down chevron that turns up when it is open. **A row that opens a sheet or performs an action has a blue title, no chevron, and its current value on the right in gray.** **Custom parts** are built from these and are described once here: a **tag** is a small rounded rectangle with Footnote text in the primary label color on a light gray fill (New, Updated, For you, Current); the tag **Executives only** also carries its symbol; a **banner row** is the first row of a list with a light orange fill, an orange warning symbol and primary-color text; a **card** is a rounded rectangle with the system secondary background; the **input bar** is a standard text field with an **Ask** button docked above the tab bar. Fills use system colors that adapt to dark mode.
4. **Touch.** Every app-owned tappable control is at least 44 by 44 points. Toggle switches are drawn at 72 by 44 points. The system keyboard uses its standard layout and is outside this sizing requirement.
5. **Type and color.** System font with Dynamic Type; in the large-text mockups all app text is enlarged consistently to 1.5 times its default size, including navigation titles, tab labels, input text and button labels. The system status bar and keyboard retain their standard sizes. Rows and input fields grow taller and wrap instead of truncating (inline titles truncate at the end); system colors. **Blue appears only on things that can be tapped.** Status is never shown by color alone: each status has a word and a symbol, and VoiceOver reads the status word first. Secondary text uses the system secondary label color or darker, at Footnote size or larger. A disabled button keeps secondary-label text with a thin outline, so the reason beside it is still tied to it; a disabled text button in a navigation bar (Register, Save) is just secondary-label text, as on the system. System controls keep their system colors (a switch is green when on).
6. **Light mode first.** Dark mode follows the system but is not tested.
7. **Language.** Plain English. No code names, no error numbers, no words such as "job", "chunk", "embedding" or "version". People are shown by name, tasks and meetings by title. Names inside messages are filled in from the data; the examples in this document use the demo people.
8. **Empty, loading and error states.** Every list and every screen that loads data has an empty state, a loading state (system spinner) and an error state ("Couldn't load this." with **Try again**, which reloads). Empty and error states use one pattern, the same as Not found: a centered symbol, one sentence, and where it helps one blue button. Where a Save, Register or Ask button already exists, it is the retry and no second button appears. The one exception is an Ask answer card, which carries its own **Try again** because the input bar may already hold a new question.
9. **Refreshing.** Every list and detail screen supports pull to refresh. While a screen shows a meeting that is Waiting or Processing the app re-checks every 10 seconds; while Ask is Working it re-checks every 2 seconds. It stops when the status is final or the screen is closed.
10. **Confirmation and saving.** Changes to who can see something and to someone's role show a consequence line and are confirmed by **Save**. Removing a person and handing over leadership ask once in an alert whose title names the person and whose button is a specific verb. Assigning and unassigning ask nothing. On success every sheet closes and the screen behind it already shows the new value; there is no extra message. The one exception is **Register a meeting** opened from the Organization tab, where the new row is on another tab: that screen shows the plain, non-tappable line "Registered. It is in your Meetings list." at the top until the person leaves the tab. **On failure the sheet stays open and a red line appears directly under the navigation bar, above the sheet's content; it stays until the person taps the button again, closes the sheet or taps its own Dismiss.** On a full screen the same red line appears under the navigation bar with a **Dismiss** button. A message about one field appears under that field.
11. **Unsaved changes.** On any sheet with unsaved changes, Cancel or swiping down shows an action sheet with **Discard Changes** (red) and **Keep Editing**.
12. **Absent or disabled.** If the person has no right to an action at all, the control is **absent**, so the screen does not reveal what others can do. If the person has the right but a rule blocks the action now, or blocks one specific item, it is shown **disabled with a one-line reason**.
13. **Hidden means absent, and one rule for origins.** A member never sees a lock, a count of hidden items, or a message that something was hidden. The title, people and summary of a meeting are shown only to people who may see that meeting. Wherever a task's information comes from a meeting the person may not see (History, Where this came from, a Source) the app shows only "Update on Oct 14" in the primary label color without a chevron, with no title, no link and no word "meeting". **The text recorded about a task (its state, overview, to-dos, people, and the passage in a Source) belongs to the task and is shown to anyone who may see the task, even when it came from an executives-only meeting.** This is intended. Counts and lists on a screen include only items the person may see. If a person opens something that has become unavailable to them (for example after a role change, from a list loaded earlier) they see **Not found** (SCR-17).
14. **Status words, symbols and colors.** Red marks problems, overdue and destructive actions (Leave, Remove, Transfer, and Restore in the demo reset alert). Orange appears only as the banner fill and on the warning symbol (also used on the Zoom connection row). Everything else is gray or the primary label color.

| Thing | Word | Symbol (SF Symbols) | Color |
| --- | --- | --- | --- |
| Meeting | Waiting for transcript | clock | Gray |
| Meeting | Processing | arrow.triangle.2.circlepath | Gray |
| Meeting | Ready | checkmark.circle | Gray |
| Meeting | Problem | exclamationmark.triangle | Red |
| Task | Open | circle | Gray |
| Task | In progress | circle.lefthalf.filled | Gray |
| Task | Done | checkmark.circle.fill | Gray |
| Visibility | Executives only | person.2.badge.key | Gray |
| Tabs | Meetings, Tasks, Ask, Organization | calendar, checklist, bubble.left.and.bubble.right, building.2 | |

15. **Text sizes and rows.** Row titles use the system Body style in semibold; secondary lines use Footnote; status uses Subheadline with its symbol. A list row has at most three lines at the default text size (an Updated task in a Ready meeting adds its "Changed:" line as a fourth) and is at least 60 points tall; at larger text sizes the same three parts simply wrap and the row grows.
16. **Tab badges.** The **Meetings** tab shows a number badge for the Problem meetings the person registered (for executives, all Problem meetings); it goes away when the problem is fixed, not when the meeting is viewed. The **Tasks** tab shows a number badge for tasks newly assigned to the person since they last opened the Tasks tab; those rows carry the tag **For you** until the row is opened; the badge clears when the Tasks tab is opened, even if a row still carries the tag.
17. **Recovery actions for a failed meeting.** What a person can do depends on who they are and why it failed (the table follows).

**Confirmed audience policy (October 13, 2026).** New tasks inherit their creating meeting's audience; subsequent task and meeting audiences remain independent. Everyone with current meeting access can read its processing report. Processing error text and source-error/failed-assignment diagnostic details are shown only to its registrant while they retain meeting access. Other viewers see generic status and permitted outcome counts, with error reasons and diagnostic Not applied rows omitted. Problem badges and permitted recovery controls remain available; their non-registrant guidance identifies who must act without disclosing error details. This restriction concerns meeting-processing diagnostics; feedback for a user's own Save/Register/Ask action is shown to that user.

| Why it failed | Registrant | Executive who did not register it | Anyone else |
| --- | --- | --- | --- |
| Not the lost-Zoom case | **Process again** | **Process again** | Generic status only; no error reason |
| Zoom access was lost | **Reconnect Zoom** (no Process again) | **Process again**, disabled, with "Waiting for Jordan Lee to take action." | Generic status and guidance only: "Jordan Lee needs to take action." | These badges are the app's only notifications.

---

## 4. People and roles

| Role | Who | What changes in the app |
| --- | --- | --- |
| **Member** | An ordinary member | Sees only everyone-visible meetings and tasks. No visibility, assignment or role controls. |
| **Executive** | A member the leader has made an executive | Sees everything. Changes visibility, assigns and unassigns people, registers executives-only meetings. (Stretch) removes ordinary members. |
| **Leader** | The one executive who founded the organization | Everything an executive can do, plus edits who is an executive and (Stretch) hands over leadership. |

---

## 5. The prototype: demo users, data and scripted behavior

### 5.1 Demo users and controls

The app opens on **Welcome** (SCR-01), a list of three prepared demo users who can sign in; a fourth person, Priya Nair, appears only in lists and as an assignee. All belong to **Demo Student Club**. "Today" in the demo is the fixed date Oct 16, not the device clock. Roles shown in the list are the current roles. At the bottom of the Organization tab (SCR-13) a **Demo only** section holds these rows:

- **Switch user.** Returns to Welcome. It **keeps** all data changes, but clears the Ask thread, the All/My choice, every navigation stack and the selected tab, so a tester can compare what two roles see without one person's screens leaking to the next.
- **Zoom link state.** A row with the current value that opens a list: Connected / Needs reconnecting / Not connected. It applies to the signed-in person. Needs reconnecting shows the banner at once. Not connected makes registering fail with "Zoom isn't connected." at once, and shows the Connect Zoom gate (SCR-18) at the next sign-in.
- **Next question fails** and **Next Process again fails.** Switches that make the next Ask question, or the next Process again, fail once so the error states can be tested.
- **Reset demo data.** Asks "Restore the demo data?" with **Restore** and **Cancel**; then restores the starting data, restarts the scripted timers, sets every Zoom link to Connected, and returns to Welcome.

Every Zoom link starts Connected, so no one sees the banner or the gate at first launch. "Zoom access was lost" is the recorded reason for the Volunteer social meeting; its registrant can still tap **Reconnect Zoom**, which re-confirms the link and processes the meeting again. The system web sign-in sheet that Zoom would show is replaced in the demo by a stand-in sheet (SCR-20) with **Allow** and **Cancel**, so both outcomes can be tested. Dates show month and day; the demo year is not displayed.

| Person | Role | Signs in |
| --- | --- | --- |
| Alex Kim | Executive and leader | Yes |
| Sam Rivera | Executive (not the leader) | Yes |
| Jordan Lee | Member | Yes |
| Priya Nair | Member | No |

### 5.2 Starting data

| Meeting | Visible to | State | Registered by |
| --- | --- | --- | --- |
| Weekly exec meeting (Oct 14) | Executives only | Ready | Alex |
| General meeting (Oct 7) | Everyone | Ready; two items left out; one assignment not applied | Alex |
| Fundraiser planning (Oct 15) | Everyone | Processing | Alex |
| Alumni mixer (Oct 8) | Everyone | Problem: Zoom has no transcript for this meeting | Alex |
| Volunteer social (Oct 9) | Everyone | Problem: Zoom access was lost | Jordan |
| Open house planning (Oct 20) | Everyone | Waiting for transcript | Jordan |

| Task | Visible to | State | People | Due | Overview | To-dos |
| --- | --- | --- | --- | --- | --- | --- |
| Book the venue | Everyone | In progress | Alex | Oct 23 | Alex is booking the venue; the deposit was approved on Oct 14. | Pay the deposit; Confirm the date with the venue |
| Order T-shirts | Everyone | Open | Jordan | Oct 30 | Jordan will order the club T-shirts once the budget is confirmed. | Get the final headcount; Place the order |
| Confirm the AV rental | Everyone | Open (overdue) | Sam | Oct 15 | Sam is confirming the AV equipment for the fundraiser. | Call the rental company |
| Send the follow-up email | Everyone | Done | Sam | Oct 9 | Sam sent the follow-up email to all members. | (none) |
| Review sponsor contracts | Executives only | Open | Alex | Nov 4 | Alex is reviewing the three sponsor contracts before signing. | Read each contract; Flag changes to the executives |

| Task | Came from |
| --- | --- |
| Book the venue | General meeting (New); Weekly exec meeting (Updated: state, overview) |
| Order T-shirts, Confirm the AV rental, Send the follow-up email | General meeting (New) |
| Review sponsor contracts | Weekly exec meeting (New) |

| Ready meeting | Topics | Decisions | People mentioned |
| --- | --- | --- | --- |
| General meeting (Oct 7) | Fall recruitment; Venue for the fundraiser; T-shirt order | Hold the fundraiser on Oct 23; Order T-shirts after the budget is confirmed | Alex Kim, Jordan Lee, Sam Rivera |
| Weekly exec meeting (Oct 14) | Budget; Sponsors | Approve the venue deposit | Alex Kim, Priya Nair |

"Book the venue" has two history entries. First, from the General meeting on Oct 7: "Created: Open · Due: Oct 23 · People: Alex". Second, from the Weekly exec meeting on Oct 14: "State: Open → In progress · Overview updated". Its Where this came from list shows both meetings.

**Passages shown in Sources.** Book the venue, recorded Oct 14: "Alex will book the venue now that the deposit has been approved. Target date is Oct 23." Book the venue, recorded Oct 7: "Alex agreed to look into booking the venue for the fundraiser on Oct 23." Order T-shirts, recorded Oct 7: "Jordan will order T-shirts once the budget is confirmed." Review sponsor contracts, recorded Oct 14: "Alex will review the sponsor contracts and report back by Nov 4."

**Processing report of the General meeting (SCR-05).** Meeting: Oct 7, 6:00 PM. Tasks found: 4 created, 0 changed. Items left out: 2. Not applied: "Order T-shirts: 'Chris' was also named, but the name didn't match anyone in the club, so that person was not assigned."

### 5.3 Scripted behavior

Timers run only while the app is open and count from app launch. Switch user does not pause or restart them; Reset restarts them. New tasks take the visibility of the meeting that created them.

- **Meeting status.** Fundraiser planning becomes Ready 20 seconds after the app opens, with the task **Prepare the sponsor pitch** (New, Sam, due Oct 28; "Sam is preparing the pitch deck for sponsors."; to-do "Draft the slides"; Topics: Sponsor pitch; Decisions: Pitch to three sponsors; People: Priya Nair). **Process again** on Alumni mixer makes it Processing, then Ready after 10 seconds (the Demo only row **Next Process again fails** makes the next attempt fail once with "Couldn't start another try."), with the task **Book the alumni speaker** (New, Sam, due Nov 1; "Sam is lining up a speaker for the alumni mixer."; to-do "Email the speaker"; Topics: Alumni speaker; Decisions: Invite one speaker; People: Sam Rivera). Reconnecting Zoom as Jordan restarts Volunteer social: Processing, then Ready after 10 seconds, with the task **Recruit volunteers** (New, Jordan, due Oct 25; "Jordan is collecting volunteer sign-ups for the social."; to-do "Share the sign-up form"; Topics: Volunteer sign-ups). A newly registered meeting stays Waiting.
- **Registering** (spaces and dashes ignored; 9 to 11 digits): 987 654 321 creates the meeting "Ingenious planning session", Oct 21, 6:00 PM, Waiting, registered by the signed-in person; 111 111 111 and any number not listed here are unknown to Zoom; 222 222 222 belongs to another host; 333 333 333 is already registered (so a second 987 654 321 is too); 444 444 444 is the person's personal meeting number. A title the person types replaces the title Zoom supplies; if neither exists the title is "Untitled meeting".
- **Ask** (each answer appears 3 seconds after **Ask**; the real service may take longer; matching ignores case; if a question contains several keywords the first in this order wins): "venue": "Alex Kim is booking the venue. The deposit was approved on Oct 14 and the target date is Oct 23." with sources Book the venue (Oct 14) and Book the venue (Oct 7); "shirt": "Jordan Lee is ordering the T-shirts, due Oct 30." with source Order T-shirts (Oct 7); "sponsor": for executives "Alex Kim is reviewing the sponsor contracts, due Nov 4." with source Review sponsor contracts (Oct 14), for members the not-enough-information answer; a question containing "decid": "The group decided to hold the fundraiser on Oct 23 and to order T-shirts after the budget is confirmed." with source Book the venue (Oct 7); anything else: not enough information. Failures are never forced in the main flow. To test the Error state, the Demo only row **Next question fails** makes the next question fail once. The two tappable examples on the empty Ask screen are "Who is booking the venue?" and "What is the budget for the fundraiser?".
- **Badges.** Meetings badge: Alex 2 and Sam 2 (all Problem meetings), Jordan 1 (Volunteer social). Jordan's Tasks badge shows 1 after Recruit volunteers appears; Sam's shows 1 after Prepare the sponsor pitch or Book the alumni speaker appears.
- **Data lives in memory** and survives Switch user, but not closing the app.

---

## 6. App structure

```mermaid
flowchart TD
    W[SCR-01 Welcome] --> G[SCR-18 Connect Zoom gate]
    W --> T
    G --> T
    G --> S[SCR-20 Zoom sign-in stand-in sheet]
    subgraph T[Tab bar]
        M[Meetings SCR-02]
        K[Tasks SCR-06]
        A[Ask SCR-11]
        O[Organization SCR-13]
    end
    M --> M1[Meeting detail SCR-04]
    M1 --> M2[Processing details SCR-05]
    M2 --> Z
    M1 --> Z
    M --> R[Register a meeting SCR-03 sheet]
    R --> Z[Zoom connection SCR-16]
    M --> Z
    M1 --> K1
    K --> K1[Task detail SCR-07] --> K2[History SCR-08]
    M1 --> K3
    K1 --> M1
    K1 --> K3[Who can see this SCR-09 sheet]
    K1 --> K4[Assign people SCR-10 sheet]
    A --> A1[Source SCR-12] --> K1
    A1 --> M1
    A --> A2[Conversations SCR-19 sheet, Stretch]
    O --> O1[People SCR-14] --> O2[Person SCR-15 sheet]
    O --> Z
    O --> R
    O --> W
    Z --> S
    X[Not found SCR-17] -.-> M1
    X -.-> K1
    X -.-> A1
```

| Tab | Purpose | Root screen |
| --- | --- | --- |
| Meetings | See the organization's meetings and what came out of them | SCR-02 |
| Tasks | See every task, who has it and what state it is in | SCR-06 |
| Ask | Ask a question and get a cited answer | SCR-11 |
| Organization | Who you are, people, Zoom connection, register a meeting | SCR-13 |

---

## 7. Flows

### Flow 1. Connect Zoom, and repair the link later (SM-01)
*Why:* The StoryMap's first stage is "Link my Zoom", and an account is only active once Zoom is connected. No transcript arrives without it, so this is core.
1. A person whose Zoom is **Not connected** signs in and sees the gate (SCR-18): **Connect Zoom**. Until it succeeds they cannot reach the tabs. In the demo, **Back to demo users** returns to Welcome.
2. Tap **Connect Zoom**: the Zoom sign-in sheet opens (SCR-20 in the demo). **Allow** connects; **Cancel** returns to the gate with "Zoom was not connected."
3. Later, a banner at the top of the Meetings list and the Organization screen appears when the person's own link **needs reconnecting**. Tap it to push SCR-16 on the current tab, then tap **Reconnect Zoom**. Success: SCR-16 shows **Connected as** the person's name and, if meetings were waiting on it, "Meetings that were waiting on this will be tried again."

### Flow 2. Register a meeting (SM-02)
*Why:* "Tell the app which meeting is the club's." Registration decides who may see everything the meeting produces.
1. Meetings tab **+**, or Organization tab **Register a meeting**.
2. Enter the Zoom meeting number; optionally a title. Choose the audience during registration: Everyone is preselected; executives may retain it or choose Executives only. Members register Everyone. Keeping the default does not require an extra tap.
3. Tap **Register**. Success: the sheet closes. The new meeting is in the Meetings list at its date position, as **Waiting for transcript**; if the person registered from the Organization tab they see the line "Registered. It is in your Meetings list." and find it by opening the Meetings tab. Failure: the sheet stays open with a sentence under the number field.

### Flow 3. Read what a meeting produced (SM-03 to SM-05, SM-08)
*Why:* "Know what was decided and who owes what" (deck slides 6 and 8).
1. Meetings tab, tap a meeting (SCR-02, then SCR-04).
2. See the tasks the meeting produced (tagged **New** or **Updated**) and tap one (SCR-07), or scroll to read the summary below them.
3. Tap **Processing details** (SCR-05) to see a short report of how the meeting was processed.

### Flow 4. Recover a failed meeting (SM-07)
*Why:* A failed transcript must not be a dead end, and whoever registered the meeting must be told (deck slide 4: last-minute scrambling).
1. The Meetings tab badge counts the Problem meetings the person registered; for executives, it counts all Problem meetings. The row shows **Problem**.
2. Open it. The processing error reason is shown only to the registrant; other viewers see generic Problem status and permitted recovery guidance. What the person can do follows section 3, rule 17.
3. After the registrant reconnects Zoom, the meeting is processed again by itself.
4. Everyone who can see the meeting can tap **Processing details** (SCR-05) to read the report. Error details within it are registrant-only.

### Flow 5. See who has a task and what changed (SM-05, SM-10)
*Why:* "Tracker for delegated task, people in charge, and completion state" (deck slide 6), and "app notification for delegated tasks" (slide 7).
1. The Tasks tab badge counts tasks newly assigned to the person. Open the tab, scan the list (SCR-06); new ones carry **For you**. Tap a task (SCR-07).
2. Read state, due date, people, overview and to-dos. Tap **History** (SCR-08) for dated entries.

### Flow 6. Ask a question (SM-12, SM-13)
*Why:* "AI-powered memory bank for meeting summary, decision extraction, and query" (deck slide 6).
1. Ask tab. Type a question or tap an example (which fills the field), then tap **Ask**. The field clears and the keyboard closes.
2. A working state shows while the answer is prepared. One question runs at a time.
3. The answer appears with its sources. Tap a source (SCR-12), read the passage, then tap **Open task** (SCR-07, on the Ask tab's stack).
4. If the records do not say, the app says so and shows no sources.

### Flow 7. Decide who can see something and who is responsible (SM-09)
*Why:* "Transferring executive-level organization to members" (deck slide 4) needs executives to control access and ownership.
1. An executive opens a task (SCR-07) or a meeting (SCR-04).
2. **Who can see this** (in **Executive controls** at the bottom of both): tap the row, choose, read the consequence line, tap **Save** (SCR-09). Save is the confirmation.
3. **Assign**: tap **Assign** next to People on the task (SCR-10), tick people, tap **Save**.

### Flow 8. Manage people (SM-09, SM-16)
1. Organization tab, **People** (SCR-14). The leader taps **Manage** on another person (SCR-15), changes **Role** between Member and Executive, reads the consequence line and taps **Save**.
2. (Stretch) The leader may tap **Transfer leadership**. (Stretch) Any executive may open an ordinary member and tap **Remove from organization**. To remove an executive the leader first sets them to Member and saves.
3. (Stretch) A member leaves with **Leave Demo Student Club**, near the bottom of the Organization tab above the Demo only section; the leader must transfer leadership first.

### Flow 9. Follow up in a conversation (SM-14, Stretch)
In the baseline build each question is answered on its own and a follow-up is treated as a new question. In the Stretch build the field reads "Ask a follow-up", an answer is added to the same thread, **Start over** (top right) clears the thread, and **Conversations** (top left) opens the saved conversations (SCR-19).

---

## 8. Screens

For every screen: **Goal**, **Rationale**, **Layout** (top to bottom), **Actions** (tap by tap), **States**, **Roles**. Anything marked (Stretch) is not part of the baseline build. Tab root screens are titled with the tab's name, except Organization, which is titled with the organization's name.

### SCR-01 Welcome (demo entry)
- **Goal.** Get a test person signed in as a prepared demo user with one tap.
- **Rationale.** The app needs a signed-in person to show anything, but sign-in is outside the value (the StoryMap starts after sign-in). Demo users keep the executive, non-leader executive and member views, which drive the design.
- **Layout.** A root screen (no Back). Large title **Choose a demo user**; a grouped list of three rows, each with the person's name and, below it in gray, the current role ("Executive and leader", "Executive", "Member"); a footnote "Ingenious Meetings · Demo organization: Demo Student Club".
- **Actions.** Tap a row. If the person's Zoom is Connected, the tab bar replaces this screen and the Meetings tab opens signed in as that person. If it is Not connected, SCR-18 opens first.
- **States.** None; no text fields.
- **Roles.** Not applicable.

### SCR-02 Meetings (list)
- **Goal.** See every meeting the person may see and where each stands.
- **Rationale.** StoryMap stages 3 and 4 ("Transcript arrives on its own", "Know what was decided"). Status on each row answers "has it been processed?" without opening anything.
- **Layout.** Large title **Meetings**; **+** top right (blue); the Meetings tab shows its badge. When relevant, the first item is the "Zoom needs reconnecting" banner row. One list ordered by the meeting's date, latest first (a future meeting is at the top). Each occurrence of a recurring meeting is its own row, with the same title and its own date, added when Zoom delivers that occurrence's transcript. Each row, top to bottom: title; status word with symbol; date and time, and **Executives only** after it for executives.
- **Actions.** Tap a row: SCR-04. Tap **+**: SCR-03. Tap the banner: SCR-16.
- **States.** Empty: "No meetings yet. Register your first Zoom meeting." with a blue **Register a meeting** button (rule 8). Loading and error per section 3.
- **Roles.** Members never see executives-only meetings, and never see that any exist. The banner appears only for the signed-in person's own link, and only when it needs reconnecting.

### SCR-03 Register a meeting (sheet)
- **Goal.** Tell the app which Zoom meeting belongs to the organization and who may see what it produces.
- **Rationale.** SM-02. A meeting has exactly one owning organization and a visibility, and everything produced from it inherits those rules.
- **Layout.** Navigation bar: Cancel (top left), title **Register a meeting**, **Register** (top right, enabled when the number has 9 to 11 digits). Below the bar, when there is a failure, the red line (rule 10). Then the form, in the system inset grouped style with the label on the left of each row. First row: **Zoom meeting number** (number pad, placeholder "9 to 11 digits"; a **Done** button above the pad, or tapping outside the field, closes the keyboard; spaces and dashes are ignored if pasted), with the hint under it: "A scheduled meeting you host, not your personal number." (the hint is hidden while a number error shows) Then **Title** (optional, placeholder "Use Zoom's title"). Executives also see **Who can see it** as a segmented control (**Everyone** selected by default / **Executives only**); members see no such control and a plain line: "Visible to everyone in Demo Student Club." Last, a footnote: "One registration covers every repeat of a recurring meeting. Only the meeting's host can register it."
- **Actions.** Fill in the number, tap **Register**.
- **States.** Registering: **Register** is replaced by a spinner and fields are locked. Problems with the number appear in red under the number field when **Register** is tapped: "Zoom doesn't know this meeting for your account." / "You are not the host of this meeting." / "This is your personal meeting number, which Zoom reuses for every meeting. Use a scheduled meeting's number." / "This meeting is already registered." / "Zoom isn't connected." with the action row **Connect Zoom**, which pushes SCR-16 inside the sheet so the typed values are kept; when the link is connected there, it returns to the form. A failure that is not about the number ("Couldn't register. Check your connection.") appears as the red line under the navigation bar.
- **Roles.** Executives choose visibility; members do not see the choice.

### SCR-04 Meeting detail
- **Goal.** Read what happened in the meeting and what came of it.
- **Rationale.** SM-05's output: the tasks derived from it (deck slide 6) and a structured summary (topic, decision, people; slide 8). Tasks come first because they are the payoff.
- **Layout.** Inline title **Meeting**; first line of content: the full meeting title; status word with symbol; date and time; for executives the tag **Executives only** after the date when the meeting is executives-only. Then by state:
  - **Ready:** **Tasks from this meeting** (rows: task name with the tag **New** or **Updated**; then state word with symbol; then people by first name; for an updated task a line "Changed: state, overview"; if there are no tasks to show: "No tasks to show for this meeting."). **Summary** lists with no entries are not shown; **Summary** with three short lists: **Topics**, **Decisions**, **People mentioned**; a **Processing details** row.
  - **Waiting for transcript:** "No transcript yet. It appears here after the meeting has ended and Zoom has finished processing the recording. This needs cloud recording with an audio transcript turned on in Zoom." and the **Processing details** row.
  - **Processing:** spinner, "Reading the transcript.", and the **Processing details** row.
  - **Problem:** "This meeting couldn't be processed."; registrants also see the reason line from SCR-05 ("Zoom has no transcript for this meeting. Cloud recording and audio transcript must be on."). Then the action/guidance from rule 17 and the **Processing details** row. Other viewers see no error reason.
  - In every state, for executives only, a last section **Executive controls** with the row **Who can see this** (blue title, current value on the right).
- **Actions.** Tap a task: SCR-07. Tap **Processing details**: SCR-05. **Process again**: the button shows a spinner, then the status changes to Processing. **Reconnect Zoom**: SCR-16. **Who can see this**: SCR-09.
- **States.** Loading; Not found (SCR-17). If **Process again** cannot be started: red line "Couldn't start another try." under the navigation bar with **Dismiss**.
- **Roles.** Members get Not found for an executives-only meeting, and never see an executives-only task listed under a meeting they can see.

### SCR-05 Processing details
- **Goal.** Explain what happened to a meeting and, when it failed, offer the way forward.
- **Rationale.** SM-05, SM-07 and SM-08: anyone who can see a meeting sees permitted processing outcomes; only its registrant sees error details. Permitted recovery actions follow rule 17.
- **Layout.** Inline title **Processing details**; the full meeting title and its date and time. Rows in this fixed order: **Transcript** (Stored / Not received yet / Could not be retrieved, with one reason line); **Summary** (Done / In progress / Not started / Could not be completed, with a reason line if it failed); **Tasks found** ("4 created, 0 changed", counting only tasks the person may see); **Items left out** ("2 things said in this meeting couldn't be turned into tasks and are left out. Nothing needs to be done."), shown only above zero; **Not applied**, lines such as "Order T-shirts: 'Chris' was also named, but the name didn't match anyone in the club, so that person was not assigned.", shown only for tasks the person may see; **Registered by** (name). Each row starts with its status symbol (checkmark.circle for good, exclamationmark.triangle in red for a failed row, clock for waiting). Last, below the rows, the action from the table in rule 17 (for the registrant of a lost-Zoom meeting this is the single **Reconnect Zoom** row that also follows the reason line).
- **Reasons shown (Transcript):** "Zoom has no transcript for this meeting. Cloud recording and audio transcript must be on." / "Zoom did not respond." / "The transcript was empty." / "The transcript was too large." / "Zoom access was lost. Jordan Lee needs to reconnect Zoom." (for the registrant: "Zoom access was lost. Reconnect Zoom to try again." with the action row **Reconnect Zoom**, which pushes SCR-16). Summary failed: "The summary could not be completed." Waiting: "No transcript yet."
- **Actions.** **Process again** asks the service to repeat only the step that failed; SCR-05 is popped and SCR-04 shows Processing.
- **States.** While the request is being accepted, **Process again** shows a spinner. If the request fails: red line "Couldn't start another try." under the navigation bar with **Dismiss**.
- **Roles.** The screen is open to everyone who can see the meeting. Error reason lines and diagnostic Not applied entries are registrant-only; other viewers see generic status and permitted outcome counts. The action follows rule 17. Own-action retry feedback is shown to its actor.

### SCR-06 Tasks (list)
- **Goal.** See every task the person may see, who has it and whether it is done.
- **Rationale.** The to-do list offering (deck slide 6), the delegated-task notification (slide 7) and StoryMap stage 6 ("See each task's current state and history").
- **Layout.** Large title **Tasks**; the Tasks tab shows its badge; segmented control **All tasks** / **My tasks**. Two disclosure groups: **Open and in progress** (expanded; soonest due first, no due date last) and **Done** (collapsed, with a count in its header; most recently due first; with a count of 0 the header has no chevron and does nothing). Each row, at most three lines: (1) task name with the tag **For you** if new to the person; (2) state word with symbol, and for tasks with a due date "· Due Oct 23", written "· Overdue Oct 15" in red when the task is not done and past due; (3) people by first name in alphabetical order, at most two then "+N" ("Alex, Jordan +2"; if two people share a first name their full names are used), then the **Executives only** tag for executives.
- **Actions.** Tap a row: SCR-07. Tap a group header to expand or collapse it.
- **States.**

| Situation | What shows |
| --- | --- |
| All tasks, none at all | "No tasks yet. Tasks appear after a meeting is processed." |
| All tasks, none open | Open group reads "Nothing open."; Done group shown |
| My tasks, none at all | "Nothing is assigned to you." |
| My tasks, none open | Open group reads "Nothing open is assigned to you."; Done group shown |

  Loading and error per section 3.
- **Roles.** Members never see executives-only tasks.

### SCR-07 Task detail
- **Goal.** See one task's current state and who is responsible; executives can act on it.
- **Rationale.** SM-10 (current state, dated history) and SM-09 (executive controls). It answers "track tasks and person in charge" (deck slide 7).
- **Layout.** Inline title **Task**; first line of content: the task name, with the tag **Executives only** after it for executives when the task is executives-only. Then: **State** (word and symbol) with the gray line "State and due date come from meetings."; **Due date** ("No due date" if none); **People** (full names, or "No one is assigned yet."; for executives the action text **Assign** at the trailing edge, and the whole row opens SCR-10); **Overview**; **To-dos** (plain bullet list, not tickable; "No to-dos" if none); **History** row ("History · 2 entries" or "History · 1 entry", the number of entries the task has; chevron); **Where this came from** (rows "Weekly exec meeting · Oct 14", tappable with a chevron, or "Update on Oct 14", not tappable and without a chevron; absent if empty); and, for executives only, a last section **Executive controls** with the row **Who can see this** (blue title, current value on the right).
- **Actions.** **History**: SCR-08. A tappable origin row: SCR-04. **Assign**: SCR-10. **Who can see this**: SCR-09.
- **States.** Loading; Not found.
- **Roles.** Members see everything except the executive controls. Origins follow rule 13.

### SCR-08 History
- **Goal.** See how the task changed over time.
- **Rationale.** SM-10, "Task tracking with dated versions". An entry is recorded when a meeting changes the task, or when a person's assignment changes (including people removed when a task becomes executives-only or when a person loses executive status), because the person in charge is part of the record. Changing visibility alone records nothing. Names of people appear because every member can see the People list.
- **Layout.** Inline title **History**; the task name as the first line of content; entries with the newest date first; the top entry carries the tag **Current**. Each row, top to bottom: the change line, then the source and date. The change line lists only what changed, old value then new: "State: Open → In progress", "Due: Oct 20 → Oct 23", "People: Alex → Alex, Jordan", "Overview updated", "To-dos updated". The first entry reads "Created: Open · Due: Oct 23 · People: Alex". The source is "Weekly exec meeting · Oct 14", or "Changed by Alex Kim · Oct 16" for an assignment change (not tappable), or "Update on Oct 14" when the person may not see the meeting.
- **Actions.** Tap anywhere on a row: it expands in place (the chevron turns) to show that entry's state, overview, due date, to-dos and people. Several rows can be open. The source line is plain text and does not open the meeting (use Where this came from on the task).
- **States.** A task with one entry shows just its Created row.
- **Roles.** Same as the task. Origins follow rule 13.

### SCR-09 Who can see this (sheet)
- **Goal.** Let an executive decide who can see a meeting or a task, knowing the consequence first.
- **Rationale.** SM-09 and SM-06: visibility is the control that makes the app safe for leadership content. For meetings it includes the card's optional "also apply to the tasks this meeting created".
- **Layout.** Navigation bar: Cancel, title **Who can see this?**; the item's name is the first line of content below the bar, **Save** (disabled until the choice or the switch changes). Below, the red line when there is a failure. A segmented control **Everyone** / **Executives only**. For a meeting only: a switch **Also apply to tasks created from this meeting** (off). Below, a consequence area of reserved height; a line appears only while something differs from what is saved and disappears if the person changes it back:
  - Task to Executives only (for Order T-shirts): "These members will be removed from this task: Jordan Lee." (or "No one will be removed.") "The removal is recorded in the task's history."
  - Task to Everyone: "Everyone in Demo Student Club will be able to read this task. People who were removed earlier are not put back."
  - Meeting to Executives only: "Members will no longer see this meeting at all."
  - Meeting to Everyone: "Everyone in Demo Student Club will be able to read this meeting."
  - With the switch on, one more line lists every task created from the meeting, Done ones included, and the effect: "These 4 tasks will also become Executives only: Book the venue, Order T-shirts, Confirm the AV rental, Send the follow-up email. Members removed from them: Jordan Lee." Going to Everyone: "These 4 tasks will also become Everyone: …". Without the switch: "Tasks from this meeting keep who can see them."
- **Actions.** Choose, tap **Save**. Save is the only confirmation. On success the sheet closes and the screen behind shows the new value.
- **States.** Saving: spinner on **Save**. Failure: the sheet stays open with the red line "Nothing was changed." under the navigation bar; **Save** can be tapped again.
- **Roles.** Executives only; members never reach it.

### SCR-10 Assign people (sheet)
- **Goal.** Let an executive put people on a task or take them off.
- **Rationale.** SM-09: assignments are the "person in charge" the proposal promises (slide 6).
- **Layout.** Navigation bar: Cancel, title **Assign people**, **Save**. Below: the red line when there is a failure; the task name; a search field only when the organization has more than 8 members (so it is not visible in the demo); two groups headed **Assigned** and **Others**, each alphabetical by first name. Each row: name; role label on the right; a checkmark for assignees. On an executives-only task, an ordinary member's row is disabled and shows a second line "Can't hold an executives-only task". Executives may assign themselves. A task that is Done can be assigned. Rows stay in place while editing and move between groups only after **Save**, so the list does not jump under the finger.
- **Actions.** Tap a row to toggle its checkmark. **Save** saves all changes at once and closes the sheet.
- **States.** Saving: spinner on **Save**. Failure: the sheet stays open with the red line "Couldn't save changes.".
- **Roles.** Executives only.

### SCR-11 Ask
- **Goal.** Get a trustworthy answer in everyday language, with where it came from.
- **Rationale.** SM-12 and SM-13; the memory bank offering (slide 6) and semantic search (slide 11). Showing sources and an honest "not enough information" is what makes the answers believable.
- **Layout.** Large title **Ask**; (Stretch) **Conversations** top left and **Start over** top right. A thread of question and answer cards, newest at the bottom, scrolling under the title; the thread is kept while the app is open and until Switch user. At the bottom, above the tab bar, the input bar: a text field "Ask about meetings and tasks" (typing stops at 1,000 characters) and **Ask** (disabled while the field is empty or an answer is Working); under it a gray line "Follow-up questions aren't remembered yet, so ask each question in full." (not shown in the Stretch build). When the keyboard is open the input bar sits directly above it and the tab bar stays behind the keyboard; a new answer scrolls into view; the thread keeps the last 20 questions. In the empty state, above the input bar: a centered line "Ask what was decided or who is doing what. Answers come from your meetings and tasks." and, under the heading **Try asking**, the two example questions as list rows (tapping a row fills the field).
- **Actions.** Type and tap **Ask**; the field clears and the keyboard closes. Tapping an example fills the field and does not send it. Tap a row under **Sources** on an answer: SCR-12.
- **States.** **Working:** the question appears with "Looking through your meetings and tasks…"; the field accepts text but **Ask** stays disabled. If the person leaves the tab the answer still arrives and is shown on return; after 2 minutes the card turns to the Error state. **Answered:** the answer text; (Stretch, SM-15) one Right now entry for every distinct permitted task used by the answer, with no separate display cap, for example "Right now: Book the venue is In progress, due Oct 23, Alex". Search determines which tasks are used; repeated evidence for one task produces one current entry. Show all entries, wrapping and scrolling as needed without truncating the collection; then **Sources** as rows, most relevant first, at most five. Each source row has two lines: "Book the venue · Oct 14" (the task name and the date it was recorded), then the start of the passage, "Alex will book the venue now that…". **Not enough information:** "The available records don't contain enough information to answer that." with no sources. **Error:** "Couldn't get an answer." with **Try again**, which sends the same question again and replaces the failed card's content.
- **Roles.** Answers draw only on what the person may see, with no sign that anything was left out.

### SCR-12 Source
- **Goal.** Show the written passage an answer relied on, and lead to the task.
- **Rationale.** SM-13: a cited source must be readable under the task's rules without opening a meeting the person may not see.
- **Layout.** Inline title **Source**; the task name as the first line of content; "Recorded Oct 14"; the passage in a card (the one or two sentences recorded about this task from a meeting; the demo passages are short; a longer passage shows six lines, then **Show more**, which expands the card in place); the button **Open task** (the main action, blue); a section **Where this came from** with one row: "Weekly exec meeting · Oct 14" (tappable with a chevron only if the person may see that meeting; otherwise "Update on Oct 14" in the primary label color with no chevron).
- **Actions.** **Open task** pushes SCR-07 onto the Ask tab's stack. A tappable origin row pushes SCR-04 on the same stack. Back returns here.
- **States.** If the source can no longer be opened, the app shows Not found (SCR-17).
- **Roles.** Origins follow rule 13.

### SCR-13 Organization
- **Goal.** One place for who you are, the people, the Zoom link and registering a meeting.
- **Rationale.** Keeps setup-like actions in one tab so the three working tabs stay about the value.
- **Layout.** Large title (organization name); line "Signed in as Alex Kim · Leader"; the "Zoom needs reconnecting" banner row when relevant. Rows: **People** (count of everyone; chevron); **Zoom connection** (status as value, with the orange warning symbol before it when it needs attention; chevron); **Register a meeting** (action row). (Stretch) **Leave Demo Student Club** (red; for the leader disabled, shown in gray, with "Transfer leadership first, in People"). A separated section **Demo only**: **Switch user**; **Zoom link state** (value on the right); **Next question fails** and **Next Process again fails** (switches); **Reset demo data**.
- **Actions.** Tap a row to open it. **Switch user** returns to SCR-01. **Reset demo data** asks "Restore the demo data?" with **Restore** and **Cancel**.
- **States.** Loading, error.
- **Roles.** Everyone sees all rows. The banner and the Zoom connection row show the same problem on purpose: the banner is a prompt, the row is the place to fix it.

### SCR-14 People
- **Goal.** See who is in the organization and what role each has.
- **Rationale.** SM-09: roles are the basis of visibility (deck slide 4, "Transferring executive-level organization").
- **Layout.** Inline title **People**; a list with section headers **Leader**, **Executives**, **Members**, each ordered by name. Each row: name and, for the person's own row, "(You)" (which never opens anything); on tappable rows the blue action text **Manage** on the right; the whole row is tappable.
- **Actions.** Tap a row with **Manage** to open SCR-15. Rows without **Manage** do nothing:

| Viewer | Rows with Manage (baseline) | Rows with Manage (Stretch) |
| --- | --- | --- |
| Leader | Every other person | Every other person |
| Executive, not the leader | None | Ordinary members |
| Member | None | None |

- **States.** Loading, error.
- **Roles.** Members see the list read-only.

### SCR-15 Person (sheet)
- **Goal.** Change a person's role or remove them.
- **Rationale.** SM-09 (executive list) and SM-16 (Stretch).
- **Layout.** For the leader viewing another person: navigation bar with Cancel, the person's name, **Save** (disabled until something changes); the red line when there is a failure; a segmented control **Role** (**Member** / **Executive**); a consequence line that appears after a change: to Executive: "Jordan Lee will see executives-only meetings and tasks and can change who sees what."; to Member: "Jordan Lee will lose access to executives-only meetings and tasks and will be removed from executives-only tasks."; (Stretch) below, the red action rows **Transfer leadership** (any member or executive) and **Remove from organization** (ordinary members only; for an executive it is shown disabled, with the reason "Set the role to Member and save first."). The red rows act at once and drop any unsaved role change. For a non-leader executive viewing an ordinary member (Stretch): the navigation bar has **Done** instead of Cancel and Save, and the sheet shows only the person's name, role and the red row **Remove from organization**.
- **Actions.** **Save** applies the role. **Transfer leadership** opens an alert, title "Transfer leadership to Jordan Lee?", message "Jordan becomes the leader and an executive, and you stay an executive. Only the new leader can hand it back.", buttons **Transfer** and **Cancel**. **Remove from organization** opens an alert, title "Remove Jordan Lee?", message "Jordan loses access to Demo Student Club and is removed from its tasks.", buttons **Remove** and **Cancel**.
- **States.** Saving: spinner on **Save**. Failure: the sheet stays open with the red line "Nothing was changed.". After a leadership transfer the sheet closes and the People list shows the new leader under **Leader** and the former leader (the viewer) under **Executives**.
- **Roles.** Leader and (Stretch) executives only.

### SCR-16 Zoom connection
- **Goal.** Know whether meetings can be received and fix it if not.
- **Rationale.** SM-01: the pipeline depends on this link, and failure must be visible (SM-07).
- **Layout.** Inline title **Zoom connection**; a status line (**Connected as** name / **Needs reconnecting** / **Not connected**); the sentence "Meetings are received through your Zoom account. If it isn't connected, new transcripts won't arrive."; **Connect Zoom** when not connected; **Reconnect Zoom** when it needs reconnecting, and as a secondary action row when connected (it asks Zoom to confirm the link again; it does not disconnect); footnote: "Each meeting uses the Zoom link of the person who registered it. This is your link."
- **Actions.** Tap the button: the Zoom sign-in sheet opens (SCR-20 in the demo).
- **States.** Waiting for Zoom: the button is replaced by a spinner. Cancelled: red line "Zoom was not connected." ("Zoom was not reconnected." when it needed reconnecting) with **Dismiss**; failed: "Zoom did not confirm."; the status is unchanged. Success: the status line shows **Connected as**, plus "Meetings that were waiting on this will be tried again." only if some were; the screen stays open, and Back returns to where the person came from (when it was pushed inside the Register sheet, it returns to the form by itself).
- **Roles.** Each person manages only their own connection.

### SCR-17 Not found
- **Goal.** Show the same screen for something that is gone and something the person may not see.
- **Rationale.** SM-06 requires access to be denied without substituting another record; the hidden-means-absent rule (section 3, rule 13) makes the words give nothing away.
- **Layout.** A pushed screen shown in place of the one the person tried to open (that screen is not left on the stack), with the system Back button; symbol "questionmark.circle"; title **Not found**; "This item isn't available."
- **Actions.** Back (system) returns to the screen before it, refreshed. If the item becomes unavailable while a sheet is open, the sheet shows its failure line instead ("Nothing was changed." or "Couldn't save changes.").
- **States.** None.
- **Roles.** All.

### SCR-18 Connect Zoom (gate)
- **Goal.** Make connecting Zoom the one required step before the app can be used.
- **Rationale.** SM-01: an account is active only after Zoom consent, and sign-in alone does not count. Zoom is the data source, so this step is part of the value.
- **Layout.** A root screen with an inline title **Connect Zoom**; the sentence "Ingenious Meetings reads your Zoom meeting transcripts. Connect your Zoom account to continue."; **Connect Zoom** (the only blue button); a blue action row **Back to demo users** (demo only).
- **Actions.** Tap **Connect Zoom**: the Zoom sign-in sheet opens (SCR-20). **Allow**: the Meetings tab opens. **Back to demo users**: SCR-01.
- **States.** Waiting for Zoom: spinner in place of the button. Cancelled or failed: red line "Zoom was not connected." under the navigation bar with **Dismiss**, button remains. If the link drops later in a session the gate does not return; the banner is used.
- **Roles.** Everyone whose Zoom is Not connected.

### SCR-19 Conversations (Stretch, sheet)
- **Goal.** Return to a saved conversation.
- **Rationale.** SM-14: follow-ups only make sense with history.
- **Layout.** Navigation bar: **Done** (top right), title **Conversations**. List newest first: the first question and the date. Swipe a row to **Delete**.
- **Actions.** Tap a row: the current thread is saved, that conversation replaces it in Ask, and the sheet closes. A thread is saved when it is replaced, started over, or the person switches user.
- **States.** Empty: "No saved conversations."
- **Roles.** A person sees only their own conversations.

### SCR-20 Zoom sign-in (demo stand-in, sheet)
- **Goal.** Let a tester complete or refuse the Zoom connection without a real Zoom account.
- **Rationale.** The real step is a Zoom web page outside the app; this sheet makes both outcomes testable.
- **Layout.** Navigation bar title **Zoom**; the sentence "Ingenious Meetings wants to read your meeting transcripts."; two buttons **Allow** (blue) and **Cancel** (gray) in the body, because it stands in for a web page. When it is started from the Register sheet it opens over that sheet.
- **Actions.** **Allow**: the sheet closes and the connection is confirmed. **Cancel**: the sheet closes and the cancelled path shows.
- **States.** None.
- **Roles.** Everyone.

---

## 9. Traceability: StoryMap card to screens

| Card | Screens |
| --- | --- |
| SM-01 | SCR-18, SCR-20, SCR-16, SCR-13, banners on SCR-02 and SCR-13 |
| SM-02 | SCR-03, SCR-02 |
| SM-03, SM-04 | SCR-02 (badge), SCR-04, SCR-05 |
| SM-05 | SCR-04, SCR-05, SCR-06, SCR-07 |
| SM-06 | Every list and detail screen (section 3, rules 12 and 13), SCR-17 |
| SM-07 | SCR-02 (badge), SCR-04, SCR-05, SCR-16 |
| SM-08 | SCR-04 (tags), SCR-05 (tasks found), SCR-07 (Where this came from) |
| SM-09 | SCR-07, SCR-09, SCR-10, SCR-14, SCR-15 |
| SM-10 | SCR-06 (For you), SCR-07, SCR-08 |
| SM-11, SM-12 | SCR-11 (no screen of their own) |
| SM-13 | SCR-11, SCR-12 |
| SM-14 (Stretch) | SCR-11 (Conversations, Start over), SCR-19 |
| SM-15 (Stretch) | SCR-11 ("Right now" lines) |
| SM-16 (Stretch) | SCR-15, SCR-13 (Leave) |

---

## 10. Assumptions to check

1. One organization is active at a time; creating and choosing organizations are not designed, so the founder-becomes-leader rule and cross-organization separation are not visible in this prototype.
2. No real Zoom meeting is needed to test; everything runs on the prepared data in section 5.
3. The real Zoom sign-in is a web page outside the app; the demo uses the stand-in sheet SCR-20.
4. Notifications are limited to the two tab badges; there are no push notifications.
5. The text recorded about a task is visible to anyone who may see the task, even when it came from an executives-only meeting (rule 13). The team should confirm this is the intended privacy policy. The line "Update on Oct 14" tells a member only that the task changed that day, not that a hidden meeting exists.
6. Whether a task is completed is known only from what later meetings say; a person cannot mark a task Done.
7. Confirmed October 13, 2026: registrations default to **Everyone**, with audience chosen during registration. Executives may retain the default or choose Executives only; members register Everyone.
