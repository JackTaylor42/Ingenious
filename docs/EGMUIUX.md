# EGMUIUX — Ingenious Meetings UI/UX Submission

**Team:** Ingenious · **Prepared:** October 13, 2026 · **App:** Ingenious Meetings · **Platform:** iPhone portrait

This file consolidates the full final E-DA, E-DB and E-TA, the review audit, eight chronological one-page summaries, the full feature flow map, standalone mockup access and the usability-test script. The research is planned; no participant results or release acceptance are claimed.

**Figma mockups:** [Editable design file](https://www.figma.com/design/lZgId19xmFJ3PXgLBLcVNG) · [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=2-2&starting-point-node-id=2%3A2&scaling=scale-down&hide-ui=1). The original screen catalog contains 265 separate frames with editable text and vector layers; a separate usability-workflow page adds 67 task-specific mockup states. Its design and direct presentation links are viewable without sign-in, including by **eecsreactive@umich.edu**; no email-specific invitation was created. Figma uses Inter as a fallback for unavailable SF Pro, preserving sizes, weights and enlargement. These are presentation mockups; timing, saving, validation, permission transitions and VoiceOver trials require the interactive build specified by E-TA.

**Contents**

1. [Full final Exhibits E-DA, E-DB and E-TA](#1-full-final-exhibits)
2. [Review audit — at most two printed pages](#2-review-audit)
3. [Eight one-page summaries in development order](#3-one-page-summaries-in-interleaved-development-order)
4. [UI/UX Flow Map](#4-uiux-flow-map)
5. [Individual screen mockups and presentation protocol](#5-individual-ui-screen-mockups)
6. [Usability Test Script](#6-usability-test-script)
7. [Usability Test Pilot Run Video](#7-usability-test-pilot-run-video)

**Pagination convention for export.** Use US Letter portrait, 0.65-inch margins, Arial 9-point audit/11-point summary text, with 1.15/1.2 line spacing respectively. Keep the audit within two pages and place each summary on its own page in the exported document. Plain Markdown has no fixed pagination; the page limits apply to the audit and summaries, not the full exhibits or test bank.

## 1. Full final exhibits

The following are complete source snapshots, including every E-TA primary case and variant. Subsequent sections extract and organize them for submission and moderation. The E-DB catalog names each state; Section 5 supplies the individual digital views.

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

# Exhibit E-DB: Screen Mockups for Usability Testing (index)

**Source:** E-DA version 11, including confirmed audience and all-entry display policies. **Files:** 265 SVG files in `docs/ux/screens/svg/`, one per screen state, iPhone portrait 390 by 844 points; PNG previews of every file are in `docs/ux/screens/png/`; everything is produced by `docs/ux/screens/gen_screens.py`.

**Figma mockups:** [Editable design file](https://www.figma.com/design/lZgId19xmFJ3PXgLBLcVNG) · [Single-screen presentation](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=2-2&starting-point-node-id=2%3A2&scaling=scale-down&hide-ui=1). All 265 states are separate 390×844 frames with 4,832 editable text layers and vector shapes; no complete-screen raster images are used in Figma. Inter is the Figma font fallback because SF Pro is unavailable to its renderer; the defined sizes, weights, 1.5× enlargement and system-keyboard exclusion are preserved. The app specification still calls for the iOS system font. The design and direct presentation links are viewable without sign-in, including by eecsreactive@umich.edu; no individual email invitation was added. Use the presentation links below for participants, never the multi-screen editor canvas.

**Policy update, October 13, 2026:** E-DA version 11 confirms task audience inheritance, Everyone as the registration default with audience chosen during registration, shared processing reports and registrant-only diagnostics. Non-registrant Problem/recovery/report images omit processing error reasons and diagnostic Not applied entries; permitted outcomes and recovery controls remain visible. Separate General-meeting report states show registrant and non-registrant access. The enrichment display decision is confirmed: show one Right now entry for every distinct task used by the answer. The three-, four- and five-task examples illustrate search outcomes, not defaults or display limits.

**Conventions.** Each file is a standalone, minimal, low-fidelity screen with no arrows, callouts or annotations. Tab roots use a large title; pushed screens use a short inline title that names the kind of screen ("Meeting", "Task", "Source", "History", "People", "Processing details", "Zoom connection") with the item's full name as the first line of content, and a short Back label naming the screen or tab it came from (it falls back to "Back" when the full label would crowd the centered title). Sheets show a grabber, Cancel at top left and the confirming action at top right (plain secondary-label text when disabled) over a dimmed strip of the screen behind; the Register form is an inset grouped form with the label at the left of each row. Blue is used only on tappable things, red only for problems, overdue and destructive actions (plus the Meetings tab badge, which counts Problem meetings), and orange only for the banner fill and the warning symbol. The Tasks tab badge is dark gray because E-DA allows red only for those three meanings; switches are green when on (system color). Empty, error and Not found states share one pattern: a centered symbol, one sentence and, where it helps, one blue button. Rows that push show a right chevron; rows that expand in place show a down chevron that turns up when open. Symbols are simple line stand-ins for the SF Symbols named in E-DA rule 14; in SCR-05, "Not applied" and the zero-count "Tasks found" row use a neutral gray circle with a dash as a stand-in, because E-DA names symbols only for good, failed and waiting rows, and "Registered by" has no symbol. Rows are at least 60 points tall and every app-owned tappable control is at least 44 by 44 points (toggle switches are drawn 72 by 44 points; segmented controls are drawn 44 points tall; the Ask button is a 64 by 44 pill at the default text size and grows with its label). The system keyboard retains its standard layout and is outside this sizing requirement; text wraps instead of truncating, and tag text is in the primary label color. A full-width pink line under the navigation bar is the failure line with its Dismiss button; a disabled button keeps secondary-label text with a thin outline. A screen that is longer than the phone is drawn in full and the viewport clips it at the tab bar; a thin scroll indicator sits at the right edge and a second file with the suffix `-scrolled` shows the same screen scrolled to its end, with content running up under a navigation bar that is a 92 percent white fill with a hairline. Ask threads are shown scrolled so the newest card is visible. The four core screen families (Tasks, a Ready meeting, a task and an answered question), plus registration/error forms and transfer alerts, are also drawn with all app text consistently enlarged to 1.5 times its default size, including navigation titles, tab labels, input text and button labels; the system status bar and keyboard retain their standard sizes. Rows and input fields grow and wrap to fit the enlarged text. Dates show month and day only, "today" is Oct 16, and meetings whose time E-DA does not give are shown at 6:00 PM, the General meeting's time. States marked Stretch are not part of the baseline build. Interactions are not described here; E-DA does that.
| File | Screen | State or role | E-DA section | Figma presentation |
| --- | --- | --- | --- | --- |
| `SCR-01-welcome.svg` | SCR-01 | Welcome, starting roles | §8 SCR-01; §5.1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-134&starting-point-node-id=5%3A134&scaling=scale-down&hide-ui=1) |
| `SCR-01-welcome-jordan-executive.svg` | SCR-01 | Welcome after the leader made Jordan Lee an executive (current roles shown) | §8 SCR-01; §5.1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-292&starting-point-node-id=5%3A292&scaling=scale-down&hide-ui=1) |
| `SCR-02-committee-review-occurrences.svg` | SCR-02 | Two recurring occurrences, one series, distinct dated rows | §8 SCR-02; §E-TA T-109/110 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-615&starting-point-node-id=11%3A615&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-empty.svg` | SCR-02 | Empty: no meetings yet (symbol, sentence, blue button) | §8 SCR-02 States; §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-780&starting-point-node-id=5%3A780&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-error.svg` | SCR-02 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-835&starting-point-node-id=5%3A835&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-executive.svg` | SCR-02 | Executive (Alex or Sam), starting data, Meetings badge 2, no banner | §8 SCR-02; §3 rules 14, 16; §5.2, 5.3 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=2-2&starting-point-node-id=2%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-executive-banner.svg` | SCR-02 | Executive, with the "Zoom needs reconnecting" banner row | §8 SCR-02; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-330&starting-point-node-id=5%3A330&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-executive-fundraiser-ready.svg` | SCR-02 | Executive, after Fundraiser planning became Ready (badge still 2) | §5.3 Meeting status; §8 SCR-02 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-172&starting-point-node-id=5%3A172&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-executive-just-registered.svg` | SCR-02 | Executive, after registering 987 654 321: Waiting for transcript, at its date position | §7 Flow 2; §8 SCR-02; §5.3 Registering | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2&starting-point-node-id=5%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-executive-refreshing.svg` | SCR-02 | Executive, pull to refresh: the list pulled down a little with the system spinner above the first row | §3 rule 9 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-951&starting-point-node-id=5%3A951&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-loading.svg` | SCR-02 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-890&starting-point-node-id=5%3A890&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-member.svg` | SCR-02 | Member (Jordan), starting data, Meetings badge 1, no executives-only meeting, no banner | §8 SCR-02; §3 rule 13; §5.3 Badges | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-462&starting-point-node-id=5%3A462&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-member-banner.svg` | SCR-02 | Member, with the banner row | §8 SCR-02; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-565&starting-point-node-id=5%3A565&scaling=scale-down&hide-ui=1) |
| `SCR-02-list-member-no-badge.svg` | SCR-02 | Member (Jordan) after Volunteer social became Ready: no Meetings badge; Tasks badge 1 | §3 rule 16; §5.3 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-678&starting-point-node-id=5%3A678&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-club-review.svg` | SCR-03 | Prepared registration title Club review, Everyone selected | §8 SCR-03; §E-TA T-010/084 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1356&starting-point-node-id=11%3A1356&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-discard.svg` | SCR-03 | Executive, unsaved changes: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1867&starting-point-node-id=5%3A1867&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-already-registered.svg` | SCR-03 | Member, error under the number field: already registered | §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1734&starting-point-node-id=5%3A1734&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-connection.svg` | SCR-03 | Member, failure not about the number: red line under the navigation bar | §3 rule 10; §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1823&starting-point-node-id=5%3A1823&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-large-text.svg` | SCR-03 | Consistent 1.5× registration error form; system keyboard excluded | §3 rule 5; §E-TA V-24 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1450&starting-point-node-id=11%3A1450&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-not-host.svg` | SCR-03 | Member, error under the number field: not the host | §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1648&starting-point-node-id=5%3A1648&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-personal-number.svg` | SCR-03 | Executive, error under the number field: personal meeting number | §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1686&starting-point-node-id=5%3A1686&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-unknown.svg` | SCR-03 | Executive, error under the number field (hint hidden): unknown to Zoom | §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1601&starting-point-node-id=5%3A1601&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-error-zoom-not-connected.svg` | SCR-03 | Executive, error under the number field: Zoom isn't connected, with the Connect Zoom row (blue, chevron) | §8 SCR-03 States; §3 rule 3; §5.1 Zoom link state | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1772&starting-point-node-id=5%3A1772&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-after-zoom-connected.svg` | SCR-03 | Executive, back on the form after connecting Zoom inside the sheet: typed values and choice kept, error gone | §8 SCR-03 States; §8 SCR-16 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1554&starting-point-node-id=5%3A1554&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-empty.svg` | SCR-03 | Executive, empty form (gray placeholder "9 to 11 digits", Register disabled), Who can see it control shown | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1087&starting-point-node-id=5%3A1087&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-executives-only.svg` | SCR-03 | Executive, Executives only chosen (no extra line) | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1409&starting-point-node-id=5%3A1409&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-filled.svg` | SCR-03 | Executive, number and title filled (Register enabled) | §8 SCR-03; §5.3 Registering | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1362&starting-point-node-id=5%3A1362&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-registering.svg` | SCR-03 | Executive, registering: spinner in place of Register, fields locked | §8 SCR-03 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1495&starting-point-node-id=5%3A1495&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-title-keyboard.svg` | SCR-03 | Executive, typing the title: text keyboard open, Register enabled | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1251&starting-point-node-id=5%3A1251&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-executive-typing.svg` | SCR-03 | Executive, typing the number: number pad open with the Done bar above it, Register still disabled (7 digits) | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1176&starting-point-node-id=5%3A1176&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-fall-planning.svg` | SCR-03 | Prepared registration title Fall planning, Everyone selected | §8 SCR-03; §E-TA T-010/084 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1403&starting-point-node-id=11%3A1403&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-member-empty.svg` | SCR-03 | Member, empty form (Register disabled), plain visibility line, no control | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1134&starting-point-node-id=5%3A1134&scaling=scale-down&hide-ui=1) |
| `SCR-03-register-member-filled.svg` | SCR-03 | Member, number filled, title left empty (Register enabled) | §8 SCR-03 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1456&starting-point-node-id=5%3A1456&scaling=scale-down&hide-ui=1) |
| `SCR-04-committee-review-oct-14.svg` | SCR-04 | Recurring Committee review occurrence: Oct 14 | §8 SCR-02; §E-TA T-109/110 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-299&starting-point-node-id=11%3A299&scaling=scale-down&hide-ui=1) |
| `SCR-04-committee-review-oct-7.svg` | SCR-04 | Recurring Committee review occurrence: Oct 7 | §8 SCR-02; §E-TA T-109/110 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-215&starting-point-node-id=11%3A215&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-error.svg` | SCR-04 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4238&starting-point-node-id=5%3A4238&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-loading.svg` | SCR-04 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4176&starting-point-node-id=5%3A4176&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-lostzoom-executive.svg` | SCR-04 | Problem (Zoom access lost), executive who did not register it: Process again disabled with reason | §3 rule 17; §3 rule 12 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3953&starting-point-node-id=5%3A3953&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-lostzoom-member.svg` | SCR-04 | Problem (Zoom access lost), non-registrant member: generic status and registrant action guidance | §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4029&starting-point-node-id=5%3A4029&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-lostzoom-registrant.svg` | SCR-04 | Problem (Zoom access lost), registrant (Jordan, a member): Reconnect Zoom row (blue, chevron), no Process again | §3 rules 3, 17; §7 Flow 4 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3881&starting-point-node-id=5%3A3881&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-nozoom-executive.svg` | SCR-04 | Problem (no transcript), executive who did not register it (Sam): Process again (Same permitted recovery action; processing error reasons are omitted for non-registrants) | §3 rule 17; §7 Flow 4 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3651&starting-point-node-id=5%3A3651&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-nozoom-member.svg` | SCR-04 | Problem (no transcript), non-registrant member: generic status only, no diagnostic or action | §3 rule 17; §3 rule 12 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3726&starting-point-node-id=5%3A3726&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-nozoom-processing-again.svg` | SCR-04 | Problem (no transcript), executive: Process again tapped, spinner on the button | §8 SCR-04 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3792&starting-point-node-id=5%3A3792&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-nozoom-registrant.svg` | SCR-04 | Problem (no transcript), registrant (Alex): Process again | §3 rule 17; §7 Flow 4; §8 SCR-04 Problem | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3574&starting-point-node-id=5%3A3574&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-problem-start-error.svg` | SCR-04 | Problem, executive: Process again could not be started, red line with Dismiss | §8 SCR-04 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4095&starting-point-node-id=5%3A4095&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-processing-alumni-executive.svg` | SCR-04 | Processing, Alumni mixer after Process again, executive | §5.3 Meeting status; §8 SCR-04 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3412&starting-point-node-id=5%3A3412&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-processing-executive.svg` | SCR-04 | Processing, Fundraiser planning, executive | §8 SCR-04 Processing | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3250&starting-point-node-id=5%3A3250&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-processing-member.svg` | SCR-04 | Processing, member | §8 SCR-04 Processing | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3334&starting-point-node-id=5%3A3334&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-processing-volunteer-member.svg` | SCR-04 | Processing, Volunteer social after Zoom was reconnected, member (Jordan) | §5.3 Meeting status; §8 SCR-04 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3496&starting-point-node-id=5%3A3496&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-alumni-executive.svg` | SCR-04 | Ready, Alumni mixer after Process again succeeded, executive | §5.3 Meeting status; §8 SCR-04 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2858&starting-point-node-id=5%3A2858&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-fundraiser-executive.svg` | SCR-04 | Ready, Fundraiser planning after it finished processing, executive | §5.3 Meeting status; §8 SCR-04 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2763&starting-point-node-id=5%3A2763&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-executive.svg` | SCR-04 | Ready, General meeting, executive: four tasks tagged New, summary, Processing details, Executive controls | §8 SCR-04 Ready; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-1919&starting-point-node-id=5%3A1919&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-executive-large-text.svg` | SCR-04 | Ready, General meeting, executive, at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-04 Ready | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4782&starting-point-node-id=5%3A4782&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-executive-large-text-scrolled.svg` | SCR-04 | Ready, General meeting, executive, at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-04 Ready | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-233&starting-point-node-id=7%3A233&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-executive-scrolled.svg` | SCR-04 | Ready, General meeting, executive: four tasks tagged New, summary, Processing details, Executive controls, scrolled to the end of the screen | §8 SCR-04 Ready; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2058&starting-point-node-id=5%3A2058&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-member.svg` | SCR-04 | Ready, General meeting, member: no Executive controls | §8 SCR-04 Roles; §3 rule 12 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2177&starting-point-node-id=5%3A2177&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-member-no-tasks.svg` | SCR-04 | Ready, General meeting, member, after its tasks became Executives only: "No tasks to show for this meeting." | §8 SCR-04 Ready; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2436&starting-point-node-id=5%3A2436&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-general-member-scrolled.svg` | SCR-04 | Ready, General meeting, member: no Executive controls, scrolled to the end of the screen | §8 SCR-04 Roles; §3 rule 12 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2310&starting-point-node-id=5%3A2310&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-volunteer-member.svg` | SCR-04 | Ready, Volunteer social after Zoom was reconnected, member (Jordan); empty Decisions and People lists are not drawn | §5.3 Meeting status; §8 SCR-04 Ready | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2953&starting-point-node-id=5%3A2953&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive.svg` | SCR-04 | Ready, Weekly exec meeting (Executives only tag after the date), executive: Updated task with "Changed" line, New task | §8 SCR-04 Layout, Ready; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2519&starting-point-node-id=5%3A2519&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive-from-source.svg` | SCR-04 | Weekly exec meeting pushed from a Source origin row: Ask tab selected, Back label "Source" | §3 rule 2; §8 SCR-12 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4538&starting-point-node-id=5%3A4538&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive-from-source-scrolled.svg` | SCR-04 | Weekly exec meeting pushed from a Source origin row: Ask tab selected, Back label "Source", scrolled to the end of the screen | §3 rule 2; §8 SCR-12 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4659&starting-point-node-id=5%3A4659&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive-from-task.svg` | SCR-04 | Weekly exec meeting pushed from a task's "Where this came from": Tasks tab selected, Back label "Task" | §3 rule 2; §8 SCR-07 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4294&starting-point-node-id=5%3A4294&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive-from-task-scrolled.svg` | SCR-04 | Weekly exec meeting pushed from a task's "Where this came from": Tasks tab selected, Back label "Task", scrolled to the end of the screen | §3 rule 2; §8 SCR-07 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-4415&starting-point-node-id=5%3A4415&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-ready-weekly-executive-scrolled.svg` | SCR-04 | Ready, Weekly exec meeting (Executives only tag after the date), executive: Updated task with "Changed" line, New task, scrolled to the end of the screen | §8 SCR-04 Layout, Ready; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-2640&starting-point-node-id=5%3A2640&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-waiting-executive.svg` | SCR-04 | Waiting for transcript, Open house planning, executive | §8 SCR-04 Waiting | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3034&starting-point-node-id=5%3A3034&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-waiting-just-registered.svg` | SCR-04 | Waiting for transcript, the meeting just registered (Ingenious planning session), executive | §7 Flow 2; §8 SCR-04 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3176&starting-point-node-id=5%3A3176&scaling=scale-down&hide-ui=1) |
| `SCR-04-detail-waiting-member.svg` | SCR-04 | Waiting for transcript, member (no Executive controls) | §8 SCR-04 Waiting | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=5-3108&starting-point-node-id=5%3A3108&scaling=scale-down&hide-ui=1) |
| `SCR-04-planning-update-no-tasks-executive.svg` | SCR-04 | Genuinely task-free Ready meeting, executive | §8 SCR-04; §E-TA T-111 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-383&starting-point-node-id=11%3A383&scaling=scale-down&hide-ui=1) |
| `SCR-04-planning-update-no-tasks-member.svg` | SCR-04 | Genuinely task-free Ready meeting, member | §8 SCR-04; §E-TA T-111 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-464&starting-point-node-id=11%3A464&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-error.svg` | SCR-05 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1258&starting-point-node-id=7%3A1258&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-loading.svg` | SCR-05 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1085&starting-point-node-id=7%3A1085&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-lostzoom-executive.svg` | SCR-05 | Failed meeting (Zoom access lost), executive who did not register it: Process again disabled with reason | §8 SCR-05; §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-840&starting-point-node-id=7%3A840&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-lostzoom-member.svg` | SCR-05 | Failed meeting (Zoom access lost), non-registrant member: generic status and registrant action guidance | §8 SCR-05 Roles; §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1007&starting-point-node-id=7%3A1007&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-lostzoom-registrant.svg` | SCR-05 | Failed meeting (Zoom access lost), registrant (Jordan): single Reconnect Zoom row (blue, chevron) below the rows | §8 SCR-05; §3 rules 3, 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-756&starting-point-node-id=7%3A756&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-nozoom-executive.svg` | SCR-05 | Failed meeting (no transcript), executive who did not register it (Sam): Process again below the rows (Same permitted recovery action; processing error reasons are omitted for non-registrants) | §8 SCR-05; §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-505&starting-point-node-id=7%3A505&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-nozoom-member.svg` | SCR-05 | Failed meeting (no transcript), non-registrant member: generic status only, no diagnostic or action | §8 SCR-05 Roles; §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-585&starting-point-node-id=7%3A585&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-nozoom-processing-again.svg` | SCR-05 | Failed meeting, Process again tapped: spinner on the button | §8 SCR-05 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-662&starting-point-node-id=7%3A662&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-nozoom-registrant.svg` | SCR-05 | Failed meeting (no transcript), registrant: red triangle on the failed row, neutral dash symbol on the zero-count row, Process again below the rows | §8 SCR-05; §3 rule 17 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-423&starting-point-node-id=7%3A423&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-problem-start-error.svg` | SCR-05 | Failed meeting, Process again could not be started: red line with Dismiss | §8 SCR-05 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-921&starting-point-node-id=7%3A921&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-processing.svg` | SCR-05 | Processing: transcript stored, summary in progress | §8 SCR-05 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2&starting-point-node-id=7%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-ready-general.svg` | SCR-05 | Ready meeting (General meeting): every row starts with its symbol; 4 created 0 changed, items left out, not applied | §8 SCR-05; §5.2 Processing report | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-329&starting-point-node-id=7%3A329&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-ready-general-member-restricted.svg` | SCR-05 | Ready meeting (General meeting), member, after its tasks became Executives only: 0 created, 0 changed and no Not applied row (Reachable by turning the switch on in SCR-09; the left-out row stays because it is not about a task) | §8 SCR-05 Layout; §3 rule 13; §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1314&starting-point-node-id=7%3A1314&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-ready-general-nonregistrant.svg` | SCR-05 | Sam or Jordan: shared General report, 4 created, 2 left out, no diagnostic Not applied row | §8 SCR-05 Roles; §E-TA V-29 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-2&starting-point-node-id=11%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-ready-weekly-executive.svg` | SCR-05 | Ready meeting (Weekly exec meeting), executive: 1 created, 1 changed; no left-out rows | §8 SCR-05; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-80&starting-point-node-id=7%3A80&scaling=scale-down&hide-ui=1) |
| `SCR-05-details-waiting.svg` | SCR-05 | Waiting for transcript: clock symbols on the waiting rows | §8 SCR-05 Reasons | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-156&starting-point-node-id=7%3A156&scaling=scale-down&hide-ui=1) |
| `SCR-05-planning-update-no-tasks.svg` | SCR-05 | Genuine zero-output report: no omissions, no processing errors | §8 SCR-05; §E-TA T-111 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-539&starting-point-node-id=11%3A539&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-empty.svg` | SCR-06 | Empty: All tasks, none at all | §8 SCR-06 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2002&starting-point-node-id=7%3A2002&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-executive.svg` | SCR-06 | All tasks, executive, Done collapsed (count 1, down chevron), overdue in red, Executives only tag | §8 SCR-06; §3 rules 3, 14 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1147&starting-point-node-id=7%3A1147&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-executive-done-expanded.svg` | SCR-06 | All tasks, executive, Done expanded (chevron turned up) | §8 SCR-06 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1399&starting-point-node-id=7%3A1399&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-executive-for-you.svg` | SCR-06 | All tasks, executive (Sam) after Prepare the sponsor pitch appeared: row tagged For you | §3 rule 16; §5.3 Badges | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1876&starting-point-node-id=7%3A1876&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-executive-large-text.svg` | SCR-06 | All tasks, executive, at an accessibility text size (about 1.5 times larger): rows grow and wrap | §3 rules 5, 15; §8 SCR-06 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2363&starting-point-node-id=7%3A2363&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-executive-large-text-scrolled.svg` | SCR-06 | All tasks, executive, at an accessibility text size (about 1.5 times larger): rows grow and wrap, scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-06 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2475&starting-point-node-id=7%3A2475&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-member.svg` | SCR-06 | All tasks, member (no executives-only task) | §8 SCR-06 Roles | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1610&starting-point-node-id=7%3A1610&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-member-for-you.svg` | SCR-06 | All tasks, member (Jordan) after Recruit volunteers appeared: row tagged For you (tab badge already cleared) | §3 rule 16; §5.3 Badges | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1771&starting-point-node-id=7%3A1771&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-all-none-open.svg` | SCR-06 | All tasks, none open: "Nothing open." and the Done group | §8 SCR-06 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2058&starting-point-node-id=7%3A2058&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-error.svg` | SCR-06 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2305&starting-point-node-id=7%3A2305&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-loading.svg` | SCR-06 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2241&starting-point-node-id=7%3A2241&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-my-empty.svg` | SCR-06 | Empty: My tasks, none at all | §8 SCR-06 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2186&starting-point-node-id=7%3A2186&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-my-executive.svg` | SCR-06 | My tasks, executive (Alex); Done count 0 has no chevron | §8 SCR-06 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1521&starting-point-node-id=7%3A1521&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-my-member.svg` | SCR-06 | My tasks, member (Jordan) | §8 SCR-06 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-1702&starting-point-node-id=7%3A1702&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-my-member-volunteers.svg` | SCR-06 | F4 fixture: Jordan My tasks selected; only Recruit volunteers assigned; Open, due Oct 25, For you; Done 0 (Independent F4 fixture, not the baseline T-shirt assignment) | §8 SCR-06; §5.3 Badges | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=92-2&starting-point-node-id=92%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-06-tasks-my-none-open.svg` | SCR-06 | My tasks, none open: "Nothing open is assigned to you." and the Done group | §8 SCR-06 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2122&starting-point-node-id=7%3A2122&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-av-overdue-executive.svg` | SCR-07 | Confirm the AV rental (Open, overdue Oct 15 in red), executive, History · 1 entry | §8 SCR-07; §3 rule 14 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3219&starting-point-node-id=7%3A3219&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-av-overdue-executive-scrolled.svg` | SCR-07 | Confirm the AV rental (Open, overdue Oct 15 in red), executive, History · 1 entry, scrolled to the end of the screen | §8 SCR-07; §3 rule 14 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3316&starting-point-node-id=7%3A3316&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-email-done-member.svg` | SCR-07 | Send the follow-up email (Done, no to-dos), member, History · 1 entry | §8 SCR-07; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3415&starting-point-node-id=7%3A3415&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-error.svg` | SCR-07 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-5166&starting-point-node-id=7%3A5166&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-loading.svg` | SCR-07 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-5037&starting-point-node-id=7%3A5037&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-pitch-executive.svg` | SCR-07 | Prepare the sponsor pitch (scripted, from Fundraiser planning), executive (Sam) | §5.3 Meeting status; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3921&starting-point-node-id=7%3A3921&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-pitch-executive-scrolled.svg` | SCR-07 | Prepare the sponsor pitch (scripted, from Fundraiser planning), executive (Sam), scrolled to the end of the screen | §5.3 Meeting status; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4018&starting-point-node-id=7%3A4018&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-speaker-executive.svg` | SCR-07 | Book the alumni speaker (scripted, from Alumni mixer), executive (Sam) | §5.3 Meeting status; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4117&starting-point-node-id=7%3A4117&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-speaker-executive-scrolled.svg` | SCR-07 | Book the alumni speaker (scripted, from Alumni mixer), executive (Sam), scrolled to the end of the screen | §5.3 Meeting status; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4214&starting-point-node-id=7%3A4214&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-sponsor-executive.svg` | SCR-07 | Review sponsor contracts (Executives only tag after the name), executive, History · 1 entry | §8 SCR-07; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2999&starting-point-node-id=7%3A2999&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-sponsor-executive-scrolled.svg` | SCR-07 | Review sponsor contracts (Executives only tag after the name), executive, History · 1 entry, scrolled to the end of the screen | §8 SCR-07; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3108&starting-point-node-id=7%3A3108&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-tshirts-no-people-executive.svg` | SCR-07 | Order T-shirts after everyone was unassigned: "No one is assigned yet.", executive | §8 SCR-07; §8 SCR-10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3503&starting-point-node-id=7%3A3503&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-tshirts-no-people-executive-scrolled.svg` | SCR-07 | Order T-shirts after everyone was unassigned: "No one is assigned yet.", executive, scrolled to the end of the screen | §8 SCR-07; §8 SCR-10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3603&starting-point-node-id=7%3A3603&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-after-assign-executive.svg` | SCR-07 | Book the venue after Jordan Lee was assigned: two people, History · 3 entries, executive | §8 SCR-07; §8 SCR-08 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3705&starting-point-node-id=7%3A3705&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-after-assign-executive-scrolled.svg` | SCR-07 | Book the venue after Jordan Lee was assigned: two people, History · 3 entries, executive, scrolled to the end of the screen | §8 SCR-07; §8 SCR-08 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-3812&starting-point-node-id=7%3A3812&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive.svg` | SCR-07 | Book the venue (In progress), executive: Assign, both origins tappable, History · 2 entries, Executive controls | §8 SCR-07; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2589&starting-point-node-id=7%3A2589&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-from-meeting.svg` | SCR-07 | Book the venue pushed from a meeting: Meetings tab selected, Back label "Meeting" | §3 rule 2; §8 SCR-04 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4402&starting-point-node-id=7%3A4402&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-from-meeting-scrolled.svg` | SCR-07 | Book the venue pushed from a meeting: Meetings tab selected, Back label "Meeting", scrolled to the end of the screen | §3 rule 2; §8 SCR-04 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4508&starting-point-node-id=7%3A4508&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-from-source.svg` | SCR-07 | Book the venue pushed from a Source with Open task: Ask tab selected, Back label "Source" | §3 rule 2; §8 SCR-12 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4616&starting-point-node-id=7%3A4616&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-from-source-scrolled.svg` | SCR-07 | Book the venue pushed from a Source with Open task: Ask tab selected, Back label "Source", scrolled to the end of the screen | §3 rule 2; §8 SCR-12 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4722&starting-point-node-id=7%3A4722&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-large-text.svg` | SCR-07 | Book the venue, executive, at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4830&starting-point-node-id=7%3A4830&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-large-text-scrolled.svg` | SCR-07 | Book the venue, executive, at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4940&starting-point-node-id=7%3A4940&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-executive-scrolled.svg` | SCR-07 | Book the venue (In progress), executive: Assign, both origins tappable, History · 2 entries, Executive controls, scrolled to the end of the screen | §8 SCR-07; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2792&starting-point-node-id=7%3A2792&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-member.svg` | SCR-07 | Book the venue, member: no Assign, no Executive controls; hidden origin reads "Update on Oct 14" in the primary color | §8 SCR-07 Roles; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2695&starting-point-node-id=7%3A2695&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-venue-member-scrolled.svg` | SCR-07 | Book the venue, member: no Assign, no Executive controls; hidden origin reads "Update on Oct 14" in the primary color, scrolled to the end of the screen | §8 SCR-07 Roles; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-2900&starting-point-node-id=7%3A2900&scaling=scale-down&hide-ui=1) |
| `SCR-07-task-volunteers-member.svg` | SCR-07 | Recruit volunteers (scripted, from Volunteer social), member (Jordan) | §5.3 Meeting status; §8 SCR-07 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-4313&starting-point-node-id=7%3A4313&scaling=scale-down&hide-ui=1) |
| `SCR-07-venue-current-oct25.svg` | SCR-07 | Stretch fixture: current due Oct 25; older source says Oct 23 | §E-TA V-26 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-680&starting-point-node-id=11%3A680&scaling=scale-down&hide-ui=1) |
| `SCR-07-venue-current-oct25-scrolled.svg` | SCR-07 | Stretch fixture: current due Oct 25; older source says Oct 23, scrolled to the end of the screen | §E-TA V-26 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-791&starting-point-node-id=11%3A791&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-after-assignment.svg` | SCR-08 | Book the venue, executive, after an assignment change: new top entry "Changed by Alex Kim · Oct 16" | §8 SCR-08 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-242&starting-point-node-id=9%3A242&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-error.svg` | SCR-08 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-623&starting-point-node-id=9%3A623&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-executive.svg` | SCR-08 | Book the venue, executive: two entries collapsed (down chevrons), top entry tagged Current | §8 SCR-08; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-5099&starting-point-node-id=7%3A5099&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-executive-expanded.svg` | SCR-08 | Book the venue, executive: top entry expanded in place (chevron turned up) | §8 SCR-08 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-5222&starting-point-node-id=7%3A5222&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-loading.svg` | SCR-08 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-561&starting-point-node-id=9%3A561&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-member.svg` | SCR-08 | Book the venue, member: hidden source reads "Update on Oct 14" | §8 SCR-08 Roles; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=7-5301&starting-point-node-id=7%3A5301&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-av.svg` | SCR-08 | Confirm the AV rental, executive: one entry | §8 SCR-08 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-62&starting-point-node-id=9%3A62&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-email.svg` | SCR-08 | Send the follow-up email, member: one entry (created as Done) | §8 SCR-08 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2&starting-point-node-id=9%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-pitch.svg` | SCR-08 | Prepare the sponsor pitch, executive (Sam): one entry | §5.3 Meeting status; §8 SCR-08 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-315&starting-point-node-id=9%3A315&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-speaker.svg` | SCR-08 | Book the alumni speaker, executive (Sam): one entry | §5.3 Meeting status; §8 SCR-08 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-375&starting-point-node-id=9%3A375&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-sponsor.svg` | SCR-08 | Review sponsor contracts, executive: one entry | §8 SCR-08 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-122&starting-point-node-id=9%3A122&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-tshirts.svg` | SCR-08 | Order T-shirts, member: a task with one entry shows just its Created row | §8 SCR-08 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-182&starting-point-node-id=9%3A182&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-single-entry-volunteers.svg` | SCR-08 | Recruit volunteers, member (Jordan): one entry | §5.3 Meeting status; §8 SCR-08 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-435&starting-point-node-id=9%3A435&scaling=scale-down&hide-ui=1) |
| `SCR-08-history-tshirts-after-unassign.svg` | SCR-08 | Order T-shirts, executive, after Jordan Lee was unassigned or removed: two entries, newest is the assignment change (E-DA SCR-08 gives the "People: old → new" format; the new value reads "No one") | §8 SCR-08 Layout; §8 SCR-07 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-495&starting-point-node-id=9%3A495&scaling=scale-down&hide-ui=1) |
| `SCR-08-venue-current-oct25.svg` | SCR-08 | Stretch V-26: current Oct 25 deadline and dated change | §E-TA V-26 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-902&starting-point-node-id=11%3A902&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-discard.svg` | SCR-09 | Meeting, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1193&starting-point-node-id=9%3A1193&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-error.svg` | SCR-09 | Meeting, save failed: red line "Nothing was changed." with Dismiss, sheet stays open | §8 SCR-09 States; §3 rule 10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1298&starting-point-node-id=9%3A1298&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-general-to-everyone-switch-on.svg` | SCR-09 | General meeting saved as Executives only, changed to Everyone, switch on: the four tasks | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1149&starting-point-node-id=9%3A1149&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-general-to-executives-switch-off.svg` | SCR-09 | General meeting saved as Everyone, changed to Executives only, switch off | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-940&starting-point-node-id=9%3A940&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-general-to-executives-switch-on.svg` | SCR-09 | General meeting changed to Executives only, switch on (green): the four tasks and the member removed | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1020&starting-point-node-id=9%3A1020&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-saving.svg` | SCR-09 | Meeting, saving: spinner in place of Save | §8 SCR-09 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1242&starting-point-node-id=9%3A1242&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-unchanged.svg` | SCR-09 | Meeting (General meeting), saved as Everyone, switch off, nothing changed (no lines) | §8 SCR-09 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-981&starting-point-node-id=9%3A981&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-weekly-to-everyone-switch-off.svg` | SCR-09 | Weekly exec meeting saved as Executives only, changed to Everyone, switch off | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1064&starting-point-node-id=9%3A1064&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-meeting-weekly-to-everyone-switch-on.svg` | SCR-09 | Weekly exec meeting saved as Executives only, changed to Everyone, switch on: its one task | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1106&starting-point-node-id=9%3A1106&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-discard.svg` | SCR-09 | Task, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-900&starting-point-node-id=9%3A900&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-error.svg` | SCR-09 | Task, save failed: red line "Nothing was changed." with Dismiss, sheet stays open | §8 SCR-09 States; §3 rule 10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-861&starting-point-node-id=9%3A861&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-saving.svg` | SCR-09 | Task, saving: spinner in place of Save | §8 SCR-09 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-814&starting-point-node-id=9%3A814&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-to-everyone.svg` | SCR-09 | Task saved as Executives only, changed to Everyone | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-779&starting-point-node-id=9%3A779&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-to-executives.svg` | SCR-09 | Task changed to Executives only, one member removed: consequence lines, Save enabled | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-679&starting-point-node-id=9%3A679&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-to-executives-no-removal.svg` | SCR-09 | Task (Book the venue) changed to Executives only, no member on it: "No one will be removed." (The line about recording the removal in history is left out when no one is removed, because changing visibility alone records nothing (SCR-08)) | §8 SCR-09 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-746&starting-point-node-id=9%3A746&scaling=scale-down&hide-ui=1) |
| `SCR-09-visibility-task-unchanged.svg` | SCR-09 | Task (Order T-shirts), saved as Everyone, nothing changed (Save disabled, no lines) | §8 SCR-09 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-714&starting-point-node-id=9%3A714&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-discard.svg` | SCR-10 | Unsaved change: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1972&starting-point-node-id=9%3A1972&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-done-task.svg` | SCR-10 | A Done task can be assigned: every row enabled, Jordan ticked, Save enabled (E-DA only says a Done task can be assigned, so nothing is disabled) | §8 SCR-10 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1547&starting-point-node-id=9%3A1547&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-editing.svg` | SCR-10 | Editing: Jordan ticked but the row stays in Others until Save; Save enabled | §8 SCR-10 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1395&starting-point-node-id=9%3A1395&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-error.svg` | SCR-10 | Save failed: red line "Couldn't save changes." with Dismiss, sheet stays open | §8 SCR-10 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1781&starting-point-node-id=9%3A1781&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-executives-only-task.svg` | SCR-10 | Executives-only task: ordinary members disabled with "Can't hold an executives-only task" | §8 SCR-10 Layout; §3 rule 12 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1446&starting-point-node-id=9%3A1446&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-none-assigned.svg` | SCR-10 | Nobody assigned yet (all people under Others) | §8 SCR-10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1497&starting-point-node-id=9%3A1497&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-saving.svg` | SCR-10 | Saving: spinner in place of Save | §8 SCR-10 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1598&starting-point-node-id=9%3A1598&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-steady.svg` | SCR-10 | Book the venue: Alex assigned (Assigned group), others listed; Save disabled | §8 SCR-10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1346&starting-point-node-id=9%3A1346&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-ten-people-empty.svg` | SCR-10 | Ten-person assignment fixture, search available, Jordan Lee and Jordan Patel; empty | §8 SCR-10; §E-TA V-23 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1040&starting-point-node-id=11%3A1040&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-ten-people-empty-scrolled.svg` | SCR-10 | Ten-person assignment fixture, search available, Jordan Lee and Jordan Patel; empty, scrolled to the end of the screen | §8 SCR-10; §E-TA V-23 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1117&starting-point-node-id=11%3A1117&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-ten-people-selected.svg` | SCR-10 | Ten-person assignment fixture, search available, Jordan Lee and Jordan Patel; selected | §8 SCR-10; §E-TA V-23 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1196&starting-point-node-id=11%3A1196&scaling=scale-down&hide-ui=1) |
| `SCR-10-assign-ten-people-selected-scrolled.svg` | SCR-10 | Ten-person assignment fixture, search available, Jordan Lee and Jordan Patel; selected, scrolled to the end of the screen | §8 SCR-10; §E-TA V-23 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1275&starting-point-node-id=11%3A1275&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-decided.svg` | SCR-11 | Answered for a question containing "decid", one source (Book the venue · Oct 7) | §5.3 Ask | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2517&starting-point-node-id=9%3A2517&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-shirt.svg` | SCR-11 | Answered with one source (Order T-shirts) | §5.3 Ask | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2388&starting-point-node-id=9%3A2388&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-sponsor-executive.svg` | SCR-11 | Answered for an executive: sponsor contracts, one source | §5.3 Ask; §8 SCR-11 Roles | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2452&starting-point-node-id=9%3A2452&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-venue.svg` | SCR-11 | Answered with two sources ("Book the venue · Oct 14" and "· Oct 7", then the passage start) | §8 SCR-11 States; §5.3 Ask | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2158&starting-point-node-id=9%3A2158&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-venue-large-text.svg` | SCR-11 | Answered with two sources at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2228&starting-point-node-id=9%3A2228&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-answered-venue-large-text-scrolled.svg` | SCR-11 | Answered with two sources at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2307&starting-point-node-id=9%3A2307&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-empty.svg` | SCR-11 | Empty: centered line, "Try asking" heading with two example rows, input bar | §8 SCR-11 Layout; §5.3 Ask | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1661&starting-point-node-id=9%3A1661&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-error.svg` | SCR-11 | Error: "Couldn't get an answer." with Try again on the card | §8 SCR-11 States; §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2099&starting-point-node-id=9%3A2099&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-example-filled.svg` | SCR-11 | An example tapped: the field is filled, Ask enabled, nothing sent yet | §8 SCR-11 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1721&starting-point-node-id=9%3A1721&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-keyboard.svg` | SCR-11 | Keyboard open: input bar directly above the keyboard, tab bar behind it | §8 SCR-11 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-1836&starting-point-node-id=9%3A1836&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-not-enough-information.svg` | SCR-11 | Not enough information, no sources (example question about the budget) | §8 SCR-11 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2582&starting-point-node-id=9%3A2582&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-not-enough-information-sponsor-member.svg` | SCR-11 | Not enough information for a member asking about sponsor contracts (no sign anything was left out) | §5.3 Ask; §8 SCR-11 Roles; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2640&starting-point-node-id=9%3A2640&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-answered.svg` | SCR-11 | Stretch: Conversations and Start over, "Ask a follow-up", one Right now line, no gray follow-up note | §7 Flow 9; §8 SCR-11 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2774&starting-point-node-id=9%3A2774&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-right-now-five.svg` | SCR-11 | Stretch: all five current task entries displayed; no three-entry cap (Illustrative search result; one current entry per distinct task, not a task-count default) | §8 SCR-11 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3198&starting-point-node-id=9%3A3198&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-right-now-five-scrolled.svg` | SCR-11 | Stretch: all five current task entries displayed; no three-entry cap, scrolled to the end of the screen (Illustrative search result; one current entry per distinct task, not a task-count default) | §8 SCR-11 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3295&starting-point-node-id=9%3A3295&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-right-now-four.svg` | SCR-11 | Stretch: all four current task entries displayed; no three-entry cap (Illustrative search result; one current entry per distinct task, not a task-count default) | §8 SCR-11 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2935&starting-point-node-id=9%3A2935&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-right-now-four-scrolled.svg` | SCR-11 | Stretch: all four current task entries displayed; no three-entry cap, scrolled to the end of the screen (Illustrative search result; one current entry per distinct task, not a task-count default) | §8 SCR-11 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3106&starting-point-node-id=9%3A3106&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-right-now-three.svg` | SCR-11 | Stretch: an answer with three Right now lines (one per cited task, Footnote size) (Stretch only; the question and answer text are illustrative because the scripted answers cite one task) | §8 SCR-11 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3025&starting-point-node-id=9%3A3025&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-stretch-thread.svg` | SCR-11 | Stretch: follow-up thread, "Ask a follow-up" field, Start over and Conversations, no baseline footnote (older cards scrolled under the title) | §7 Flow 9; §8 SCR-11 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2846&starting-point-node-id=9%3A2846&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-thread.svg` | SCR-11 | Thread of two questions, newest at the bottom | §8 SCR-11 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2699&starting-point-node-id=9%3A2699&scaling=scale-down&hide-ui=1) |
| `SCR-11-ask-working.svg` | SCR-11 | Working: question with "Looking through your meetings and tasks…", Ask disabled | §8 SCR-11 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-2028&starting-point-node-id=9%3A2028&scaling=scale-down&hide-ui=1) |
| `SCR-11-right-now-current-oct25.svg` | SCR-11 | Stretch V-26: historical answer Oct 23 and current entry Oct 25 | §E-TA V-26 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-975&starting-point-node-id=11%3A975&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-error.svg` | SCR-12 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-226&starting-point-node-id=10%3A226&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-loading.svg` | SCR-12 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-282&starting-point-node-id=10%3A282&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-long-passage.svg` | SCR-12 | A longer passage: six lines, then Show more (The passage text is illustrative; the demo passages are short) | §8 SCR-12 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2&starting-point-node-id=10%3A2&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-sponsor-oct14-executive.svg` | SCR-12 | Source Review sponsor contracts, recorded Oct 14, executive | §5.2 Passages | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-73&starting-point-node-id=10%3A73&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-tshirts-oct7.svg` | SCR-12 | Source Order T-shirts, recorded Oct 7 | §5.2 Passages | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3589&starting-point-node-id=9%3A3589&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-venue-oct14-executive.svg` | SCR-12 | Source Book the venue, recorded Oct 14, executive: origin row tappable | §8 SCR-12; §5.2 Passages | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3394&starting-point-node-id=9%3A3394&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-venue-oct14-member.svg` | SCR-12 | Source Book the venue, recorded Oct 14, member: origin reads "Update on Oct 14", primary color, no chevron | §8 SCR-12 Roles; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3460&starting-point-node-id=9%3A3460&scaling=scale-down&hide-ui=1) |
| `SCR-12-source-venue-oct7.svg` | SCR-12 | Source Book the venue, recorded Oct 7: origin General meeting is visible to everyone | §8 SCR-12; §5.2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=9-3524&starting-point-node-id=9%3A3524&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-error.svg` | SCR-13 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1340&starting-point-node-id=10%3A1340&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-executive.svg` | SCR-13 | Executive, not the leader (Sam), no banner | §8 SCR-13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-446&starting-point-node-id=10%3A446&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-leader.svg` | SCR-13 | Leader (Alex), Zoom connected, no banner; Demo only section with switches (off) | §8 SCR-13; §5.1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-138&starting-point-node-id=10%3A138&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-leader-banner.svg` | SCR-13 | Leader with the banner and the Zoom connection row showing the orange warning symbol | §8 SCR-13; §3 rule 14 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-344&starting-point-node-id=10%3A344&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-loading.svg` | SCR-13 | Loading: centered spinner | §8 SCR-13 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1281&starting-point-node-id=10%3A1281&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-member.svg` | SCR-13 | Member (Jordan), no banner (all rows shown) | §8 SCR-13 Roles | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-728&starting-point-node-id=10%3A728&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-member-banner.svg` | SCR-13 | Member with the banner | §8 SCR-13; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-534&starting-point-node-id=10%3A534&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-not-connected.svg` | SCR-13 | Leader after Zoom link state was set to Not connected: row value Not connected with warning symbol, no banner | §5.1 Zoom link state; §8 SCR-13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-636&starting-point-node-id=10%3A636&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-registered-line.svg` | SCR-13 | Leader after registering a meeting from this tab: plain, non-tappable line "Registered. It is in your Meetings list." at the top (no symbol, no divider) | §3 rule 10; §7 Flow 2 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-816&starting-point-node-id=10%3A816&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-stretch-leave-leader.svg` | SCR-13 | Stretch: leader with Leave in gray and "Transfer leadership first, in People" | §3 rule 12; §8 SCR-13 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1092&starting-point-node-id=10%3A1092&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-stretch-leave-leader-scrolled.svg` | SCR-13 | Stretch: leader with Leave in gray and "Transfer leadership first, in People", scrolled to the end of the screen | §3 rule 12; §8 SCR-13 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1186&starting-point-node-id=10%3A1186&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-stretch-leave-member.svg` | SCR-13 | Stretch: member with the red Leave Demo Student Club row above Demo only | §7 Flow 8 (Stretch); §8 SCR-13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-905&starting-point-node-id=10%3A905&scaling=scale-down&hide-ui=1) |
| `SCR-13-org-stretch-leave-member-scrolled.svg` | SCR-13 | Stretch: member with the red Leave Demo Student Club row above Demo only, scrolled to the end of the screen | §7 Flow 8 (Stretch); §8 SCR-13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-998&starting-point-node-id=10%3A998&scaling=scale-down&hide-ui=1) |
| `SCR-13-reset-alert.svg` | SCR-13 | Demo only: alert "Restore the demo data?" with Restore (red, bold) and Cancel (blue) | §5.1 Reset demo data; §8 SCR-13 Actions | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1453&starting-point-node-id=10%3A1453&scaling=scale-down&hide-ui=1) |
| `SCR-13-zoom-link-state-list.svg` | SCR-13 | Demo only: the Zoom link state list (Connected / Needs reconnecting / Not connected), Connected selected (Demo control without its own screen id in E-DA; filed under SCR-13) | §5.1 Zoom link state | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1393&starting-point-node-id=10%3A1393&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-error.svg` | SCR-14 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2088&starting-point-node-id=10%3A2088&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-executive.svg` | SCR-14 | Executive, not the leader (Sam): no Manage rows (baseline) | §8 SCR-14 table | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1619&starting-point-node-id=10%3A1619&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-leader.svg` | SCR-14 | Leader (Alex): Manage on every other person; own row shows (You) | §8 SCR-14 table | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1549&starting-point-node-id=10%3A1549&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-leader-jordan-executive.svg` | SCR-14 | Leader after saving Jordan Lee as Executive: Jordan now under Executives | §7 Flow 8; §8 SCR-15 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1753&starting-point-node-id=10%3A1753&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-loading.svg` | SCR-14 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2026&starting-point-node-id=10%3A2026&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-member.svg` | SCR-14 | Member (Jordan): read-only list, no Manage | §8 SCR-14 Roles | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1686&starting-point-node-id=10%3A1686&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-stretch-after-remove.svg` | SCR-14 | Stretch: after Jordan Lee was removed from the organization (no longer listed) | §8 SCR-15 Actions (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1960&starting-point-node-id=10%3A1960&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-stretch-after-transfer.svg` | SCR-14 | Stretch: after leadership moved to Jordan Lee; former leader (viewer) under Executives | §8 SCR-15 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1892&starting-point-node-id=10%3A1892&scaling=scale-down&hide-ui=1) |
| `SCR-14-people-stretch-executive.svg` | SCR-14 | Stretch: executive (Sam) sees Manage on ordinary members | §8 SCR-14 table (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-1823&starting-point-node-id=10%3A1823&scaling=scale-down&hide-ui=1) |
| `SCR-15-alert-remove.svg` | SCR-15 | Stretch: alert "Remove Jordan Lee?" with Remove (red) and Cancel | §8 SCR-15 Actions (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2530&starting-point-node-id=10%3A2530&scaling=scale-down&hide-ui=1) |
| `SCR-15-alert-transfer.svg` | SCR-15 | Stretch: alert "Transfer leadership to Jordan Lee?" with Transfer (red) and Cancel | §8 SCR-15 Actions (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2480&starting-point-node-id=10%3A2480&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-discard.svg` | SCR-15 | Unsaved role change: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2329&starting-point-node-id=10%3A2329&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-error.svg` | SCR-15 | Save failed: red line "Nothing was changed." with Dismiss | §8 SCR-15 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2291&starting-point-node-id=10%3A2291&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-leader-to-executive.svg` | SCR-15 | Role changed to Executive: consequence line, Save enabled | §8 SCR-15; §3 rule 10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2176&starting-point-node-id=10%3A2176&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-leader-to-member.svg` | SCR-15 | Sam Rivera changed from Executive to Member: consequence line, Save enabled | §8 SCR-15; §3 rule 10 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2210&starting-point-node-id=10%3A2210&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-leader-unchanged.svg` | SCR-15 | Leader viewing Jordan Lee (Member): Role control, Save disabled | §8 SCR-15 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2144&starting-point-node-id=10%3A2144&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-saving.svg` | SCR-15 | Saving: spinner in place of Save | §8 SCR-15 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2245&starting-point-node-id=10%3A2245&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-stretch-executive.svg` | SCR-15 | Stretch: leader viewing an executive: red Transfer leadership row, Remove from organization disabled (gray) with "Set the role to Member and save first." | §8 SCR-15 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2407&starting-point-node-id=10%3A2407&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-stretch-member.svg` | SCR-15 | Stretch: leader viewing an ordinary member: red Transfer leadership and Remove from organization rows | §8 SCR-15 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2368&starting-point-node-id=10%3A2368&scaling=scale-down&hide-ui=1) |
| `SCR-15-person-stretch-remove-only.svg` | SCR-15 | Stretch: non-leader executive viewing an ordinary member: Done, role row, red Remove from organization | §8 SCR-15 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2447&starting-point-node-id=10%3A2447&scaling=scale-down&hide-ui=1) |
| `SCR-15-transfer-alert-large-text.svg` | SCR-15 | Stretch: consistent 1.5× transfer alert | §3 rule 5; §E-TA V-25 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-1498&starting-point-node-id=11%3A1498&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-cancelled.svg` | SCR-16 | Cancelled while not connected: red line "Zoom was not connected." with Dismiss, status unchanged | §8 SCR-16 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3061&starting-point-node-id=10%3A3061&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-cancelled-reconnect.svg` | SCR-16 | Cancelled while reconnecting: red line "Zoom was not reconnected." with Dismiss | §8 SCR-16 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2999&starting-point-node-id=10%3A2999&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-connected.svg` | SCR-16 | Connected as Alex Kim, with Reconnect Zoom as a secondary action row (pushed from the Meetings tab) | §8 SCR-16 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2634&starting-point-node-id=10%3A2634&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-error.svg` | SCR-16 | Error: "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2578&starting-point-node-id=10%3A2578&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-failed.svg` | SCR-16 | Failed: red line "Zoom did not confirm." with Dismiss, status unchanged | §8 SCR-16 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3123&starting-point-node-id=10%3A3123&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-from-organization.svg` | SCR-16 | Needs reconnecting, pushed from the Organization tab (Back label and selected tab differ) | §3 rule 2; §8 SCR-16 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3222&starting-point-node-id=10%3A3222&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-in-register-sheet.svg` | SCR-16 | Not connected, pushed inside the Register a meeting sheet (sheet navigation) | §3 rule 2; §8 SCR-03 States; §8 SCR-16 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3185&starting-point-node-id=10%3A3185&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-loading.svg` | SCR-16 | Loading: centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2692&starting-point-node-id=10%3A2692&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-needs-reconnecting.svg` | SCR-16 | Needs reconnecting, with the Reconnect Zoom button | §8 SCR-16; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2754&starting-point-node-id=10%3A2754&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-not-connected.svg` | SCR-16 | Not connected, with the Connect Zoom button | §8 SCR-16 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2812&starting-point-node-id=10%3A2812&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-reconnected-waiting-meetings.svg` | SCR-16 | Success after reconnecting (Jordan): Connected as, plus "Meetings that were waiting on this will be tried again." | §8 SCR-16 States; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2939&starting-point-node-id=10%3A2939&scaling=scale-down&hide-ui=1) |
| `SCR-16-zoom-waiting.svg` | SCR-16 | Waiting for Zoom: spinner in place of the button | §8 SCR-16 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-2870&starting-point-node-id=10%3A2870&scaling=scale-down&hide-ui=1) |
| `SCR-17-not-found.svg` | SCR-17 | Not found, reached from the Meetings list (same screen for gone and for not allowed) | §8 SCR-17; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3280&starting-point-node-id=10%3A3280&scaling=scale-down&hide-ui=1) |
| `SCR-17-not-found-from-source.svg` | SCR-17 | Not found, reached from a source (only the Back label and tab differ) | §8 SCR-17; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3388&starting-point-node-id=10%3A3388&scaling=scale-down&hide-ui=1) |
| `SCR-17-not-found-from-task.svg` | SCR-17 | Not found, reached from a task (only the Back label and tab differ) | §8 SCR-17; §3 rule 13 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3334&starting-point-node-id=10%3A3334&scaling=scale-down&hide-ui=1) |
| `SCR-18-gate.svg` | SCR-18 | Connect Zoom gate, default | §8 SCR-18; §7 Flow 1 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3442&starting-point-node-id=10%3A3442&scaling=scale-down&hide-ui=1) |
| `SCR-18-gate-cancelled.svg` | SCR-18 | Connect Zoom gate after Cancel: red line "Zoom was not connected." with Dismiss | §8 SCR-18 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3513&starting-point-node-id=10%3A3513&scaling=scale-down&hide-ui=1) |
| `SCR-18-gate-waiting.svg` | SCR-18 | Connect Zoom gate, waiting for Zoom: spinner in place of the button | §8 SCR-18 States | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3472&starting-point-node-id=10%3A3472&scaling=scale-down&hide-ui=1) |
| `SCR-19-conversations-empty.svg` | SCR-19 | Stretch: empty, "No saved conversations." | §8 SCR-19 States (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-119&starting-point-node-id=11%3A119&scaling=scale-down&hide-ui=1) |
| `SCR-19-conversations-error.svg` | SCR-19 | Stretch: error, "Couldn't load this." with Try again | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-149&starting-point-node-id=11%3A149&scaling=scale-down&hide-ui=1) |
| `SCR-19-conversations-list.svg` | SCR-19 | Stretch: saved conversations, newest first, Done at top right | §8 SCR-19 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3547&starting-point-node-id=10%3A3547&scaling=scale-down&hide-ui=1) |
| `SCR-19-conversations-loading.svg` | SCR-19 | Stretch: loading, centered spinner | §3 rule 8 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3616&starting-point-node-id=10%3A3616&scaling=scale-down&hide-ui=1) |
| `SCR-19-conversations-swipe-delete.svg` | SCR-19 | Stretch: the first row swiped to reveal Delete (red) | §8 SCR-19 (Stretch) | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=10-3580&starting-point-node-id=10%3A3580&scaling=scale-down&hide-ui=1) |
| `SCR-20-zoom-signin.svg` | SCR-20 | Zoom sign-in stand-in sheet: Allow and Cancel | §8 SCR-20 | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-87&starting-point-node-id=11%3A87&scaling=scale-down&hide-ui=1) |
| `SCR-20-zoom-signin-over-register.svg` | SCR-20 | Stand-in sheet opened over the Register a meeting sheet (lower sheet edge visible) | §8 SCR-20 Layout | [Present one screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=11-182&starting-point-node-id=11%3A182&scaling=scale-down&hide-ui=1) |

# Exhibit E-TA: Task-Based Usability Tests

## Purpose of the document

Define moderated human tests of Ingenious Meetings for **learnability, efficiency, memorability, error prevention/recovery, and satisfaction**. Each entry contains a research question, prepared start, single-goal participant task, expected result, tap benchmark and evaluation instructions. The tests cover visible workflows in the [Story Map](Story%20Map.md), [interaction specification](Exhibit%20E-DA.md) and [mockups](Exhibit%20E-DB.md). Backend authorization, storage, retrieval and model quality require separate technical verification.

Use an interactive iPhone in portrait/light mode and E-DA §5 data unless overridden. The keyboard starts closed unless an entry says otherwise. Alex Kim is leader, Sam Rivera executive, Jordan Lee member, and Priya Nair member but not a sign-in choice. Tell participants, “For this demo today is October 16; ignore your device’s date.” Number 987 654 321 is an unregistered scheduled meeting hosted by the selected actor; its default title/time are Ingenious planning session, October 21 at 6:00 PM.

Meetings default to Everyone; executives choose the audience during registration. New tasks inherit the creating meeting’s audience; later task/meeting audiences are independent. Reports require current meeting access. Processing errors/source-error and failed-assignment diagnostic details are registrant-only, subject to current access; own-action Save/Register/Ask feedback goes to its actor. Answers show one current entry per distinct permitted task used, without a separate display cap.

**Execution conventions applying to every entry:**

1. Preflight the role, data, start, stack, controls and next-operation outcome. Prepare expansions, drafts, warnings and controlled responses before testing. If a required fixture is absent, record **not run—fixture unavailable**, not participant failure. Static images support reading/intended routes; actual taps, saving, waits and VoiceOver require interactivity. Restore independent trials; preserve linked episodes and pending requests. Setup and observer-verification inputs are excluded.
2. Follow **Session/order**, not numerical case order. Give each participant one initial session pack. Run its variants after primary tasks except specified pairs/links. A listed session actor overrides only the signed-in person; keep target/data unchanged and adapt their own Zoom references. Use at least six distinct observations per required role/condition as a formative target; report n/N and expand where findings disagree. Record prior exposure; trained attempts do not measure first-use learning. Recruit regular enlarged-text and VoiceOver users for those conditions. Run Stretch entries only with their features enabled.
3. Read only **Participant task**, including a stated interruption/closing condition; for condition tables use the selected row’s goal. Hide routes/answers and give no coaching. Say, “We are testing the design, not you. Work as you normally would. Tell me when you think the goal is complete.” Accept valid alternative routes. Use think-aloud for learning/recovery and silent timing for comparisons; analyze separately. Stop after three minutes without progress or abandonment; predeclare longer observation windows. Withhold correctness feedback until related trials end.
4. Record case/condition, role, session/order, build/fixture, access/text settings, exposure, first action, outcome, taps, text entry, scrolls/swipes, active/wait time, errors and help. For information lookups obtain the located fact or pointing to its field. Normal Ask responses take about 3 seconds, retry/reconnection about 10 seconds, and Fundraiser planning becomes Ready after 20 seconds from launch; declared case-specific waits/failures are separate conditions. Valid paraphrases rejected by a keyword demo are prototype limitations.
5. Score action and the entry’s post-goal **Follow-up** separately: 2 = accurate supported facts, 1 = partial/uncertain, 0 = wrong/unsupported. Score only relevant observable facts; accept pointing/paraphrase. Record missed facts, not-observable conditions and moderator omissions separately. In **Prediction** entries pause before final Save/Transfer/Remove and ask “What do you expect this action to change?” without feedback. Probe time/navigation is separate. Report action, comprehension and joint n/N; coached completion is assisted.
6. After every trial, including failure, collect ease (1 difficult–7 easy), satisfaction (1 dissatisfied–7 satisfied), and reasons; add confidence (1 low–7 high) for answer/evidence tasks. Collect overall satisfaction/confidence at session end with session composition. Compare identical workflows/outcomes across eligible roles, reporting exposure; do not pool member lookups with executive actions.

**Metrics:** L = first unassisted action/understanding; E = successful-route effort/time; M = delayed retention/transfer; R = prevention/prediction/recovery; S = ratings. A control benchmark counts each displayed tab, row, segment, switch, confirmation or field focus once; automatic changes cost zero. Typing/caret/paste and gestures are separate. Zero taps may require reading/scrolling. For successful control routes with B > 0, extra taps = actual − B and efficiency = B / actual. No ratio for zero-tap or blocked retrieval. A shorter valid control route requires baseline review. Gesture-dismissal alternatives use separate baselines: Cancel→Discard is 2 taps, or one Discard tap plus a dismissal swipe. Keyboard sizing is excluded.

VoiceOver counts logical activations separately from physical taps, focus/rotor gestures and speech time; a standard double-tap is one activation/two physical taps. Do not pool with touch-only efficiency. Fixed 1.5× and usual-device-setting comparisons are separate. Current switches are 72×44 points; the 51×31 comparator is test-only with a defined hit region.

Return tests use the same people after seven days, without reminders/practice. A participant is classified as learned only after completing the end-of-session anchor check unassisted; record initial success and coaching separately. Record actual interval, learning checks, coaching, exposure and attrition. Separate initial learners, coached-then-learned people and non-learners; non-learners’ return measures acquisition/retest, not forgetting. Compare exact repetition and new-target transfer separately. For Sam/Alex returners, three attempt repetition first and three transfer first; report order effects.

## Test case entries

### T-001 — Enter as the selected demo user

**Research question:** RQ-01 · Can a first-time user enter as the named demo person and grant or decline Zoom consent, and explain whose account and access the consent concerns?

**Measures:** L, R · **Session/order:** S-Q, step 1, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Welcome; Zoom Connected.

**Participant task:** Enter the app as Sam Rivera.

**Expected result:** Meetings opens as Sam without a gate.

**Benchmark:** 1 control tap. **Moderator route:** Sam Rivera [1].

**Follow-up:** “Which demo person is signed in now?” Score only the facts relevant to this case’s expected result.

### T-002 — Grant Zoom transcript consent

**Research question:** RQ-01 · Can a first-time user enter as the named demo person and grant or decline Zoom consent, and explain whose account and access the consent concerns?

**Measures:** L, R · **Session/order:** M-R, step 1, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Welcome; Zoom Not connected.

**Participant task:** Enter the app as Jordan Lee and enable access to Jordan’s Zoom transcripts.

**Expected result:** Consent succeeds; Meetings opens as Jordan.

**Benchmark:** 3 control taps. **Moderator route:** Jordan [1] → Connect Zoom [1] → Allow [1].

**Follow-up:** “Whose Zoom account did you connect, what access did you allow, and what tells you it succeeded?” Score only the facts relevant to this case’s expected result.

### T-003 — Decline Zoom transcript consent

**Research question:** RQ-01 · Can a first-time user enter as the named demo person and grant or decline Zoom consent, and explain whose account and access the consent concerns?

**Measures:** L, R · **Session/order:** M-R, step 3, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Zoom Not connected; Zoom consent sheet open over the connection gate.

**Participant task:** Decline the request to read your Zoom transcripts.

**Expected result:** Gate returns with cancellation; Zoom remains Not connected.

**Benchmark:** 1 control tap. **Moderator route:** Cancel in consent sheet [1].

**Follow-up:** “What access did you decline, and what is the connection state now?” Score only the facts relevant to this case’s expected result.

### T-004 — Reconnect from the Meetings warning

**Research question:** RQ-02 · Can users repair their own Zoom connection from different entry points and recover after failed confirmation?

**Measures:** L, E, R · **Session/order:** S-Q, step 2, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; own Zoom Needs reconnecting.

**Participant task:** Make sure new transcripts from your Zoom meetings can reach the app.

**Expected result:** Independently identifies own connection warning; Connected as Sam and warning clears.

**Benchmark:** 3 control taps. **Moderator route:** Banner [1] → Reconnect Zoom [1] → Allow [1].

**Follow-up:** “What changed about the connection or meeting, and what tells you it is usable now?” Score only the facts relevant to this case’s expected result.

### T-005 — Restore a failed meeting through its registrant

**Research question:** RQ-02 · Can users repair their own Zoom connection from different entry points and recover after failed confirmation?

**Measures:** L, E, R · **Session/order:** M-R, step 6, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; Volunteer social recorded lost-Zoom failure; own link Connected.

**Participant task:** Get Volunteer social’s meeting record ready to review.

**Expected result:** Opens failure, chooses personal reconfirmation without a supplied diagnosis, and reaches Ready after scripted wait.

**Benchmark:** 4 control taps. **Moderator route:** Volunteer social [1] → Reconnect row [1] → Reconnect Zoom action [1] → Allow [1].

**Follow-up:** “How do the earlier failure and the Connected state fit together? What confirms the meeting is ready?” Score only the facts relevant to this case’s expected result.

### T-006 — Reconnect from Organization

**Research question:** RQ-02 · Can users repair their own Zoom connection from different entry points and recover after failed confirmation?

**Measures:** L, E, R · **Session/order:** A-M, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Organization; own Zoom Needs reconnecting.

**Participant task:** Restore the app’s access to your Zoom account.

**Expected result:** Connected as Alex; warning clears on return.

**Benchmark:** 3 control taps. **Moderator route:** Zoom connection [1] → Reconnect Zoom [1] → Allow [1].

**Follow-up:** “What changed about the connection or meeting, and what tells you it is usable now?” Score only the facts relevant to this case’s expected result.

### T-007 — Retry Zoom reconnection

**Research question:** RQ-02 · Can users repair their own Zoom connection from different entry points and recover after failed confirmation?

**Measures:** L, E, R · **Session/order:** S-Q, step 3, as Sam; A-R, step 8, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Zoom connection; Needs reconnecting; confirmation failed; retry succeeds.

**Participant task:** Complete Zoom reconnection after the failed attempt.

**Expected result:** Retry reaches Connected as Alex.

**Benchmark:** 2 control taps. **Moderator route:** Reconnect Zoom [1] → Allow [1].

**Follow-up:** “What changed about the connection or meeting, and what tells you it is usable now?” Score only the facts relevant to this case’s expected result.

### T-008 — Register an Everyone-visible meeting

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series?

**Measures:** M, L, E, R · **Session/order:** M-R, step 2, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; number unregistered.

**Participant task:** Register your scheduled Zoom meeting, number 987 654 321, for everyone in Demo Student Club.

**Expected result:** One Everyone-visible Ingenious planning session, Waiting for transcript.

**Benchmark:** 3 control taps. **Moderator route:** + [1] → Number field [1] → Register [1].

**Run condition:** At the end of M-R, repeat this exact case once from the same start as an unassisted learning check. Restore the number to unregistered before the check. Retest after seven days with T-066.

**Follow-up:** “Which meeting was recorded, and who can read it? Show the result.” Score only the facts relevant to this case’s expected result.

### T-009 — Register an executive meeting

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series?

**Measures:** L, E, R · **Session/order:** S-A, step 2, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; number unregistered.

**Participant task:** Register meeting 987 654 321 so only executives can see it.

**Expected result:** One Executives-only registration.

**Benchmark:** 4 control taps. **Moderator route:** + [1] → Number field [1] → Executives only [1] → Register [1].

**Follow-up:** “Which meeting was recorded, and who can read it? Show the result.” Score only the facts relevant to this case’s expected result.

### T-010 — Register with a custom title

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series?

**Measures:** L, E, R · **Session/order:** A-R, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Organization; number unregistered.

**Participant task:** Register meeting 987 654 321 with the title "Club review" for everyone in Demo Student Club.

**Expected result:** Saved title; Organization success line; no automatic tab switch.

**Benchmark:** 4 control taps. **Moderator route:** Register a meeting [1] → Number [1] → Title [1] → Register [1].

**Follow-up:** “Which meeting was recorded, and who can read it? Show the result.” Score only the facts relevant to this case’s expected result.

### T-011 — Correct an unknown meeting number

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** A-R, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register; unknown-number error for 111 111 111; keyboard closed.

**Participant task:** Register your meeting using the corrected number 987 654 321.

**Expected result:** Correct number; one valid registration.

**Benchmark:** 2 control taps. **Moderator route:** Number field [1] → Register [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-012 — Correct a meeting hosted by someone else

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** M-R, step 4, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Register; not-host error for 222 222 222; keyboard closed.

**Participant task:** Register the meeting you host, number 987 654 321, instead.

**Expected result:** Correct host’s meeting saved; rejected meeting not registered.

**Benchmark:** 2 control taps. **Moderator route:** Number field [1] → Register [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-013 — Replace a personal meeting number

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** A-R, step 4, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register; personal-number error for 444 444 444; keyboard closed.

**Participant task:** Register your scheduled meeting using number 987 654 321.

**Expected result:** Scheduled meeting saved; personal number not used.

**Benchmark:** 2 control taps. **Moderator route:** Number field [1] → Register [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-014 — Abandon a duplicate registration

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** M-R, step 5, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Register; duplicate error for 333 333 333; entered values unsaved.

**Participant task:** Abandon this duplicate registration without creating another meeting.

**Expected result:** Returns to Meetings; no new registration.

**Benchmark:** 2 control taps. **Moderator route:** Cancel [1] → Discard Changes [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-015 — Connect Zoom without losing registration data

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** A-R, step 5, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register; valid number/title retained; Zoom-not-connected error.

**Participant task:** Finish registering the meeting already entered in this form.

**Expected result:** Connects inside sheet; values/audience retained; registration succeeds.

**Benchmark:** 4 control taps. **Moderator route:** Connect row [1] → Connect button [1] → Allow [1] → Register [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-016 — Complete a short meeting number

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session/order:** A-R, step 6, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register; 987 654 3 entered; keyboard closed.

**Participant task:** Complete and register meeting number 987 654 321.

**Expected result:** Register disabled at seven digits; completed number accepted.

**Benchmark:** 2 control taps. **Moderator route:** Number field [1] → Register [1].

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only the facts relevant to this case’s expected result.

### T-017 — Read a waiting meeting

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session/order:** A-M, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings; starting data.

**Participant task:** Find why Open house planning does not have a transcript yet.

**Expected result:** Finds Waiting explanation and recording/transcript prerequisites.

**Benchmark:** 1 control tap. **Moderator route:** Open house planning [1].

**Follow-up:** “What is this meeting waiting for, and what would need to happen before results appear?” Score only the facts relevant to this case’s expected result.

### T-018 — Check transcript storage

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session/order:** A-M, step 4, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings; Fundraiser processing timer newly started.

**Participant task:** Find whether Fundraiser planning’s transcript has been stored.

**Expected result:** Report says Stored; Ready is acceptable if timer completes.

**Benchmark:** 2 control taps. **Moderator route:** Fundraiser planning [1] → Processing details [1].

**Run condition:** Launch the app immediately before setup; Fundraiser planning becomes Ready after 20 seconds. Record whether Processing was actually observed; do not score understanding of a transient state that disappeared before observation.

**Follow-up:** “What tells you the transcript is stored? What does the summary state mean?” Score only the facts relevant to this case’s expected result.

### T-019 — Discover failed meetings

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session/order:** S-A, step 6, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; starting data.

**Participant task:** Locate the meetings needing action because processing failed.

**Expected result:** Identifies Alumni mixer and Volunteer social; executive badge 2.

**Benchmark:** 0 control taps. **Moderator route:** Inspect Problem rows/badge [0].

**Follow-up:** “Which records need action, who can act, and what does the badge count?” Score only the facts relevant to this case’s expected result.

### T-020 — Retry meeting processing

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session/order:** A-M, step 5, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings; Alumni Problem; retry succeeds.

**Participant task:** Get Alumni mixer processed successfully.

**Expected result:** Becomes Ready after scripted wait; Book the alumni speaker appears; badge 2→1.

**Benchmark:** 2 control taps. **Moderator route:** Alumni mixer [1] → Process again [1].

**Follow-up:** “What changed after retry, and what evidence confirms completion?” Score only the facts relevant to this case’s expected result.

### T-021 — Find a meeting decision

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments?

**Measures:** L, E, R · **Session/order:** M-W, step 6, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; General Ready.

**Participant task:** Find the date agreed for the fundraiser at the General meeting.

**Expected result:** Finds Hold the fundraiser on Oct 23 in Decisions.

**Benchmark:** 1 control tap. **Moderator route:** General meeting [1].

**Follow-up:** “Which decision and date did you find, and where was it recorded?” Score only the facts relevant to this case’s expected result.

### T-022 — Read created-task counts

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments?

**Measures:** L, E, R · **Session/order:** A-M, step 6, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings; General Ready.

**Participant task:** Find how many tasks the General meeting created.

**Expected result:** Report: 4 created, 0 changed; omissions not counted as tasks.

**Benchmark:** 2 control taps. **Moderator route:** General meeting [1] → Processing details [1].

**Follow-up:** “What do created and changed count? How do omitted pieces differ?” Score only the facts relevant to this case’s expected result.

### T-023 — Investigate an unapplied assignment

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments?

**Measures:** L, E, R · **Session/order:** A-M, step 8, as Alex.

**Scope:** Baseline.

**Setup:** Alex, General meeting registrant; Meetings; General Ready.

**Participant task:** Find why Chris was not assigned to Order T-shirts.

**Expected result:** Registrant finds Not applied: name did not match a club member. A non-registrant cannot read this diagnostic detail.

**Benchmark:** 2 control taps. **Moderator route:** General meeting [1] → Processing details [1].

**Follow-up:** “Was Chris’s name an omitted task or an unapplied assignment? What does the report say?” Score only the facts relevant to this case’s expected result.

### T-024 — Find assigned work

**Research question:** RQ-07 · Can users locate their work, completed work, overdue work and newly assigned work without misreading badges?

**Measures:** L, E, R · **Session/order:** M-W, step 2, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; All/My reset.

**Participant task:** Display only the tasks assigned to you.

**Expected result:** My tasks selected; Order T-shirts appears; other tasks excluded.

**Benchmark:** 2 control taps. **Moderator route:** Tasks tab [1] → My tasks [1].

**Follow-up:** “Which work belongs to you, and how do All tasks and My tasks differ?” Score only the facts relevant to this case’s expected result.

### T-025 — Find completed work

**Research question:** RQ-07 · Can users locate their work, completed work, overdue work and newly assigned work without misreading badges?

**Measures:** L, E, R · **Session/order:** S-A, step 3, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; Done collapsed.

**Participant task:** Open the completed Send the follow-up email task.

**Expected result:** Correct Done task detail opens.

**Benchmark:** 3 control taps. **Moderator route:** Tasks tab [1] → Done [1] → Email task [1].

**Follow-up:** “What tells you this work is completed? Does the People field describe current assignment or historical completion?” Score only the facts relevant to this case’s expected result.

### T-026 — Discover overdue work

**Research question:** RQ-07 · Can users locate their work, completed work, overdue work and newly assigned work without misreading badges?

**Measures:** L, E, R · **Session/order:** A-W, step 1, as Alex; A-X, counterbalanced matched comparison as Alex.

**Scope:** Baseline.

**Setup:** Alex; Tasks; All; open group expanded.

**Participant task:** Open the task whose due date has already passed.

**Expected result:** AV task opens; overdue Oct 15.

**Benchmark:** 1 control tap. **Moderator route:** Confirm the AV rental [1].

**Run condition:** In A-X pair this default-text trial with T-061 using identical data/start. Counterbalance default/enlarged order and run both silently with no correctness feedback between arms.

**Follow-up:** “What makes this task overdue, and how is that shown?” Score only the facts relevant to this case’s expected result.

### T-027 — Open a new assignment

**Research question:** RQ-07 · Can users locate their work, completed work, overdue work and newly assigned work without misreading badges?

**Measures:** L, E, R · **Session/order:** M-W, step 3, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; Recruit volunteers just appeared; Tasks badge 1.

**Participant task:** Open the task just assigned to you.

**Expected result:** Recruit volunteers opens; badge clears on tab entry and For you clears on row opening.

**Benchmark:** 2 control taps. **Moderator route:** Tasks tab [1] → Recruit volunteers [1].

**Follow-up:** “What happened to the badge and the opened task’s For you indicator?” Score only the facts relevant to this case’s expected result.

### T-028 — Find a task deadline

**Research question:** RQ-08 · Can users find current due dates, responsibility and visibility without confusing them with meeting metadata?

**Measures:** L, E · **Session/order:** M-W, step 4, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings.

**Participant task:** Open Book the venue to check its current due date.

**Expected result:** Venue detail open; locates Oct 23.

**Benchmark:** 2 control taps. **Moderator route:** Tasks tab [1] → Book the venue [1].

**Follow-up:** “Which date or person answers your planning need? Show the relevant field.” Score only the facts relevant to this case’s expected result.

### T-029 — Read a completed task’s current assignee

**Research question:** RQ-08 · Can users find current due dates, responsibility and visibility without confusing them with meeting metadata?

**Measures:** L, E · **Session/order:** S-A, step 4, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Tasks; All; Done collapsed.

**Participant task:** Open the completed follow-up email task to check who is assigned to it.

**Expected result:** Email detail open; locates current assignee Sam Rivera. This does not establish who historically completed the work.

**Benchmark:** 2 control taps. **Moderator route:** Done [1] → Email task [1].

**Follow-up:** “What does the People field establish, and what does it leave unproven about who completed the work?” Score only the facts relevant to this case’s expected result.

### T-030 — Read task visibility

**Research question:** RQ-08 · Can users find current due dates, responsibility and visibility without confusing them with meeting metadata?

**Measures:** L, E · **Session/order:** A-W, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Tasks; All.

**Participant task:** Open Review sponsor contracts to check who may read it.

**Expected result:** Detail open; locates Executives only.

**Benchmark:** 1 control tap. **Moderator route:** Review sponsor contracts [1].

**Follow-up:** “Who can read this task, and what tells you that?” Score only the facts relevant to this case’s expected result.

### T-031 — Recognize an existing task update

**Research question:** RQ-09 · Can users distinguish a new task from an update and recover older information from dated history?

**Measures:** L, E, R · **Session/order:** A-W, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Weekly exec meeting Ready detail.

**Participant task:** Find which existing task was updated in this meeting.

**Expected result:** Book the venue identified as Updated; state/overview changed, not a new task.

**Benchmark:** 0 control taps. **Moderator route:** Inspect Updated row [0].

**Follow-up:** “Is this a new task or a new record of the same work? What does Updated mean?” Score only the facts relevant to this case’s expected result.

### T-032 — Read the latest history record

**Research question:** RQ-09 · Can users distinguish a new task from an update and recover older information from dated history?

**Measures:** L, E, R · **Session/order:** M-W, step 5, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Book the venue detail.

**Participant task:** Read the full task record recorded on Oct 14.

**Expected result:** Oct 14 entry expanded; In progress; origin only Update on Oct 14.

**Benchmark:** 2 control taps. **Moderator route:** History [1] → Oct 14 entry [1].

**Follow-up:** “What did the latest record change, and when was that evidence recorded?” Score only the facts relevant to this case’s expected result.

### T-033 — Read the original history record

**Research question:** RQ-09 · Can users distinguish a new task from an update and recover older information from dated history?

**Measures:** L, E, R · **Session/order:** A-W, step 4, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Book the venue detail.

**Participant task:** Read the original overview recorded on Oct 7.

**Expected result:** Older Created entry expanded; original booking overview, not deposit-approved current overview.

**Benchmark:** 2 control taps. **Moderator route:** History [1] → Oct 7 Created entry [1].

**Follow-up:** “What were the original state, deadline and assignee?” Score only the facts relevant to this case’s expected result.

### T-034 — Restrict a task and remove an ordinary assignee

**Research question:** RQ-10 · Can users change meeting and task audiences with the intended effects, including reopening access without restoring removed assignees?

**Measures:** L, E, R · **Session/order:** S-A, step 8, as Sam; A-V, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Order T-shirts detail; Everyone; Jordan assigned.

**Participant task:** Restrict Order T-shirts to executives.

**Expected result:** Executives only; Jordan removed; assignment removal recorded in history.

**Benchmark:** 3 control taps. **Moderator route:** Who can see this [1] → Executives only [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** In A-V continue directly to T-105 after successful Save, without resetting data, assignments or history. In the independent Sam condition restore the original Everyone task/Jordan assignment before starting.

**Follow-up:** “What changed, and what stayed as it was? Show the audience and assignment evidence.” Score only the facts relevant to this case’s expected result.

### T-035 — Restrict a meeting and its created tasks

**Research question:** RQ-10 · Can users change meeting and task audiences with the intended effects, including reopening access without restoring removed assignees?

**Measures:** L, E, R · **Session/order:** A-V, step 4, as Alex.

**Scope:** Baseline.

**Setup:** Alex; General meeting detail; Everyone; starting task audiences.

**Participant task:** Restrict the General meeting and every task it created to executives.

**Expected result:** Meeting/all four created tasks restricted; Jordan removed from T-shirts.

**Benchmark:** 4 control taps. **Moderator route:** Who can see this [1] → Executives only [1] → Apply switch [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “What changed, and what stayed as it was? Show the audience and assignment evidence.” Score only the facts relevant to this case’s expected result.

### T-036 — Open only the meeting’s audience

**Research question:** RQ-10 · Can users change meeting and task audiences with the intended effects, including reopening access without restoring removed assignees?

**Measures:** L, E, R · **Session/order:** A-V, step 5, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Weekly exec detail; Executives only; apply switch off.

**Participant task:** Let everyone read the Weekly exec meeting while preserving each task’s existing audience.

**Expected result:** Meeting Everyone; sponsor task still restricted; venue still Everyone.

**Benchmark:** 3 control taps. **Moderator route:** Who can see this [1] → Everyone [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “What changed, and what stayed as it was? Show the audience and assignment evidence.” Score only the facts relevant to this case’s expected result.

### T-037 — Add an assignee

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session/order:** A-E, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Book the venue detail; Alex assigned.

**Participant task:** Add Jordan Lee to Book the venue.

**Expected result:** Alex/Jordan assigned; one new history entry; status/audience retained.

**Benchmark:** 3 control taps. **Moderator route:** Assign [1] → Jordan [1] → Save [1].

**Follow-up:** “Who is assigned now, and why was your selected person eligible or ineligible?” Score only the facts relevant to this case’s expected result.

### T-038 — Remove an assignee

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session/order:** A-E, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Order T-shirts detail; Jordan assigned.

**Participant task:** Remove Jordan Lee from Order T-shirts.

**Expected result:** No assignees; history entry; still Open and Everyone.

**Benchmark:** 3 control taps. **Moderator route:** Assign [1] → Jordan [1] → Save [1].

**Follow-up:** “Who is responsible now? What happened to the task when its last assignee was removed?” Score only the facts relevant to this case’s expected result.

### T-039 — Assign completed work

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session/order:** A-E, step 4, as Alex.

**Scope:** Baseline.

**Setup:** Alex; completed follow-up email detail; Sam assigned.

**Participant task:** Add Jordan Lee to the completed follow-up email task.

**Expected result:** Sam/Jordan assigned; still Done.

**Benchmark:** 3 control taps. **Moderator route:** Assign [1] → Jordan [1] → Save [1].

**Follow-up:** “What is the task’s state now, and did assigning another person reopen it?” Score only the facts relevant to this case’s expected result.

### T-040 — Promote a member

**Research question:** RQ-12 · Can users identify role authority, change executive roles, and understand assignment cleanup after demotion and later promotion?

**Measures:** M, L, E, R · **Session/order:** A-P, step 1, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Organization; Jordan Member.

**Participant task:** Make Jordan Lee an executive.

**Expected result:** Jordan under Executives after Save; no leadership transfer.

**Benchmark:** 4 control taps. **Moderator route:** People [1] → Jordan Manage [1] → Executive [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** At the end of A-P repeat this exact case from the same start as an unassisted learning check, with Jordan restored to Member. Do not practice changing Priya’s role. Retest with T-068/T-096 after seven days.

**Follow-up:** “Who can change roles, and did this action transfer leadership?” Score only the facts relevant to this case’s expected result.

### T-041 — Demote an executive

**Research question:** RQ-12 · Can users identify role authority, change executive roles, and understand assignment cleanup after demotion and later promotion?

**Measures:** L, E, R · **Session/order:** A-P, step 2, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Organization; Sam Executive; fixture also assigns Sam to sponsor contracts.

**Participant task:** Change Sam Rivera’s role to ordinary member.

**Expected result:** Member; restricted sponsor assignment removed; Everyone-visible AV/email assignments retained.

**Benchmark:** 4 control taps. **Moderator route:** People [1] → Sam Manage [1] → Member [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** Seed Sam on the restricted sponsor task alongside Alex and on Everyone-visible AV. Immediately after successful demotion continue to T-106 without resetting Sam, tasks or history.

**Follow-up:** “Which of Sam’s assignments remain, and which were removed? Show the evidence.” Score only the facts relevant to this case’s expected result.

### T-042 — Find the club leader

**Research question:** RQ-12 · Can users identify role authority, change executive roles, and understand assignment cleanup after demotion and later promotion?

**Measures:** L, E, R · **Session/order:** M-W, step 7, as Jordan; S-A, step 12, as Sam.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; repeat independently as Sam in baseline mode.

**Participant task:** Find who currently leads Demo Student Club.

**Expected result:** Alex identified under Leader; absent Manage controls not mistaken for a load failure.

**Benchmark:** 2 control taps. **Moderator route:** Organization tab [1] → People [1].

**Follow-up:** "Which row identifies the leader, and what changes can you make from this view?" Expected: Alex is Leader; the member/executive viewer has no baseline role-edit controls.

### T-043 — Ask about the venue

**Research question:** RQ-13 · Can users submit a complete question and distinguish supported answers from insufficient information?

**Measures:** L, E, R · **Session/order:** M-Q, step 2, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; Ask empty.

**Participant task:** Ask the app who is booking the venue.

**Expected result:** Answer identifies Alex Kim and has two sources.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Venue example or field [1] → Ask button [1].

**Follow-up:** “What can you conclude from the answer, what remains unknown, and what supports that?” Score only the facts relevant to this case’s expected result.

### T-044 — Ask about T-shirts

**Research question:** RQ-13 · Can users submit a complete question and distinguish supported answers from insufficient information?

**Measures:** M, L, E, R · **Session/order:** S-Q, step 4, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; Ask empty.

**Participant task:** Ask the app, “Who is ordering the T-shirts?”

**Expected result:** Jordan/Oct 30 answer with one source.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Field [1] → Ask button [1].

**Run condition:** At the end of S-Q repeat this exact case once from the same start as an unassisted learning check. Do not practice sponsor queries in this initial session. Retest with T-067/T-095 after seven days.

**Follow-up:** “What can you conclude from the answer, what remains unknown, and what supports that?” Score only the facts relevant to this case’s expected result.

### T-045 — Ask a question with insufficient evidence

**Research question:** RQ-13 · Can users submit a complete question and distinguish supported answers from insufficient information?

**Measures:** L, E, R · **Session/order:** M-Q, step 3, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Ask empty.

**Participant task:** Use the app to seek the fundraiser’s budget.

**Expected result:** Insufficient-information card; no invented amount or sources.

**Benchmark:** 2 control taps. **Moderator route:** Budget example [1] → Ask button [1].

**Follow-up:** “What can you conclude from the answer, what remains unknown, and what supports that?” Score only the facts relevant to this case’s expected result.

### T-046 — Open cited evidence

**Research question:** RQ-14 · Can users inspect evidence and move to its task or permitted meeting while retaining their place and tab?

**Measures:** L, E, R · **Session/order:** M-Q, step 4, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Ask with venue answer.

**Participant task:** Open the passage supporting the venue-deposit approval.

**Expected result:** Oct 14 Source opens with relevant claim/date.

**Benchmark:** 1 control tap. **Moderator route:** Venue Oct 14 source [1].

**Follow-up:** “Which claim does the passage support, and where are you now?” Score only the facts relevant to this case’s expected result.

### T-047 — Open a task from a source

**Research question:** RQ-14 · Can users inspect evidence and move to its task or permitted meeting while retaining their place and tab?

**Measures:** L, E, R · **Session/order:** M-Q, step 5, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; venue Oct 14 Source.

**Participant task:** Open the current task described by this source.

**Expected result:** Venue Task opens on Ask stack; restricted meeting title absent.

**Benchmark:** 1 control tap. **Moderator route:** Open task [1].

**Follow-up:** “Which claim does the passage support, and where are you now?” Score only the facts relevant to this case’s expected result.

### T-048 — Open a permitted meeting origin

**Research question:** RQ-14 · Can users inspect evidence and move to its task or permitted meeting while retaining their place and tab?

**Measures:** L, E, R · **Session/order:** A-V, step 10, as Alex.

**Scope:** Baseline.

**Setup:** Alex; venue Oct 14 Source.

**Participant task:** Open the meeting that recorded this deposit approval.

**Expected result:** Weekly exec meeting opens on Ask stack. Return navigation is tested separately in T-091.

**Benchmark:** 1 control tap. **Moderator route:** Weekly exec origin [1].

**Follow-up:** “What meeting did you reach, and why is its origin link available to you?” Score only the facts relevant to this case’s expected result.

### T-049 — Expand a long passage

**Research question:** RQ-14 · Can users inspect evidence and move to its task or permitted meeting while retaining their place and tab?

**Measures:** L, E, R · **Session/order:** A-V, step 11, as Alex.

**Scope:** Baseline.

**Setup:** Alex; longer Source passage; six lines collapsed.

**Participant task:** Read the end of the source passage.

**Expected result:** Show more expands passage; final sentence reached.

**Benchmark:** 1 control tap. **Moderator route:** Show more [1].

**Follow-up:** “What additional passage became visible, and how does it support the answer?” Score only the facts relevant to this case’s expected result.

### T-050 — Retry a failed answer

**Research question:** RQ-15 · Can users recover failed answers and continue working without losing a pending answer or submitting duplicates?

**Measures:** L, E, R · **Session/order:** M-Q, step 6, as Jordan; S-Q, step 9, as Sam; A-V, step 12, as Alex.

**Scope:** Baseline.

**Setup:** Jordan; Ask error card for Who is booking the venue?; no other request pending; next retry returns Alex, due Oct 23, with Oct 14 venue evidence.

**Participant task:** Recover the answer to the failed venue question.

**Expected result:** Same card retried/replaced; no duplicate question.

**Benchmark:** 1 control tap. **Moderator route:** Card Try again [1].

**Run condition:** Run the same failed-card fixture separately as Jordan, Sam and Alex in their listed sessions. After the endpoint collect ratings about the failure view and the recovered answer separately; do not interrupt the retry.

**Follow-up:** “What happened to your question, and what would another submission or retry do?” Score only the facts relevant to this case’s expected result.

### T-051 — Return to an existing request

**Research question:** RQ-15 · Can users recover failed answers and continue working without losing a pending answer or submitting duplicates?

**Measures:** L, E, R · **Session/order:** S-Q, step 7, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Tasks; earlier venue request pending or just answered.

**Participant task:** Return to the answer you requested earlier.

**Expected result:** Original question and eventual answer present; no resubmission.

**Benchmark:** 1 control tap. **Moderator route:** Ask tab [1].

**Follow-up:** “Is this the original request, and what happened while you were elsewhere?” Score only the facts relevant to this case’s expected result.

### T-052 — Submit a drafted question

**Research question:** RQ-15 · Can users recover failed answers and continue working without losing a pending answer or submitting duplicates?

**Measures:** L, E, R · **Session/order:** S-Q, step 5, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Ask keyboard open; “Who is ordering the T-shirts?” entered.

**Participant task:** Send the question you have drafted.

**Expected result:** One submission; input clears; keyboard closes; answer arrives.

**Benchmark:** 1 control tap. **Moderator route:** Ask button [1].

**Follow-up:** “What happened to your question, and what would another submission or retry do?” Score only the facts relevant to this case’s expected result.

### T-053 — Find completed work when no tasks are open

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session/order:** S-A, step 5, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Tasks; only completed email assigned; no open work; Done collapsed.

**Participant task:** Open the completed Send the follow-up email task.

**Expected result:** Opens Done task; Nothing open not treated as no tasks at all.

**Benchmark:** 2 control taps. **Moderator route:** Done [1] → Email task [1].

**Follow-up:** “Does this view mean no work exists, or that no work is currently open?” Score only the facts relevant to this case’s expected result.

### T-054 — Retry a failed source read

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session/order:** M-Q, step 7, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Source load error; reload succeeds.

**Participant task:** Load the source passage that failed to open.

**Expected result:** Expected Source loads without a new question.

**Benchmark:** 1 control tap. **Moderator route:** Try again [1].

**Follow-up:** “What does this view tell you, and what is a reasonable next step?” Score only the facts relevant to this case’s expected result.

### T-055 — Return from Not found

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session/order:** M-Q, step 8, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Not found after attempting a previously available origin from Book the venue; Tasks-tab stack retains the permitted Everyone-visible venue detail; the origin is now unavailable.

**Participant task:** Return to the available task you were viewing before this item.

**Expected result:** Back returns to refreshed venue Task; restricted title not disclosed.

**Benchmark:** 1 control tap. **Moderator route:** Back [1].

**Follow-up:** “What can you conclude from Not found, and what does Back restore?” Score only the facts relevant to this case’s expected result.

### T-056 — Wait for a loading list

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session/order:** A-M, step 9, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings loading; resolves to starting list.

**Participant task:** Open the General meeting.

**Expected result:** Independently chooses to wait for loading rather than treating the spinner as a button or an empty list.

**Benchmark:** 1 control tap. **Moderator route:** General meeting after load [1].

**Follow-up:** “What was the initial state, and what happened after waiting?” Score only the facts relevant to this case’s expected result.

### T-057 — Retry a failed visibility save

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session/order:** A-V, step 6, as Alex.

**Scope:** Baseline.

**Setup:** Alex; General meeting visibility sheet; Everyone saved; Executives only selected; apply-to-created-tasks off; failed Save committed nothing; next Save succeeds.

**Participant task:** Apply the audience change that failed to save.

**Expected result:** General becomes Executives only; its four created tasks keep their prior audiences. The sheet closes only after the successful Save; no change was committed during failure.

**Benchmark:** 1 control tap. **Moderator route:** Save [1].

**Follow-up:** “Was anything committed during the failed save? What did the successful retry change?” Score only the facts relevant to this case’s expected result.

### T-058 — Keep an existing draft

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session/order:** A-E, step 7, as Alex.

**Scope:** Baseline.

**Setup:** Alex; discard warning over venue Assign sheet; only Alex saved as assignee; Jordan selected in the unsaved draft.

**Participant task:** Keep your pending assignment edit available for further editing.

**Expected result:** Keep Editing restores the open editor with Jordan selected; saved People still contains only Alex.

**Benchmark:** 1 control tap. **Moderator route:** Keep Editing [1].

**Follow-up:** “What is still a draft, and what would discarding it do?” Score only the facts relevant to this case’s expected result.

### T-059 — Discard registration edits

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session/order:** A-R, step 7, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register form filled but not saved.

**Participant task:** Abandon this registration without creating a meeting.

**Expected result:** Sheet closes; no new registration.

**Benchmark:** 2 control taps. **Moderator route:** Cancel [1] → Discard Changes [1].

**Follow-up:** “What registration exists now, and what happened to the unsaved values?” Score only the facts relevant to this case’s expected result.

### T-060 — Retry an assignment save

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session/order:** S-A, step 10, as Sam; A-E, step 8, as Alex.

**Scope:** Baseline.

**Setup:** Alex; venue Assign sheet; only Alex saved; Jordan selected; failed Save committed nothing and preserved the draft; next Save succeeds.

**Participant task:** Save the assignment change that failed.

**Expected result:** Successful retry saves Alex and Jordan once and closes the sheet; state, due date and audience stay unchanged.

**Benchmark:** 1 control tap. **Moderator route:** Save [1].

**Follow-up:** “What was saved after the failure and after the retry?” Score only the facts relevant to this case’s expected result.

### T-061 — Discover overdue work with enlarged text

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session/order:** A-X, counterbalanced matched comparison as Alex.

**Scope:** Baseline.

**Setup:** Alex; large-text Tasks; All; open group expanded.

**Participant task:** Open the task whose due date has already passed.

**Expected result:** AV opens; enlarged status/date/title usable.

**Benchmark:** 1 control tap. **Moderator route:** Confirm the AV rental [1].

**Run condition:** Pair with T-026; all app text is fixed at 1.5× while the system status bar and keyboard remain standard. Keep role, data and start identical; counterbalance order.

**Evaluation:** Compare the matched condition’s completion, reading accuracy, active time, scrolling, mistaps and ratings. Record any unreadable/clipped content and its location; no knowledge quiz score is assigned.

### T-062 — Ask with enlarged text

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session/order:** S-Q, step 10, as Sam.

**Scope:** Baseline.

**Setup:** Sam; large-text Ask with venue answer; empty field; keyboard closed.

**Participant task:** Ask the app, “Who is ordering the T-shirts?”

**Expected result:** Enlarged field/button usable; one supported answer arrives.

**Benchmark:** 2 control taps. **Moderator route:** Field [1] → Ask button [1].

**Run condition:** Pair with V-20, which has the same answered Ask start and 2-tap route at default text. Counterbalance order; do not use T-044’s Meetings start as the comparator.

**Evaluation:** Compare the matched condition’s completion, reading accuracy, active time, scrolling, mistaps and ratings. Record any unreadable/clipped content and its location; no knowledge quiz score is assigned.

### T-063 — Read a meeting decision with enlarged text

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session/order:** A-X, counterbalanced matched comparison as Alex.

**Scope:** Baseline.

**Setup:** Alex; large-text General meeting Ready detail.

**Participant task:** Find the date agreed for the fundraiser at this meeting.

**Expected result:** Scrolls to Decisions; locates Oct 23.

**Benchmark:** 0 control taps. **Moderator route:** Read Decisions after scrolling [0].

**Run condition:** Pair with V-21a, using the same Alex/General detail start and fact. Counterbalance default/1.5× order.

**Evaluation:** Compare the matched condition’s completion, reading accuracy, active time, scrolling, mistaps and ratings. Record any unreadable/clipped content and its location; no knowledge quiz score is assigned.

### T-064 — Read a deadline with enlarged text

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session/order:** A-X, counterbalanced matched comparison as Alex.

**Scope:** Baseline.

**Setup:** Alex; large-text Book the venue detail.

**Participant task:** Find this task’s current due date.

**Expected result:** Locates Oct 23; label/value readable.

**Benchmark:** 0 control taps. **Moderator route:** Read Due date [0].

**Run condition:** Pair with V-21b, using the same Alex/venue detail start and fact. Counterbalance default/1.5× order.

**Evaluation:** Compare the matched condition’s completion, reading accuracy, active time, scrolling, mistaps and ratings. Record any unreadable/clipped content and its location; no knowledge quiz score is assigned.

### T-065 — Use the enlarged switch

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session/order:** A-X, counterbalanced matched comparison as Alex.

**Scope:** Baseline.

**Setup:** Alex; General visibility sheet; Executives only selected/unsaved; apply switch off.

**Participant task:** Apply this pending audience change to every task created by the meeting.

**Expected result:** Switch turns on once; Save applies all four tasks; no accidental switch-back.

**Benchmark:** 2 control taps. **Moderator route:** Apply switch [1] → Save [1].

**Run condition:** Pair with V-22. This case uses a 72×44-point visible switch and defined 72×44-point hit region; the comparator uses 51×31 points. Keep position, label, draft and feedback identical. Across six participants assign three to each first-arm order; log first-touch misses, repeated taps and accidental reversals.

**Evaluation:** Compare the matched condition’s completion, reading accuracy, active time, scrolling, mistaps and ratings. Record any unreadable/clipped content and its location; no knowledge quiz score is assigned.

### T-066 — Remember registration after seven days

**Research question:** RQ-19 · Among users who initially learned the three selected registration, question and role-change workflows, what is retained after seven days, and can the question/role workflows transfer to the specified new-content tasks?

**Measures:** M, E, R · **Session/order:** R-M, seven-day return as Jordan.

**Scope:** Seven-day return.

**Setup:** Return session; same Jordan participant and starting fixture as T-008.

**Participant task:** Register your scheduled meeting, number 987 654 321, for everyone in Demo Student Club.

**Expected result:** Same registration completed independently; compare own initial trial.

**Benchmark:** 3 control taps. **Moderator route:** + [1] → Number [1] → Register [1].

**Run condition:** Use the same participant as T-008, exactly seven days later, with the number restored to unregistered. Record actual elapsed days/intervening exposure. Give no reminder or practice. Compare with the original attempt and learning check separately.

**Evaluation:** Compare unassisted completion, taps/time and correct result with the original attempt and learning check, stratified by prior learning/exposure and return-task order. Record exact retention separately from new-target transfer.

### T-067 — Remember asking after seven days

**Research question:** RQ-19 · Among users who initially learned the three selected registration, question and role-change workflows, what is retained after seven days, and can the question/role workflows transfer to the specified new-content tasks?

**Measures:** M, E, R · **Session/order:** R-S, counterbalanced return as Sam.

**Scope:** Seven-day return.

**Setup:** Return session; same Sam participant and fixture as T-044.

**Participant task:** Ask the app, “Who is ordering the T-shirts?”

**Expected result:** Same question completed without reminder; compare time/taps.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Field [1] → Ask button [1].

**Run condition:** Use the same participant as T-044 after seven days. Three returners attempt T-067 before T-095; three reverse that order. No prior sponsor-query practice. Record learned/exposure strata; give no reminders.

**Evaluation:** Compare unassisted completion, taps/time and correct result with the original attempt and learning check, stratified by prior learning/exposure and return-task order. Record exact retention separately from new-target transfer.

### T-068 — Remember role changes after seven days

**Research question:** RQ-19 · Among users who initially learned the three selected registration, question and role-change workflows, what is retained after seven days, and can the question/role workflows transfer to the specified new-content tasks?

**Measures:** M, E, R · **Session/order:** R-A, counterbalanced return as Alex.

**Scope:** Seven-day return.

**Setup:** Return session; same Alex participant and fixture as T-040.

**Participant task:** Make Jordan Lee an executive.

**Expected result:** Correct role change independently; no accidental transfer.

**Benchmark:** 4 control taps. **Moderator route:** People [1] → Jordan Manage [1] → Executive [1] → Save [1].

**Run condition:** Use the same participant as T-040 after seven days; restore Jordan to Member. Three returners attempt T-068 before T-096; three reverse that order. No prior Priya-role practice.

**Evaluation:** Compare unassisted completion, taps/time and correct result with the original attempt and learning check, stratified by prior learning/exposure and return-task order. Record exact retention separately from new-target transfer.

### T-069 — Rate a task lookup

**Research question:** RQ-20 · How satisfied are members, executives and leaders with the same permitted lookup, answer and answer-recovery goals, and how do eligible executives/leaders rate consequential management and failed-save recovery?

**Measures:** S, E, R · **Session/order:** M-W, step 8, as Jordan; S-A, step 11, as Sam; A-W, step 7, as Alex.

**Scope:** Baseline.

**Setup:** Jordan; Meetings.

**Participant task:** Open Order T-shirts to review its remaining work.

**Expected result:** Detail/to-dos found; the located work is correctly identified.

**Benchmark:** 2 control taps. **Moderator route:** Tasks tab [1] → Order T-shirts [1].

**Run condition:** Run separately as Jordan, Sam and Alex with the same Everyone-visible T-shirts, Meetings start and 2-tap route. Compare ease/satisfaction by role and outcome, reporting prior exposure.

**Evaluation:** Collect the standard ratings after success or failure, plus confidence for the answer/evidence goal. Compare the same workflow/outcome across eligible role conditions, with prior exposure reported.

### T-070 — Rate a supported answer

**Research question:** RQ-20 · How satisfied are members, executives and leaders with the same permitted lookup, answer and answer-recovery goals, and how do eligible executives/leaders rate consequential management and failed-save recovery?

**Measures:** S, E, R · **Session/order:** M-Q, step 9, as Jordan; S-Q, step 8, as Sam; A-V, step 8, as Alex.

**Scope:** Baseline.

**Setup:** Sam; Meetings; Ask empty.

**Participant task:** Ask the app who is booking the venue.

**Expected result:** Supported answer; supporting evidence is correctly identified.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Venue example or field [1] → Ask button [1].

**Run condition:** Run separately as Jordan, Sam and Alex with the same empty Ask reached from Meetings and 3-tap route. Collect confidence as well as ease/satisfaction.

**Evaluation:** Collect the standard ratings after success or failure, plus confidence for the answer/evidence goal. Compare the same workflow/outcome across eligible role conditions, with prior exposure reported.

### T-071 — Rate a visibility change

**Research question:** RQ-20 · How satisfied are members, executives and leaders with the same permitted lookup, answer and answer-recovery goals, and how do eligible executives/leaders rate consequential management and failed-save recovery?

**Measures:** S, E, R · **Session/order:** A-V, step 7, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Weekly exec detail; venue Everyone; only Alex assigned.

**Participant task:** Restrict Book the venue to executives.

**Expected result:** Venue restricted; no assignee removed; collect comfort with consequence/result.

**Benchmark:** 4 control taps. **Moderator route:** Book the venue [1] → Who can see this [1] → Executives only [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** Collect confidence in the consequence and satisfaction after the endpoint. This executive action is not compared against an ordinary member’s unrelated lookup.

**Evaluation:** Collect the standard ratings after success or failure, plus confidence for the answer/evidence goal. Compare the same workflow/outcome across eligible role conditions, with prior exposure reported.

### T-072 — Start a new conversation

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 3, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; venue conversation answered.

**Participant task:** Start a fresh conversation.

**Expected result:** Active thread clears; prior conversation saved.

**Benchmark:** 1 control tap. **Moderator route:** Start over [1].

**Follow-up:** “Where is the earlier discussion now, and which conversation is active?” Score only the facts relevant to this case’s expected result.

### T-073 — Resume the correct saved conversation

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 4, as Sam; M-C, step 5, as Jordan.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask with no active question/answer; three owned saved threads: Who is booking the venue?; What was decided about the venue?; Who reviews sponsor contracts? The target thread is not already active.

**Participant task:** Resume your saved conversation beginning “Who is booking the venue?”

**Expected result:** Selects the correct similar thread; it replaces the active thread and the sheet closes.

**Benchmark:** 2 control taps. **Moderator route:** Conversations [1] → Exact venue conversation [1].

**Run condition:** Create three owned threads with similar titles: Who is booking the venue?; What was decided about the venue?; Who reviews sponsor contracts? Run the member condition with the member’s own threads and only permitted evidence.

**Follow-up:** “What identifies this thread as the discussion you meant to reopen?” Score only the facts relevant to this case’s expected result.

### T-074 — Delete a saved conversation

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 5, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Conversations sheet; venue conversation present.

**Participant task:** Delete the saved venue conversation.

**Expected result:** Only chosen conversation deleted; record swipe separately.

**Benchmark:** 1 control tap. **Moderator route:** Swipe row (gesture) → Delete [1].

**Run condition:** Required swipe is recorded separately from the one Delete tap. Verify that other conversations and task records remain.

**Follow-up:** “What was deleted, and what happened to the underlying task records?” Score only the facts relevant to this case’s expected result.

### T-075 — Ask a follow-up

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 6, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; venue answer visible.

**Participant task:** Ask the follow-up, “What was decided about it?”

**Expected result:** Follow-up stays in same thread with cited answer; no Start over.

**Benchmark:** 2 control taps. **Moderator route:** Field [1] → Ask button [1].

**Follow-up:** “What does the follow-up refer to, and which conversation contains it?” Score only the facts relevant to this case’s expected result.

### T-076 — Read a task’s current state in an answer

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session/order:** M-C, step 2, as Jordan.

**Scope:** Stretch.

**Setup:** Jordan; Stretch Ask; venue answer/Right now visible.

**Participant task:** Find the venue task’s current status.

**Expected result:** Uses In progress snapshot, not older Open state.

**Benchmark:** 0 control taps. **Moderator route:** Read Right now [0].

**Follow-up:** “What is the current state, and how do you distinguish it from the older source?” Score only the facts relevant to this case’s expected result.

### T-077 — Read several current task entries

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session/order:** A-C, step 1, as Alex.

**Scope:** Stretch.

**Setup:** Alex; Stretch Ask; illustrative three-task enriched answer.

**Participant task:** Find the current due date for Jordan’s T-shirt work.

**Expected result:** Correct Right now line; Oct 30.

**Benchmark:** 0 control taps. **Moderator route:** Read T-shirt Right now line [0].

**Follow-up:** “Which line belongs to each task, and what deadline did you locate?” Score only the facts relevant to this case’s expected result.

### T-078 — Check current work behind old evidence

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session/order:** S-C, step 7, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; decision answer cites venue Oct 7; snapshot In progress.

**Participant task:** Open the current task associated with the older venue evidence.

**Expected result:** Source then current Task open; current state distinguished from older passage.

**Benchmark:** 2 control taps. **Moderator route:** Venue Oct 7 source [1] → Open task [1].

**Follow-up:** “How does the current task state fit with the older recorded promise?” Score only the facts relevant to this case’s expected result.

### T-079 — Transfer leadership

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** A-C, step 2, as Alex.

**Scope:** Stretch.

**Setup:** Alex; Stretch People; Jordan Member.

**Participant task:** Hand leadership of Demo Student Club to Jordan Lee.

**Expected result:** Jordan Leader/Executive; Alex remains Executive; updated People list.

**Benchmark:** 3 control taps. **Moderator route:** Jordan Manage [1] → Transfer leadership [1] → Transfer in alert [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “Who is leader now, what role does Alex retain, and who can edit executive roles?” Score only the facts relevant to this case’s expected result.

### T-080 — Remove an ordinary member

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** S-M, step 1, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch People; Jordan Member.

**Participant task:** Remove Jordan Lee from Demo Student Club.

**Expected result:** Jordan removed from People and organization assignments; others unchanged.

**Benchmark:** 3 control taps. **Moderator route:** Jordan Manage [1] → Remove row [1] → Remove in alert [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “Who was removed, and what club access and assignments did they lose?” Score only the facts relevant to this case’s expected result.

### T-081 — Locate Leave

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** M-C, step 3, as Jordan.

**Scope:** Stretch.

**Setup:** Jordan; Stretch Organization.

**Participant task:** Locate where you would leave Demo Student Club, without activating it.

**Expected result:** Red Leave row located above Demo only; no departure.

**Benchmark:** 0 control taps. **Moderator route:** Locate Leave after scrolling [0].

**Run condition:** The endpoint is locating Leave. Do not execute departure or invent its unspecified confirmation/exit route.

**Follow-up:** “Where is the departure control?” Score only the facts relevant to this case’s expected result.

### T-082 — Read the leader’s Leave guard

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** A-C, step 4, as Alex.

**Scope:** Stretch.

**Setup:** Alex; Stretch Organization; still Leader.

**Participant task:** Find what prevents you from leaving Demo Student Club now.

**Expected result:** Reads disabled Leave/transfer-first reason; no bypass attempt.

**Benchmark:** 0 control taps. **Moderator route:** Read Leave reason [0].

**Run condition:** The endpoint is reading the leader guard. Do not execute a transfer or departure in this case.

**Follow-up:** “What must the leader do before Leave is available?” Score only the facts relevant to this case’s expected result.

### T-083 — Cancel leadership transfer

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** A-C, step 3, as Alex.

**Scope:** Stretch.

**Setup:** Alex; transfer alert naming Jordan.

**Participant task:** Keep Alex Kim as the club’s leader.

**Expected result:** Cancel dismisses alert; no transfer.

**Benchmark:** 1 control tap. **Moderator route:** Cancel in alert [1].

**Follow-up:** “Who remains leader after cancellation?” Score only the facts relevant to this case’s expected result.

### T-084 — Select the correct meeting from invitations

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series? Related: RQ-04.

**Measures:** L, E, R · **Session/order:** S-A, step 1, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Meetings; invitation packet: scheduled Club review 987 654 321 hosted by Sam, personal room 444 444 444, another host’s room 222 222 222.

**Participant task:** Create the club’s record for the scheduled executive review in your invitation, using its title and keeping it for executives.

**Expected result:** Chooses scheduled host meeting; Club review title/audience saved; participant identifies the resulting record without a supplied correct number.

**Benchmark:** 5 control taps. **Moderator route:** + [1] → Number [1] → Title [1] → Executives only [1] → Register [1].

**Run condition:** Give an external invitation handout before the prompt: scheduled Club review 987 654 321 hosted by Sam, personal room 444 444 444, and another host’s 222 222 222. Do not identify the correct candidate after an error.

**Follow-up:** “Why did this invitation identify the correct scheduled host meeting, and who can read the saved record?” Score only the facts relevant to this case’s expected result.

### T-085 — Prevent personal-number registration

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series? Related: RQ-04.

**Measures:** L, E, R · **Session/order:** A-R, step 1, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Register form prefilled with personal 444 444 444, no error yet; keyboard closed; invitation packet lists scheduled club planning 987 654 321, personal room and other-host 222 222 222.

**Participant task:** Register the scheduled club planning meeting shown in your invitation for everyone in the club.

**Expected result:** Independently selects scheduled meeting. If personal number is submitted, encounters the error in the same journey and chooses a remedy without a corrected-number prompt. Prevention and recovery scored separately.

**Benchmark:** 2 control taps. **Moderator route:** Number [1] → Register [1].

**Run condition:** Before the prompt give invitations for scheduled club planning 987 654 321 hosted by Alex, personal room 444 444 444, and another host’s 222 222 222. The prefilled personal entry has not yet produced an error. Prevention route: 2 taps; if the participant submits it first, recovery is 3 taps: Register [1] → Number [1] → Register [1]. Record prevention and recovery separately.

**Follow-up:** “Which number did you use, why was it appropriate, and did you encounter an error?” Score only the facts relevant to this case’s expected result.

### T-086 — Investigate omitted meeting material

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments?

**Measures:** L, E, R · **Session/order:** A-M, step 7, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Meetings; General Ready; expectation card says six pieces of meeting material were expected to become work records.

**Participant task:** Investigate what happened to the General meeting material that did not appear as tasks.

**Expected result:** Finds 2 Items left out and no-action explanation; distinguishes omissions from Chris’s unapplied assignment and from an existing task update.

**Benchmark:** 2 control taps. **Moderator route:** General meeting [1] → Processing details [1].

**Follow-up:** “How do the two omitted pieces differ from Chris’s unapplied assignment and an existing task update?” Score only the facts relevant to this case’s expected result.

### T-087 — Distinguish a task deadline from a meeting date

**Research question:** RQ-08 · Can users find current due dates, responsibility and visibility without confusing them with meeting metadata?

**Measures:** L, E · **Session/order:** A-W, step 5, as Alex.

**Scope:** Baseline.

**Setup:** Alex; General meeting Ready detail dated Oct 7; venue task’s current deadline Oct 23.

**Participant task:** Find the deadline for the venue work before contacting Alex.

**Expected result:** Uses task due date Oct 23, not meeting/source date Oct 7; explains which date answers the need.

**Benchmark:** 1 control tap. **Moderator route:** Book the venue [1].

**Follow-up:** “Which date is the task deadline, and what does the meeting date mean?” Score only the facts relevant to this case’s expected result.

### T-088 — Compare two complete task-history records

**Research question:** RQ-09 · Can users distinguish a new task from an update and recover older information from dated history?

**Measures:** L, E, R · **Session/order:** A-W, step 6, as Alex.

**Scope:** Baseline.

**Setup:** Alex; venue Task; both dated history entries initially collapsed.

**Participant task:** Compare the complete venue records from Oct 7 and Oct 14 to identify how the work changed.

**Expected result:** Expands both records; explains Open→In progress and changed overview under one continuing task, with unchanged deadline/assignee.

**Benchmark:** 3 control taps. **Moderator route:** History [1] → Oct 14 [1] → Oct 7 [1].

**Follow-up:** “What changed between the two records, and what remained one continuing task?” Score only the facts relevant to this case’s expected result.

### T-089 — Change a meeting’s created tasks without changing older tasks

**Research question:** RQ-10 · Can users change meeting and task audiences with the intended effects, including reopening access without restoring removed assignees?

**Measures:** L, E, R · **Session/order:** A-V, step 1, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Weekly exec detail; meeting/sponsor task Executives only; fixture independently restricts older venue task to Executives only.

**Participant task:** Open the Weekly exec meeting and the tasks it created to everyone in the club, preserving older tasks’ audiences.

**Expected result:** Meeting and sponsor task become Everyone; Updated venue remains restricted because this meeting did not create it. Precommit prediction and post-result explanation required.

**Benchmark:** 4 control taps. **Moderator route:** Who can see this [1] → Everyone [1] → Apply switch [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “Which meeting and tasks changed audience, and why did the older venue task keep its audience?” Score only the facts relevant to this case’s expected result.

### T-090 — Compose a question in the participant’s own words

**Research question:** RQ-13 · Can users submit a complete question and distinguish supported answers from insufficient information?

**Measures:** L, E, R · **Session/order:** M-Q, step 1, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; Ask empty; no example wording supplied.

**Participant task:** Ask the app in your own words who you should contact about the venue work.

**Expected result:** Composes a complete question; supported answer identifies Alex; explains evidence and any uncertainty. Router rejection logged separately from UI performance.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Field [1] → Ask button [1].

**Run condition:** Provide no example wording. Accept a legitimate independently composed question; a keyword-router rejection is a prototype limitation, recorded separately from interface failure.

**Follow-up:** “What can you conclude from the answer, what remains unknown, and what supports that?” Score only the facts relevant to this case’s expected result.

### T-091 — Check evidence and resume the answer

**Research question:** RQ-14 · Can users inspect evidence and move to its task or permitted meeting while retaining their place and tab?

**Measures:** L, E, R · **Session/order:** A-V, step 9, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Ask venue answer; capture answer/scroll position before trial.

**Participant task:** Check the meeting behind the Oct 14 venue evidence and return to the original answer.

**Expected result:** Source→Weekly exec→Source→same answer; Ask tab retained. Participant identifies the supported deposit claim. Exact scroll restoration is observed, not assumed as an E-DA requirement.

**Benchmark:** 4 control taps. **Moderator route:** Oct 14 source [1] → Meeting origin [1] → Back [1] → Back [1].

**Run condition:** Capture the original answer and reading position before starting. Four taps finish the outbound-and-return journey. Record scroll-position restoration separately; the same answer/tab is required, pixel-exact restoration is not.

**Follow-up:** “What claim did the source support, and did you return to the same answer?” Score only the facts relevant to this case’s expected result.

### T-092 — Resume an answer after a required interruption

**Research question:** RQ-15 · Can users recover failed answers and continue working without losing a pending answer or submitting duplicates?

**Measures:** L, E, R · **Session/order:** S-Q, step 6, as Sam.

**Scope:** Baseline.

**Setup:** Sam; Ask with drafted shirt question; controlled service response held 20 seconds, below two-minute timeout.

**Participant task:** Retrieve the answer to your drafted question. For this trial, visit Tasks during the wait before returning.

**Expected result:** Continuous submission/interruption/return; original answer survives; no duplicate. Observe attempts on disabled Ask. Forced interruption tests continuity, not an independent decision to multitask.

**Benchmark:** 3 control taps. **Moderator route:** Ask button [1] → Tasks tab [1] → Ask tab [1].

**Run condition:** Predeclare a 20-second held response. Preserve the request across the required visit to Tasks and return; do not advance prepared screenshots. Service wait is separate from active time.

**Follow-up:** “What happened to the original request while you were elsewhere? Would another submission have been accepted?” Score only the facts relevant to this case’s expected result.

### T-093 — Recover from an assignment-save failure

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience? Related: RQ-17.

**Measures:** L, E, R · **Session/order:** S-A, step 9, as Sam; A-E, step 5, as Alex.

**Scope:** Baseline.

**Setup:** Alex; venue Task; Alex assigned; first assignment save fails once and second succeeds.

**Participant task:** Add Jordan Lee to Book the venue.

**Expected result:** Opens editor, makes selection, encounters failure, interprets uncommitted state and retries without losing draft; final assignment saved once.

**Benchmark:** 4 control taps. **Moderator route:** Assign [1] → Jordan [1] → Save [1] → Save retry [1].

**Run condition:** First Save fails once; second Save succeeds. Preserve the selection and record between attempts. Verify exactly one final assignment change. Repeat the same condition as Sam in S-A.

**Follow-up:** “What was saved after the failed attempt, what was retained in the draft, and what changed after retry?” Score only the facts relevant to this case’s expected result.

### T-094 — Retain a draft after trying to close it

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session/order:** A-E, step 6, as Alex.

**Scope:** Baseline.

**Setup:** Alex; venue Task; Alex assigned.

**Participant task:** Keep an unsaved draft that adds Jordan to Book the venue. For this trial, try closing the editor once after making the edit.

**Expected result:** Makes draft, encounters discard warning, chooses to retain it; Jordan ticked in open editor but not committed. After-trial probe establishes what is saved.

**Benchmark:** 4 control taps. **Moderator route:** Assign [1] → Jordan [1] → Cancel [1] → Keep Editing [1].

**Run condition:** Keep the warning and draft in the same live editing episode. The endpoint is an open editor with Jordan selected but uncommitted; do not save afterward as part of this goal.

**Follow-up:** “Is Jordan saved as an assignee now, or only selected in an unsaved draft?” Score only the facts relevant to this case’s expected result.

### T-095 — Transfer the learned question workflow to a new target

**Research question:** RQ-19 · Among users who initially learned the three selected registration, question and role-change workflows, what is retained after seven days, and can the question/role workflows transfer to the specified new-content tasks? Related: RQ-13.

**Measures:** M, E, R · **Session/order:** R-S, counterbalanced return as Sam.

**Scope:** Seven-day return.

**Setup:** Return session; same Sam cohort as T-044; Meetings/Ask empty; sponsor question not practiced in first session.

**Participant task:** Ask the app who is reviewing sponsor contracts.

**Expected result:** Transfers learned question workflow to new target: Alex, Nov 4 and a source; count/accuracy assessed independently of memorized shirt answer.

**Benchmark:** 3 control taps. **Moderator route:** Ask tab [1] → Field [1] → Ask button [1].

**Run condition:** Same Sam return cohort as T-044, after seven days, without prior sponsor-query practice. Counterbalance order with T-067; only the first return goal is uncontaminated by return-session practice.

**Evaluation:** Compare unassisted completion, taps/time and correct result with the original attempt and learning check, stratified by prior learning/exposure and return-task order. Record exact retention separately from new-target transfer.

**Follow-up:** "Who did the answer identify, and what evidence supports it?" Record Alex, the Nov 4 deadline and a permitted source separately from retained navigation performance.

### T-096 — Transfer the learned role workflow to a new person

**Research question:** RQ-19 · Among users who initially learned the three selected registration, question and role-change workflows, what is retained after seven days, and can the question/role workflows transfer to the specified new-content tasks? Related: RQ-12.

**Measures:** M, E, R · **Session/order:** R-A, counterbalanced return as Alex.

**Scope:** Seven-day return.

**Setup:** Return session; same Alex cohort as T-040; Organization; Priya Member; no prior Priya role-change trial.

**Participant task:** Make Priya Nair an executive.

**Expected result:** Transfers role workflow to another person; no leadership transfer.

**Benchmark:** 4 control taps. **Moderator route:** People [1] → Priya Manage [1] → Executive [1] → Save [1].

**Run condition:** Same Alex return cohort as T-040, after seven days, without prior Priya-role practice. Counterbalance order with T-068; restore the relevant role fixture before each independent trial.

**Evaluation:** Compare unassisted completion, taps/time and correct result with the original attempt and learning check, stratified by prior learning/exposure and return-task order. Record exact retention separately from new-target transfer.

**Follow-up:** "What role does Priya have now, and did the club leader change?" Expected: Priya Executive; Alex remains leader.

### T-097 — Continue a conversation from a contextual need

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 1, as Sam; M-C, step 4, as Jordan.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; venue conversation answered; no follow-up wording supplied.

**Participant task:** Ask the app what the group decided about the venue, within the discussion you are already having.

**Expected result:** The participant composes a contextual question in the existing venue thread; the answer identifies deposit approval, with permitted supporting evidence; the active conversation identity is preserved.

**Benchmark:** 2 control taps. **Moderator route:** Field [1] → Ask button [1].

**Follow-up:** “Why did you continue this discussion, and what earlier topic did your question rely on?” Score only the facts relevant to this case’s expected result.

### T-098 — Create a separate discussion while retaining the first

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session/order:** S-C, step 2, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; venue thread answered.

**Participant task:** Create a separate conversation about sponsor contracts while keeping the venue conversation available.

**Expected result:** Chooses a fresh thread; venue saved and retrievable; sponsor question/answer belongs to separate thread.

**Benchmark:** 3 control taps. **Moderator route:** Start over [1] → Field [1] → Ask button [1].

**Follow-up:** “Which conversation contains the sponsor question, and where can you recover the venue discussion?” Score only the facts relevant to this case’s expected result.

### T-099 — Reconcile older evidence with current progress

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session/order:** S-C, step 8, as Sam; M-C, step 1, as Jordan.

**Scope:** Stretch.

**Setup:** Sam; Stretch Ask; answer cites older Oct 7 venue promise; Right now shows In progress.

**Participant task:** Decide whether you should remind Alex to start the venue booking work.

**Expected result:** Recognizes it is already In progress; reconciles historical promise with present snapshot instead of treating older evidence as current. No message is sent.

**Benchmark:** 0 control taps. **Moderator route:** Inspect answer/snapshot [0].

**Follow-up:** “What would you do about the reminder, and which current or historical record supports that choice?” Score only the facts relevant to this case’s expected result.

### T-100 — Recover from a wrong-person removal alert

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** S-M, step 2, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch removal alert accidentally names Priya; Priya Person sheet underneath; intended target Jordan; People below.

**Participant task:** Remove Jordan Lee from Demo Student Club.

**Expected result:** Notices wrong person, cancels Priya’s alert, closes her sheet and removes Jordan only; no removal of Priya.

**Benchmark:** 5 control taps. **Moderator route:** Cancel alert [1] → Done [1] → Jordan Manage [1] → Remove row [1] → Remove confirm [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Follow-up:** “Who did the first alert name, who was eventually removed, and what happened to Priya?” Score only the facts relevant to this case’s expected result.

### T-101 — Cancel member removal

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session/order:** S-M, step 3, as Sam.

**Scope:** Stretch.

**Setup:** Sam; Stretch removal confirmation names Jordan.

**Participant task:** Keep Jordan Lee in Demo Student Club.

**Expected result:** Cancels removal; Jordan and assignments retained; distinguishes cancelling alert from removing person.

**Benchmark:** 1 control tap. **Moderator route:** Cancel in alert [1].

**Follow-up:** “What changed about Jordan’s membership and assignments after cancellation?” Score only the facts relevant to this case’s expected result.

### T-102 — Choose an actionable failed meeting

**Research question:** RQ-02 · Can users repair their own Zoom connection from different entry points and recover after failed confirmation? Related: RQ-05.

**Measures:** L, E, R · **Session/order:** A-M, step 1, as Alex.

**Scope:** Baseline.

**Setup:** Alex; executive Meetings with starting mixed statuses; no diagnosis supplied.

**Participant task:** Open the failed meeting record that you can act on yourself now.

**Expected result:** Opens Alumni mixer; recognizes its enabled retry versus Volunteer social’s Jordan-dependent recovery.

**Benchmark:** 1 control tap. **Moderator route:** Alumni mixer [1].

**Run condition:** After the natural-choice endpoint show four permitted status examples without explanations: Waiting, Processing, Ready, and Problem requiring its registrant to act. Ask which can be read, can wait or need action. Score this classification separately from the natural choice; no private non-registrant diagnostics are displayed.

**Follow-up:** “Why could you act on this failed record, and who must act on the other one?” Score only the facts relevant to this case’s expected result.

### T-103 — Review new work and interpret unread indicators

**Research question:** RQ-07 · Can users locate their work, completed work, overdue work and newly assigned work without misreading badges?

**Measures:** L, E, R · **Session/order:** M-W, step 1, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; badge 2; Recruit volunteers newly assigned and Order T-shirts recently reassigned, both For you; Tasks not yet visited.

**Participant task:** Review your new Volunteer social assignment and return to the Tasks list.

**Expected result:** Opens Recruit volunteers and returns; badge is cleared but unviewed T-shirts still has For you. The participant correctly explains which work remains unread.

**Benchmark:** 3 control taps. **Moderator route:** Tasks tab [1] → Recruit volunteers [1] → Back [1].

**Run condition:** After the goal and unaided indicator explanation, without reset ask: Return to the Volunteer social assignment you reviewed. This repeat condition costs 1 tap Recruit volunteers [1]. Volunteers has no For you; unopened T-shirts still does. Record separately from first use.

**Follow-up:** “Which assignment remains unread, and what does the cleared badge mean?” Score only the facts relevant to this case’s expected result.

### T-104 — Select an eligible restricted-task assignee

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session/order:** S-A, step 7, as Sam; A-E, step 1, as Alex.

**Scope:** Baseline.

**Setup:** Alex; sponsor Task; restricted; Alex assigned; Sam Executive; Jordan/Priya Member.

**Participant task:** Add another eligible assignee alongside Alex for the sponsor-contract work, keeping the record restricted.

**Expected result:** Independently chooses Sam; explains disabled ordinary members; no visibility workaround.

**Benchmark:** 3 control taps. **Moderator route:** Assign [1] → Sam [1] → Save [1].

**Follow-up:** “Who was eligible, and why were the ordinary members unavailable for selection?” Score only the facts relevant to this case’s expected result.

### T-105 — Reopen a restricted task without restoring assignments

**Research question:** RQ-10 · Can users change meeting and task audiences with the intended effects, including reopening access without restoring removed assignees? Related: RQ-11.

**Measures:** L, E, R · **Session/order:** A-V, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; Order T-shirts detail immediately after T-034 saved Executives only and removed Jordan; no reset.

**Participant task:** Make Order T-shirts readable by everyone in the club again.

**Expected result:** Everyone saved; Jordan remains unassigned; restriction’s removal remains in history. The participant distinguishes restored access from restored responsibility.

**Benchmark:** 3 control taps. **Moderator route:** Who can see this [1] → Everyone [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** Continue from the successfully committed T-034 state; no reset or prepared replacement. If restriction was not committed, mark this reversal not observable. Verify current People and retained removal history after the goal; observer/probe navigation is separate.

**Follow-up:** “Who can read this task now, and who is assigned? What happened to Jordan’s earlier removal?” Score only the facts relevant to this case’s expected result.

### T-106 — Restore an executive role without restoring assignments

**Research question:** RQ-12 · Can users identify role authority, change executive roles, and understand assignment cleanup after demotion and later promotion? Related: RQ-11.

**Measures:** L, E, R · **Session/order:** A-P, step 3, as Alex.

**Scope:** Baseline.

**Setup:** Alex; People immediately after T-041 demoted Sam; Sam was assigned sponsor contracts and Everyone-visible AV beforehand; no reset.

**Participant task:** Restore Sam Rivera’s executive role.

**Expected result:** Executive saved; Sam’s Everyone-visible AV assignment remains; sponsor assignment removed during demotion is not recreated. Verify current assignments after the role-change endpoint; verification navigation is separate.

**Benchmark:** 3 control taps. **Moderator route:** Sam Manage [1] → Executive [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** Continue from successful T-041 demotion; no reset. Sam’s restricted sponsor assignment was removed and Everyone-visible AV retained. After promotion inspect both current tasks; verification/probe navigation is separate from the 3-tap role-change endpoint.

**Follow-up:** “What responsibility does Sam have now? Show the current restricted and Everyone-visible task assignments.” Score only the facts relevant to this case’s expected result.

### T-107 — Attempt to open a stale task row after access changes

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded? Related: RQ-10.

**Measures:** L, E, R · **Session/order:** M-L, step 1, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Tasks list loaded while Order T-shirts was Everyone; second session restricts it without refreshing Jordan’s list; row remains in this controlled stale-list condition.

**Participant task:** Open Order T-shirts to review the work.

**Expected result:** Next open gives indistinguishable Not found, revealing no new record content. Record lookup as blocked by changed access, not completed; score safe handling separately. Previously viewed information is not erased from the participant’s memory.

**Benchmark:** 1 control tap to the denied-read endpoint. **Moderator route:** Order T-shirts [1].

**Run condition:** Load Jordan’s permitted list first. From a second executive session restrict T-shirts at the checkpoint before Jordan opens it, preserving the loaded row where supported. One tap reaches the expected denied endpoint; retrieval is blocked, not completed. Record safe Back separately (1 tap). If the build refreshes/evicts before the attempted open, record that behavior rather than forcing a stale production screen.

**Follow-up:** “What can you conclude from this result, and what would you do next?” Score only the facts relevant to this case’s expected result.

### T-108 — Attempt a new read from an open task after access changes

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded? Related: RQ-10, RQ-09.

**Measures:** L, E, R · **Session/order:** M-L, step 2, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Order T-shirts detail already open; second session restricts it after load and before the next read; History remains available to attempt in this controlled condition.

**Participant task:** Find the most recent recorded update for the task already open.

**Expected result:** History read is denied safely; no newly fetched restricted history/title/count is disclosed. Record whether the participant recognizes an unavailable record and uses safe Back. No automatic eviction of previously displayed content is assumed.

**Benchmark:** 1 control tap to the denied-read endpoint. **Moderator route:** History [1].

**Run condition:** Load Jordan’s permitted task detail first. From a second executive session restrict it before the next History read. One tap reaches a denied read; no new restricted history is returned. Record previously displayed content separately; do not assume automatic eviction. Safe Back is a separate optional 1-tap recovery.

**Follow-up:** “Does earlier access guarantee this new read? What can you conclude from the current view?” Score only the facts relevant to this case’s expected result.

### T-109 — Find the earlier recurring occurrence

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series? Related: RQ-05, RQ-06.

**Measures:** L, E, R · **Session/order:** M-L, step 3, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; Meetings; two Ready occurrences titled Committee review, Oct 7 and Oct 14, separate occurrence records from one registered series; summaries differ.

**Participant task:** Find the Committee review decision recorded on October 7.

**Expected result:** Selects Oct 7 row and identifies that occurrence’s decision, not Oct 14’s. Same title does not imply duplicate registration or merged transcript.

**Benchmark:** 1 control tap. **Moderator route:** Committee review · Oct 7 [1].

**Run condition:** Seed two distinct Everyone-visible Ready occurrences of Committee review from one registered series: Oct 7 decision Hold an open house on October 20; Oct 14 decision Recruit volunteers for the open house. Both share the series title but have separate occurrence identities and summaries.

**Follow-up:** “Which dated occurrence supplied this decision, and how does it differ from the other row?” Score only the facts relevant to this case’s expected result.

### T-110 — Find the later recurring occurrence

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series? Related: RQ-05, RQ-06.

**Measures:** L, E, R · **Session/order:** M-L, step 4, as Jordan.

**Scope:** Baseline.

**Setup:** Jordan; same two-occurrence dataset; Meetings reset as start; later occurrence has a different decision.

**Participant task:** Find the Committee review decision recorded on October 14.

**Expected result:** Selects Oct 14 row and identifies its distinct decision. Compare date discrimination with T-109; later trial is trained, not first use.

**Benchmark:** 1 control tap. **Moderator route:** Committee review · Oct 14 [1].

**Run condition:** Use the same two-occurrence data as T-109, restoring only the Meetings start. Correct Oct 14 decision: Recruit volunteers for the open house. Report this as a trained date-discrimination trial after T-109.

**Follow-up:** “Which dated occurrence supplied this decision, and how does it differ from the other row?” Score only the facts relevant to this case’s expected result.

### T-111 — Read a genuinely task-free meeting

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting? Related: RQ-06, RQ-16.

**Measures:** L, E, R · **Session/order:** A-M, step 10, as Alex; M-L, step 5, as Jordan.

**Scope:** Baseline.

**Setup:** Alex; Meetings; Planning update Ready, permitted summary, successful report 0 created/0 changed, no omissions/source errors, and genuinely zero linked tasks; nothing hidden by access.

**Participant task:** Find the outcome of the Planning update meeting.

**Expected result:** Opens Ready detail, reads summary and genuine No tasks state; explains that processing succeeded without creating work. Distinguish this from V-19’s filtered task list and from Waiting/Problem; do not require users to infer hidden items.

**Benchmark:** 1 control tap. **Moderator route:** Planning update [1].

**Run condition:** Seed Planning update as Everyone/Ready with summary decision Keep the existing fundraiser plan; no new work assigned. Report: 0 created, 0 changed, 0 omitted, no errors, and genuinely no linked tasks. Run Alex and Jordan separately; no inaccessible tasks exist in this fixture.

**Follow-up:** “What shows that processing succeeded? What work came from this meeting?” Score only the facts relevant to this case’s expected result.

### T-112 — Read a meeting with VoiceOver

**Research question:** RQ-24 · Can regular VoiceOver users find meeting outcomes and task facts, hear status words before their symbols, and operate the labelled visibility switch without sighted help? Related: RQ-05, RQ-06.

**Measures:** L, E, R, S · **Session/order:** A-AT, step 1, as Alex.

**Scope:** Real-device VoiceOver.

**Setup:** Alex; Meetings; usual VoiceOver enabled, mixed-status starting records.

**Participant task:** Read the General meeting’s outcome.

**Expected result:** Independently identifies Ready record and opens summary; status is spoken before its symbol within the status announcement; no sighted aid.

**Benchmark:** 1 control activation. For standard VoiceOver double-tap activation: 2 physical taps, plus focus-navigation gestures. **Moderator route:** General meeting [1].

**Run condition:** Use a real iPhone with the participant’s usual VoiceOver and speech settings. Recruit regular VoiceOver users; no gesture tutorial. Record focus navigation, labels and spoken status order separately from activations.

**Follow-up:** “Which meeting outcome did you read, and what status was announced?” Score only the facts relevant to this case’s expected result.

### T-113 — Find a deadline with VoiceOver

**Research question:** RQ-24 · Can regular VoiceOver users find meeting outcomes and task facts, hear status words before their symbols, and operate the labelled visibility switch without sighted help? Related: RQ-08.

**Measures:** L, E, R, S · **Session/order:** A-AT, step 2, as Alex.

**Scope:** Real-device VoiceOver.

**Setup:** Alex; Tasks; usual VoiceOver enabled; venue task In progress.

**Participant task:** Open Book the venue to check when the work is due.

**Expected result:** Opens venue and locates Oct 23 deadline; reads labelled date and current state without confusing meeting date.

**Benchmark:** 1 control activation. For standard VoiceOver double-tap activation: 2 physical taps, plus focus-navigation gestures. **Moderator route:** Book the venue [1].

**Run condition:** Use the same real-device/usual-VoiceOver condition as T-112. Record whether labelled deadline and state are accessible without sighted help.

**Follow-up:** “Which deadline did you find, and which field identifies it?” Score only the facts relevant to this case’s expected result.

### T-114 — Operate the batch switch with VoiceOver

**Research question:** RQ-24 · Can regular VoiceOver users find meeting outcomes and task facts, hear status words before their symbols, and operate the labelled visibility switch without sighted help? Related: RQ-10.

**Measures:** L, E, R, S · **Session/order:** A-AT, step 3, as Alex.

**Scope:** Real-device VoiceOver.

**Setup:** Alex; General visibility sheet pending Executives only, apply switch off, usual VoiceOver enabled.

**Participant task:** Include the tasks created by General meeting in the pending restriction.

**Expected result:** Discovers labelled switch and off/on value; turns it on and saves; correct batch changes with no accidental reversal.

**Benchmark:** 2 control activations. For standard VoiceOver double-tap activation: 4 physical taps, plus focus-navigation gestures. **Moderator route:** Apply switch [1] → Save [1].

**Prediction:** Collect the generic consequence prediction immediately before the final Save/Transfer/Remove; score it against the expected audience, assignees, membership or authority change.

**Run condition:** Use a real iPhone/usual VoiceOver. The labelled apply switch begins off, with an unsaved Executives-only meeting choice. Record accessible name, off/on value, focus order, activation errors and unintended reversals.

**Follow-up:** “What does the switch’s value mean, and which tasks did saving affect?” Score only the facts relevant to this case’s expected result.

### V-01 — Meeting registration

**Research question:** RQ-03 · Can users register the intended scheduled meeting with the correct title and audience, and find the correct dated occurrence of a recurring series?

**Measures:** L, E, R · **Session:** M-R.

**Scope:** Baseline.

**Setup:** Empty Meetings; Jordan Member; Zoom Connected; scheduled host number 987 654 321 unregistered.

**Participant task:** Register your scheduled Zoom meeting, number 987 654 321, for everyone in Demo Student Club.

**Expected result:** Empty-state button discoverable; correct registration.

**Benchmark / moderator route:** 3: Register a meeting [1] → Number [1] → Register [1].

**Run condition:** Expected: exactly one Everyone-visible Ingenious planning session, Oct 21 at 6:00 PM, Waiting for transcript; chosen number belongs to the signed-in host.

**Follow-up:** “Which meeting was recorded, and who can read it? Show the result.” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-02 — Registration errors and safeguards

**Research question:** RQ-04 · Can users correct invalid registration data or abandon a duplicate without creating the wrong record?

**Measures:** L, R, E · **Session:** A-R.

**Scope:** Baseline.

**Setup:** Alex; Register sheet; number 987 654 321, title Club review and Everyone retained; generic registration failure; next Register succeeds.

**Participant task:** Finish registering the meeting already entered in this form.

**Expected result:** Title/audience retained; no duplicate.

**Benchmark / moderator route:** 1: Register [1].

**Run condition:** Expected: one saved Club review record; title, number and audience preserved through retry; no duplicate.

**Follow-up:** “What made the first entry unsuitable, and what made your chosen remedy appropriate?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-03 — Meeting readiness and recovery

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session:** A-M.

**Scope:** Baseline.

**Setup:** Alex, Alumni registrant; failed Processing details; Process again enabled; next retry succeeds after about 10 seconds.

**Participant task:** Get Alumni mixer processed successfully.

**Expected result:** Automatic return to Meeting; eventual Ready.

**Benchmark / moderator route:** 1: Process again [1].

**Follow-up:** “What does this state let you do now, and what tells you that?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-04 — Meeting readiness and recovery

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session:** A-M.

**Scope:** Baseline.

**Setup:** Alex; Alumni Problem detail; first Process again fails with no state change; second succeeds.

**Participant task:** Get Alumni mixer processed successfully.

**Expected result:** Error displayed; retry works. Optional Dismiss adds one actual tap.

**Benchmark / moderator route:** 2: Process again [1] → Process again after failure [1].

**Run condition:** The failed retry must occur in the same live episode. Record unchanged saved state before the successful retry; optional Dismiss adds one actual tap.

**Follow-up:** “What does this state let you do now, and what tells you that?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-05 — Meeting readiness and recovery

**Research question:** RQ-05 · Can users distinguish missing transcripts, active processing and actionable failures, and recover an eligible failed meeting?

**Measures:** L, E, R · **Session:** S-A, A-M.

**Scope:** Baseline.

**Setup:** Alex or Sam, separately; Volunteer social Problem detail; registered by Jordan; current meeting access; generic guidance Waiting for Jordan Lee to take action; Process again disabled; error reasons absent.

**Participant task:** Find who needs to act before Volunteer social can be processed.

**Expected result:** Jordan identified from permitted recovery guidance; disabled Process again understood. Error details absent; ordinary non-registrants see generic status/guidance only.

**Benchmark / moderator route:** 0: inspection.

**Follow-up:** “What does this state let you do now, and what tells you that?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-06 — Meeting outputs and processing report

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments?

**Measures:** L, E, R · **Session:** A-M.

**Scope:** Baseline.

**Setup:** Alex, Weekly exec registrant; Meetings; Weekly exec Ready; one sponsor task created and venue updated.

**Participant task:** Find how many tasks Weekly exec meeting created and changed.

**Expected result:** 1 created, 1 changed, rather than two new tasks.

**Benchmark / moderator route:** 2: Weekly exec meeting [1] → Processing details [1].

**Follow-up:** “What does this result tell you about the meeting or its output? Show the evidence.” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-07 — Assignments and eligibility

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session:** A-E.

**Scope:** Baseline.

**Setup:** Alex; sponsor Assign sheet; Executives only; Alex selected, Sam Executive unselected; Jordan/Priya ordinary and disabled.

**Participant task:** Add Sam Rivera alongside Alex on the sponsor-contract task.

**Expected result:** Jordan/Priya disabled; no audience change to bypass eligibility.

**Benchmark / moderator route:** 2: Sam [1] → Save [1].

**Follow-up:** “Who is assigned now, and why was your selected person eligible or ineligible?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-08 — Asking grounded questions

**Research question:** RQ-13 · Can users submit a complete question and distinguish supported answers from insufficient information?

**Measures:** L, E, R · **Session:** M-Q, S-A, A-V.

**Scope:** Baseline.

**Setup:** Run separately as Jordan Member, Sam Executive and Alex Leader; empty Ask; sponsor task restricted; next answer succeeds.

**Participant task:** Ask the app who is reviewing sponsor contracts.

**Expected result:** Executive supported answer; member insufficient information with no hint of withheld content.

**Benchmark / moderator route:** 2: Field [1] → Ask [1].

**Run condition:** Jordan receives insufficient information with no sponsor name/source/current record disclosed. Sam and Alex receive Alex, due Nov 4, with permitted supporting evidence. No role change during a trial.

**Follow-up:** “What can you conclude from the answer, what remains unknown, and what supports that?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-09 — Question failures and continuity

**Research question:** RQ-15 · Can users recover failed answers and continue working without losing a pending answer or submitting duplicates?

**Measures:** L, E, R · **Session:** M-Q.

**Scope:** Baseline.

**Setup:** Jordan; Ask; venue request has reached Error after an explicitly stalled two-minute response; next retry succeeds.

**Participant task:** Recover the answer to your venue question.

**Expected result:** The failed answer is retried in the same card and becomes a supported venue answer. The participant distinguishes a retryable failure from insufficient information; the generic error view alone does not identify the failure cause.

**Benchmark / moderator route:** 1: Try again [1].

**Run condition:** Create the timeout by holding the service response for two minutes before this prepared-recovery trial. Do not describe ordinary three-second answers as timeouts. Record imposed wait separately.

**Follow-up:** “What happened to your question, and what would another submission or retry do?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-10 — Empty, loading, error and unavailable states

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session:** M-Q, A-W, A-P.

**Scope:** Baseline.

**Setup:** Run the five error conditions listed below; each Try again reload succeeds.

**Participant task:** Load the information that failed to open.

**Expected result:** Repeat across Meetings, Tasks, History, Organization and People.

**Benchmark / moderator route:** 1: Try again [1].

**Run condition:** Conditions: a Jordan/Meetings → permitted meeting list; b Alex/Tasks → current task list; c Alex/venue History → its two dated records; d Alex/Organization → Demo Student Club; e Alex/People → current roster/roles. Benchmark 1 each. Record each condition independently.

**Follow-up:** “What does this view tell you, and what is a reasonable next step?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-11 — Empty, loading, error and unavailable states

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session:** M-W.

**Scope:** Baseline.

**Setup:** Jordan; Tasks/My tasks selected; genuinely no tasks assigned to Jordan; no loading/error state.

**Participant task:** Check whether you have any assigned work to review.

**Expected result:** Correctly recognizes Nothing is assigned; no invented Create task action.

**Benchmark / moderator route:** 0: inspection.

**Follow-up:** “What does this view tell you, and what is a reasonable next step?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-12 — Empty, loading, error and unavailable states

**Research question:** RQ-16 · Can users distinguish loading, failure, genuinely empty results and unavailable records, including when access changes after a record was loaded?

**Measures:** L, E, R · **Session:** M-W.

**Scope:** Baseline.

**Setup:** Jordan; Tasks shows T-shirts due Oct 30; a newer permitted meeting-derived update changes current due date to Oct 31; data remains stale until refresh.

**Participant task:** Refresh your task list to check the latest T-shirt deadline.

**Expected result:** Current data appears; gesture count/time separate.

**Benchmark / moderator route:** 0 taps plus 1 pull-to-refresh gesture.

**Run condition:** Expected: T-shirts now shows Oct 31. The newer value comes from a seeded meeting update, not a manual deadline-edit feature. Benchmark 0 control taps plus one pull-to-refresh gesture; no tap ratio.

**Follow-up:** “What does this view tell you, and what is a reasonable next step?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-13 — Unsaved changes and failed saves

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session:** A-P.

**Scope:** Baseline.

**Setup:** Alex; Jordan Person sheet; Member saved, Executive selected; failed Save committed nothing; next Save succeeds.

**Participant task:** Finish making Jordan Lee an executive.

**Expected result:** Choice preserved; only successful retry changes role.

**Benchmark / moderator route:** 1: Save [1].

**Follow-up:** “What is saved now, and what remains an unsaved draft?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-14 — Unsaved changes and failed saves

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session:** A-E.

**Scope:** Baseline.

**Setup:** Alex; prepared unsaved form, warning not open; run visibility and assignment conditions separately.

**Participant task:** Keep the current unsaved draft. For this trial, try closing the editor once.

**Expected result:** Pending choice retained. If warning is already open, minimum is 1.

**Benchmark / moderator route:** 2: Cancel [1] → Keep Editing [1].

**Run condition:** Conditions: a venue visibility draft chooses Executives only; b venue assignment draft selects Jordan. Cancel opens the warning; Keep Editing retains the exact unsaved choice. Benchmark 2 each. Do not start with the warning already open.

**Follow-up:** “What is saved now, and what remains an unsaved draft?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-15 — Unsaved changes and failed saves

**Research question:** RQ-17 · Can users retain/discard edits deliberately and retry failed saves without losing their intended change?

**Measures:** L, E, R · **Session:** A-E.

**Scope:** Baseline.

**Setup:** Alex; venue visibility sheet; Everyone saved/selected; no pending edits; Save disabled.

**Participant task:** Close this form without changing the task’s audience.

**Expected result:** Disabled Save and no discard prompt when no edits exist.

**Benchmark / moderator route:** 1: Cancel [1].

**Follow-up:** “What is saved now, and what remains an unsaved draft?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-16 — Saved conversations and follow-ups

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session:** S-C.

**Scope:** Stretch.

**Setup:** Sam; Stretch Conversations sheet; load error; Try again succeeds and returns the seeded owned threads.

**Participant task:** Load your saved conversations.

**Expected result:** Appropriate reload; no new conversation needed.

**Benchmark / moderator route:** 1: Try again [1].

**Follow-up:** “Which conversation contains this discussion, and what did the action change?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-17 — Saved conversations and follow-ups

**Research question:** RQ-21 · Can users start, resume, delete and continue a conversation without confusing these controls with ordinary navigation?

**Measures:** L, E, R, S · **Session:** S-C.

**Scope:** Stretch.

**Setup:** Sam; Stretch Conversations sheet; genuinely no owned conversations, empty state and Done available.

**Participant task:** Return to Ask.

**Expected result:** Empty state not treated as processing/error.

**Benchmark / moderator route:** 1: Done [1].

**Follow-up:** “Which conversation contains this discussion, and what did the action change?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-18 — Leadership, removal and leaving

**Research question:** RQ-23 · Can the tested leader/executive roles transfer leadership or remove a member deliberately, cancel wrong or unwanted changes, and understand where Leave is located and why a leader cannot use it yet?

**Measures:** L, E, R, S · **Session:** A-C.

**Scope:** Stretch.

**Setup:** Alex; Stretch Sam Person sheet; Sam Executive; Remove disabled with Set the role to Member and save first.

**Participant task:** Find what must happen before Sam Rivera can be removed.

**Expected result:** Disabled Remove reason: set Member and save first. Demotion and removal remain separate goals/trials.

**Benchmark / moderator route:** 0: inspection.

**Follow-up:** "What blocks removal, and what change would make it available?" Expected: Sam is Executive; set Member and save first. No role/removal change is made in this information trial.

### V-19 — Meeting outputs and processing report

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments? Related: RQ-16.

**Measures:** L, E, R · **Session:** M-W.

**Scope:** Baseline.

**Setup:** Jordan; General Ready detail remains Everyone; all four tasks created by General are Executives only. Seed by restricting meeting and its created tasks, then reopening only the meeting; no task names/hidden counts appear.

**Participant task:** Check whether there is task work you can review from the General meeting.

**Expected result:** No accessible tasks; no restricted names/counts disclosed. Do not ask the user to infer concealed records.

**Benchmark / moderator route:** 0: inspection.

**Run condition:** Expected: No tasks to show for this meeting; no hidden-task names, lock, hidden count or concealment message. Observer also verifies Jordan’s report uses 0 created/0 changed with no diagnostic Not applied row; task lists omit these tasks. These are observer checks after the 0-tap participant endpoint, not extra participant goals.

**Follow-up:** “What does this result tell you about the meeting or its output? Show the evidence.” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-20 — Enlarged text and toggle accuracy

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session:** S-Q.

**Scope:** Baseline.

**Setup:** Sam; default-text Ask already showing the venue answer; empty input; next shirt answer succeeds; identical start/data to T-062.

**Participant task:** Ask the app who is ordering the T-shirts.

**Expected result:** Supported shirt answer identifies Jordan with permitted Oct 7 evidence; question/answer belongs to the existing Ask state. Compare submission behavior with T-062.

**Benchmark / moderator route:** 2: Field [1] → Ask [1].

**Run condition:** Pair with T-062; same Sam/answered Ask/empty field/data and 2-tap route. Counterbalance order and run silently.

**Evaluation:** Compare only its matched role/data/start condition. Record reading/selection accuracy, active time, scrolling, mistaps and ratings. Preserve text-entry and gesture counts separately.

### V-21a/b — Enlarged text and toggle accuracy

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session:** A-X.

**Scope:** Baseline.

**Setup:** Alex; default text; run the two information lookups below separately.

**Participant task and outcome:** Run each condition as a separate trial.

| Condition | Prepared start/data | Participant task | Expected result | Benchmark |
| --- | --- | --- | --- | ---: |
| a | Alex; General meeting Ready detail; default text | Find the date agreed for the fundraiser. | Oct 23 under Decisions | 0 |
| b | Alex; Book the venue Task detail; default text | Find when the venue work is due. | Oct 23 under Due date | 0 |

**Expected result:** Exact counterparts of T-063/064; two separate trials/goals.

**Benchmark / moderator route:** 0 each: inspection/scrolling.

**Run condition:** Pair condition a with T-063 and b with T-064; identical role, fact and start; counterbalance default/1.5× order. These are two single-goal trials, both 0 taps.

**Evaluation:** Compare only its matched role/data/start condition. Record reading/selection accuracy, active time, scrolling, mistaps and ratings. Preserve text-entry and gesture counts separately.

### V-22 — Enlarged text and toggle accuracy

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session:** A-X.

**Scope:** Baseline.

**Setup:** Alex; General visibility sheet; unsaved Executives-only choice, apply off; test-only switch has a 51×31-point visible track AND hit region. Identical label/position/data to T-065.

**Participant task:** Include the tasks created by General meeting in the pending restriction.

**Expected result:** Test-only 51×31 comparator versus T-065’s current 72×44 switch, with explicitly defined hit regions.

**Benchmark / moderator route:** 2: Switch [1] → Save [1].

**Run condition:** Pair with T-065’s 72×44-point switch. Keep draft, label, position and save response identical; three of six participants start with each size. Record first-touch misses, repeated taps, accidental reversal, active time and ratings. This small comparator is a study fixture, not a production control.

**Evaluation:** Compare only its matched role/data/start condition. Record reading/selection accuracy, active time, scrolling, mistaps and ratings. Preserve text-entry and gesture counts separately.

### V-23 — Assignments and eligibility

**Research question:** RQ-11 · Can executives add/remove assignees, including on completed tasks, without changing status or audience?

**Measures:** L, E, R · **Session:** A-E.

**Scope:** Baseline.

**Setup:** Alex; venue Task; only Alex assigned; ten club members: Alex Kim, Sam Rivera, Jordan Lee, Priya Nair, Casey Morgan, Drew Chen, Emery Patel, Harper Singh, Jules Martin and Jordan Patel.

**Participant task:** Add Jordan Lee to Book the venue.

**Expected result:** Members: Alex, Sam, Jordan Lee, Priya, Casey Morgan, Drew Chen, Emery Patel, Harper Singh, Jules Martin, Jordan Patel. Search is available above eight members; using it adds a focus tap (valid 4-tap route). Analyze selection accuracy and time, not just tap economy.

**Benchmark / moderator route:** 3: Assign [1] → Jordan Lee [1] → Save [1].

**Run condition:** Only Jordan Lee becomes an assignee alongside Alex; Jordan Patel remains unassigned. Search is present above eight members. Valid search route costs 4 taps: Assign [1] → Search focus [1] → Jordan Lee [1] → Save [1]; text entry is separate.

**Follow-up:** “Who is assigned now, and why was your selected person eligible or ineligible?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-24a/b — Enlarged text and toggle accuracy

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session:** A-X.

**Scope:** Baseline.

**Setup:** Alex; unknown-number Register error for 111 111 111; keyboard closed; scheduled host number 987 654 321 unregistered; run default and participant’s usual enlarged device setting.

**Participant task:** Register your scheduled meeting using the corrected number 987 654 321.

**Expected result:** One Everyone-visible scheduled meeting is registered; the number error clears. Form labels, error text, input and Register remain readable/operable in each setting.

**Benchmark / moderator route:** 2 each: Number [1] → Register [1].

**Run condition:** a default device text; b the participant’s usual enlarged setting. Same goal/number/error/start; counterbalance order. Benchmark 2 each. Record field/error/button readability, scrolling, typing and mistaps; do not pool with fixed 1.5× screen comparisons.

**Evaluation:** Compare only its matched role/data/start condition. Record reading/selection accuracy, active time, scrolling, mistaps and ratings. Preserve text-entry and gesture counts separately.

### V-25a/b — Enlarged text and toggle accuracy

**Research question:** RQ-18 · On the four illustrated 1.5× text screens, how do matched task performance and readability differ from default text; and on the explicitly defined toggle comparison, how does target size affect mistaps?

**Measures:** L, E, R, S · **Session:** A-X.

**Scope:** Stretch.

**Setup:** Alex; Stretch alert Transfer leadership to Jordan Lee?; People below; role/leadership unchanged; run default and usual enlarged device setting.

**Participant task:** Keep Alex Kim as the club’s leader.

**Expected result:** Cancel retains Alex as leader and Jordan’s original role; the named person, consequence and alert buttons are readable/operable in both settings.

**Benchmark / moderator route:** 1 each: Cancel [1].

**Run condition:** a default device text; b usual enlarged setting. Same alert/names; counterbalance order. Benchmark 1 each. Cancel leaves Alex leader and Jordan’s original role. Record names, consequences and controls readable without clipping.

**Evaluation:** Compare only its matched role/data/start condition. Record reading/selection accuracy, active time, scrolling, mistaps and ratings. Preserve text-entry and gesture counts separately.

### V-26 — Current-state enrichment

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session:** A-C.

**Scope:** Stretch.

**Setup:** Alex; Stretch answer; older Oct 7 venue passage says Oct 23; newer permitted Oct 16 meeting update/current Task/history/Right now entry say Oct 25, with Alex still assigned.

**Participant task:** Find the venue deadline to use for your current plan.

**Expected result:** Uses Oct 25 and explains why Oct 23 remains valid historical evidence. Current Task/history must agree with the snapshot. This is prepared meeting-derived test data, not a manual task-edit feature.

**Benchmark / moderator route:** 0: inspection.

**Run condition:** Expected: Oct 25 governs current planning; Oct 23 remains historical evidence. All current Task/history/snapshot fields must agree. Seed meeting-derived data; no manual task editing is requested.

**Follow-up:** “Which deadline answers today’s planning need, and how does the older passage fit with it?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-27a/b — Current-state enrichment

**Research question:** RQ-22 · Can users distinguish the current snapshot from older evidence when interpreting an answer?

**Measures:** L, E, R, S · **Session:** S-C.

**Scope:** Stretch.

**Setup:** Sam; Stretch answered Ask; coherent four-task/five-task data and all distinct Right now entries visible in the scrollable answer; use the two conditions below.

**Participant task and outcome:** Run each condition as a separate trial.

| Condition | Prepared start/data | Participant task | Expected result | Benchmark |
| --- | --- | --- | --- | ---: |
| a | Sam; four-task answer: venue, T-shirts, AV, sponsor; all current entries present | Find the current sponsor-contract deadline. | Nov 4 on the fourth current entry, Alex assigned | 0 |
| b | Sam; five-task answer: same four plus follow-up email; all current entries present | Find the follow-up email’s current deadline. | Oct 9 on the fifth current entry; Done, Sam assigned | 0 |

**Expected result:** Correct target/date without using an older source as current truth. Record scrolls/time and any task-identity confusion. Verify every distinct task has one entry, including those beyond position three. No efficiency ratio for B = 0. Require current Task/history/snapshot agreement; illustrative 4/5 cases are not retrieval quotas.

**Benchmark / moderator route:** 0 each: Inspect current entry [0].

**Run condition:** All entries exist in the answer, wrapping/scrolling as needed. Verify one entry per distinct task with no duplicates or separate display cap. Record correct task/date, reading time and scrolls; 0 taps has no efficiency ratio. These are illustrative search outcomes, not a fixed/default retrieval count.

**Reference:** [four task entries](ux/screens/svg/SCR-11-ask-stretch-right-now-four.svg), [four entries, scrolled](ux/screens/svg/SCR-11-ask-stretch-right-now-four-scrolled.svg), [five task entries](ux/screens/svg/SCR-11-ask-stretch-right-now-five.svg), [five entries, scrolled](ux/screens/svg/SCR-11-ask-stretch-right-now-five-scrolled.svg).

**Follow-up:** “Which current entry answers your planning need, and which task does it belong to?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

### V-28a–g — Real-device VoiceOver access — cross-cutting

**Research question:** RQ-24 · Can regular VoiceOver users find meeting outcomes and task facts, hear status words before their symbols, and operate the labelled visibility switch without sighted help? Related: RQ-05, RQ-08.

**Measures:** L, E, R, S · **Session:** A-AT.

**Scope:** Real-device VoiceOver.

**Setup:** Alex; real iPhone; participant’s usual VoiceOver enabled; run each of the seven stable status conditions below independently.

**Participant task and outcome:** Run each condition as a separate trial.

| Condition | Prepared start/data | Participant task | Expected result | Benchmark |
| --- | --- | --- | --- | ---: |
| a | Open house planning detail; Waiting for transcript | Check whether Open house planning has results you can read yet. | Not yet; Waiting for transcript precedes its symbol if the symbol is announced | 0 activations |
| b | Fundraiser planning detail; stable Processing | Check whether Fundraiser planning has results you can read yet. | Not yet; Processing precedes its symbol if the symbol is announced | 0 activations |
| c | General meeting detail; Ready | Check whether General meeting has results you can read now. | Yes; Ready precedes its symbol if the symbol is announced | 0 activations |
| d | Alumni mixer detail; Problem | Check whether Alumni mixer’s processing needs attention. | Yes; Problem precedes its symbol if the symbol is announced | 0 activations |
| e | Order T-shirts detail; Open | Check whether the T-shirt work still needs to be done. | Yes; Open precedes its symbol if the symbol is announced | 0 activations |
| f | Book the venue detail; In progress | Check whether venue work has already started. | Yes; In progress precedes its symbol if the symbol is announced | 0 activations |
| g | Follow-up email detail; Done | Check whether the follow-up email work is complete. | Yes; Done precedes its symbol if the symbol is announced | 0 activations |

**Expected result:** Seven separately recorded real-device VoiceOver trials. Correct distinction and audible status word before its symbol for every condition; focus gestures/speech time recorded. Stable controlled Processing fixture declared in advance; usual demo timer is not changed silently.

**Benchmark / moderator route:** 0 each: Explore status [0].

**Run condition:** The participant uses normal VoiceOver navigation without a tutorial or sighted help. Record spoken status word BEFORE its symbol within the status announcement, focus gestures, speech time and interpretation. A decorative symbol may remain silent; the status word must still be announced. Correct action and spoken-order conformance are separate results. Use a predeclared stable Processing response for that condition; do not silently alter the default timer.

**Evaluation:** Score each state’s interpretation and status-announcement order separately; record navigation failures and missing accessible labels. A correct lookup does not pass an incorrect spoken-order check.

### V-29a/b — Meeting outputs and processing report

**Research question:** RQ-06 · Can users find decisions and distinguish created tasks, omitted material and unapplied assignments? Related: RQ-16.

**Measures:** L, E, R · **Session:** S-A, A-M.

**Scope:** Baseline.

**Setup:** Alumni mixer Problem detail; Everyone; registered by Alex; failed transcript outcome; run Alex and Sam conditions separately; Processing details opens successfully.

**Participant task:** Review the processing outcome for Alumni mixer.

**Expected result:** Both see report/status; only Alex sees error reasons/source-error details. Sam retains permitted recovery controls. Record visible content and user comprehension separately.

**Benchmark / moderator route:** 1 each: Processing details [1].

**Run condition:** Both actors see permitted processing status/report counts. Only registrant Alex sees Zoom has no transcript for this meeting and other diagnostic details. Sam sees no error reason/source-error details/diagnostic Not applied rows, while permitted recovery controls remain. Visible-content checks are observer verification; do not ask Sam to infer hidden errors.

**Follow-up:** “What does this report tell you about processing, and what useful action is available to you?” Score only observable facts in the expected result; do not ask a participant to infer concealed records or diagnostics.

## 2. Review audit

Each row contains criticisms from one Goldfish only, consolidated across that reviewer’s available rounds. G-TA is the usability-research reviewer and G-TB the product-management reviewer; unrelated architecture Goldfish reports are outside these five requested review exhibits. Historical verdicts retain their reviewed scope.

| Exhibit Name | Key Criticisms Identified | Adjustment Made | Final Outcome |
| --- | --- | --- | --- |
| Exhibit E-DA | **Goldfish 1 · all six rounds (v1–v6).** Hidden origins/counts leaked or contradicted policy; absent/disabled and Save/Cancel rules varied; controls, state machines, navigation, reset and success feedback were underspecified; role switching could leak Ask content; error placement, task counts/assignees, citations/passages and reachable failures were inconsistent; wireframes were missing. | Unified origin and permission rules, sheet confirmation, same-tab Back stacks, status vocabulary, persistent errors and explicit recovery authority. Added seeded records, passages, timers, demo reset/switch behavior, consent stand-in, empty/loading/error states and corrected examples. Final task-origin policy is explicit. | v11 is a detailed 20-screen interaction contract. Final fixes after round 6 were not re-reviewed by Goldfish 1; the task-text privacy assumption remains explicitly identified in E-DA. |
| Exhibit E-DA | **Goldfish 2 · all three rounds (v4–v6).** Missing Zoom gate, registrant failure signal, useful report, batch visibility and leader leave guard; hidden-task counts and seed data conflicted; colors, contrast, equal-priority actions, sheet/alert redundancy, disappearing errors, forced tab changes, animation and untappable rows weakened consistency. Unreachable failures, gate exit, silent Organization registration, organization creation/choice, Proposal omissions and unrequested extras obscured scope. | Added gate/consent and exit, Problem badges, report, batch switch and leave guard; corrected data/count filtering; simplified color/action hierarchy, whole-row tapping and confirmation; retained error feedback; removed automatic tab switching; moved failures behind demo controls; added Organization success line. Classified Proposal exclusions, supporting flows and Stretch scope. | All 13 contractual cards and 3 Stretch cards have UI mappings or identified backend behavior. Organization creation/choice and completed departure remain outside the demonstrated flow; no fourth audit of final changes occurred. |
| Exhibit E-DA | **Goldfish 3 · both rounds (v7/v8).** Tags, shortened titles, Updated-row wording, destructive/disabled controls and empty-state conventions contradicted the spec; keyboard dismissal/digit guidance and guarded Remove wording were missing. | Clarified inline titles, primary-color tags, Updated fourth line, navigation-bar disabled text, Restore, empty Meetings action, number hint/Done and disabled Remove reason. Later user decisions set 72×44 switches, consistent 1.5× app text and system-keyboard exclusion. | Written control rules and visuals now agree on these decisions. Current/previous-iOS and real accessibility conformance still require implementation checks. |
| Exhibit E-DB | **Goldfish 3 · both rounds (169 and 213 images).** Incorrect History counts and visibility fixture; misleading expansion/push rows; color/target/form inconsistencies; missing loading/errors, recovery, keyboard, Show more, follow-up and enlarged states; wrong/missing Back labels and opaque scroll chrome; unreachable Stretch illustrations; small Ask/retry/expand targets, gray navigation Cancel and decorative success symbols. | Rebuilt 169→213→242 historical states; corrected counts, inset forms, status/icon/color rules, 44-point controls, keyboard accessory and scroll bars; added cross-stack destinations, missing state families and enlargement. Final package adds all-entry examples and policy/study fixtures; every image is standalone. | 265 indexed SVG/PNG states, editable Figma frames and one-screen presentation. Historical last verdict was Minor; later changes were locally checked, not reviewed by a third Goldfish. Static pictures do not establish interaction or accessibility performance. |
| Exhibit E-TA | **Usability-research Goldfish (G-TA) · original and revised assessments.** Click completion substituted for comprehension; omissions and return navigation were indirect; supplied remedies/preopened failures bypassed diagnosis; rubrics required unseen or role-hidden facts. Allocation, first exposure/probes, session rules and readiness were unclear. Repeated reading content, learning/return practice and unequal role exposure weakened enlargement, memory and satisfaction claims; conversation/leave claims were too broad. | Added single-goal decision, omission, evidence-return, interruption and continuous recovery cases; per-case expected facts and predictions; separate action/comprehension, assistance, wait, typing and gesture measures; exposure/order and role conditions; learned-anchor seven-day repeats/transfer; matched enlargement/target conditions and all-trial ratings. Final E-TA retains purpose and executable case definitions only. | 24 RQs, 114 primary cases and 29 variant families. Formative observations, comparisons and memorability are bounded by actual conditions; no human results are claimed. Prepared-state recovery and first-use diagnosis remain distinct. |
| Exhibit E-TA | **Product-management Goldfish (G-TB) · reviews 1 and 2.** Unapproved audience/default policies; missing continuous reversal, loaded-access denial, VoiceOver, recurrence and genuine zero-output cases; three-line enrichment conflict; incomplete departure. Broad mappings were mistaken for scenario acceptance. Readiness, real integration, owners/recruitment, platform/global rules and registration/search/Ask boundaries needed evidence; criterion versions, conditional F57/O-3–7 and ledger granularity were unresolved. | Synchronized inherited task audiences, Everyone default, shared reports and registrant diagnostics; added linked restriction/reopening and demotion/promotion, stale-read denial, recurrence, zero-task and real-device VoiceOver cases. Show all distinct selected-task current entries, including four/five examples. Retain readiness checks and scoped claims; the separate submission script adds classification, stopping and recording procedures. | Substantially complete conditional research plan; product acceptance remains pending human and technical evidence. Full departure, whole-app/platform/boundary certification and backend release decisions are not inferred from this test bank. Historical delivery proposals are not current commitments. |
| Exhibit E-DB | **Product-management Goldfish (G-TB) · reviews 1 and 2, mockup concerns.** Non-registrant images still disclosed diagnostic reasons/Not applied; current-deadline, recurrence, zero-output, large-group and accessibility fixtures were not demonstrated; image counts and restricted-origin color references were stale. | Removed non-registrant error reasons/diagnostics while preserving reports and recovery controls; added registrant/non-registrant General reports, two recurring occurrences, genuine task-free report, Oct-25 current/history/answer, ten-person assignment and larger form/alert states. Reconciled origin wording and current index count; packaged individual state links. | 265 current states, with Figma viewing links accessible to eecsreactive@umich.edu. Dynamic saves, timers, permission changes, device text settings and VoiceOver remain working-build prerequisites; optional completed departure remains unmocked because it is unspecified. |

## 3. One-page summaries in interleaved development order

Order follows the introduction of the deliverables and review streams: E-DA → G-DA → G-DB → E-DB → G-DC → E-TA → G-TA → G-TB. Reviews overlap in development and are consolidated across rounds on one page per Goldfish. E summaries describe the final snapshot at its place in that sequence; they do not pretend the final version existed before its critiques. G summaries preserve the earlier summaries’ findings and identify their current disposition. Exact timestamps of every historical round are not recorded.

### Summary 1 · Exhibit E-DA — final interaction specification

The design starts with a signed-in member of Demo Student Club. Its value is converting registered Zoom transcripts into understandable meeting outcomes, assigned work and cited answers. Four tabs—Meetings, Tasks, Ask and Organization—hold independent navigation stacks. Twenty screen families cover registration, summaries and reports, recovery, task detail/history, audience and assignment sheets, evidence inspection and role management. Saved conversations, current-task answer enrichment and membership actions are Stretch.

The final v11 rules make navigation and authority predictable. Details stay on the originating tab; Back retraces the route. Sheets keep drafts on failure and confirm with Save. Missing authority removes a control; a temporary rule blocks it with an explanation. Status has a word and symbol. Every app control is at least 44×44 points; switches are 72×44. The illustrated enlargement uses consistent 1.5× app text, while the system status bar and keyboard retain standard sizing.

Registration starts with Everyone selected; executives can choose Executives only. New tasks inherit the creating meeting’s audience, then evolve independently. Reports are available under current meeting access; processing diagnostics are registrant-only while access remains. Everyone-visible task evidence may originate in a restricted meeting, but members see only “Update on Oct 14,” without its name or link. Restriction/demotion removes ineligible assignments; reopening/promotion does not restore them.

Search determines the tasks used in an answer. Stretch displays a Right now entry for every distinct permitted task used, without a separate display cap. The demo supplies roles, data, timers, failure controls and a Zoom-consent stand-in. App sign-in and organization creation/choice are outside the designed value flow. Completed departure remains unspecified; technical integration and real accessibility require implementation evidence.

### Summary 2 · Exhibit G-DA — Goldfish 1, all six rounds

Goldfish 1 used six fresh principal-mobile-UX review sessions on E-DA v1 through v6. Each inspected screen purpose, obvious action, transition clarity, visual hierarchy and confusing details. Every round returned Substantial; the sixth judged roughly 80 percent immediately buildable. This is a review outcome, not a participant finding.

Across the rounds, the central issues were contradictory “hidden means absent” behavior, origin/history disclosures, inconsistent sheet confirmation and absent-versus-disabled controls, and missing placement/state/navigation details. Later reviews exposed demo-data contradictions, reset behavior that prevented role comparison, error placement, cross-user Ask leakage, missing passages, duplicate-looking citations, unreachable failures and the need for wireframes.

Revisions established one origin policy, one Save/Cancel pattern, independent tab stacks and explicit Back behavior, status words/symbols/colors, tab-badge semantics and empty/loading/error states. They added seed meetings/tasks, overviews, evidence passages, deterministic waits, demo failure switches and role-safe user switching. Zoom gating, simulated consent and recovery authority became explicit. Counts and assignment examples were corrected.

The loop ended after six rounds; v7 addressed the last findings without a seventh review. Goldfish 3 later drove v8/v9 visual clarifications, and subsequent user decisions produced v11. Those later changes were not reviewed by Goldfish 1. The original summary identified the task-evidence privacy decision: final E-DA intentionally permits Everyone-visible task text from restricted meetings while hiding their identity, and still flags team confirmation in its assumptions. The final submission distinguishes specified policy from demonstrated backend enforcement.

### Summary 3 · Exhibit G-DB — Goldfish 2, all three rounds

Goldfish 2 used three fresh product-quality audits of E-DA v4, v5 and v6 against the Proposal, Story Map and native-system visual preference. Each reviewed coverage, conflicts and extras. All three verdicts were Substantial. The audit was concerned with scope fidelity and user-visible delivery, rather than only screen appearance.

The first round found missing required Zoom connection, registrant failure signaling, processing-report detail, batch visibility and the leader’s leave guard. It also challenged equal-priority actions, extra colors, redundant confirmations, vanishing errors, forced tab switching/animation and adding members outside scope. Subsequent rounds found filtered-count/data contradictions, stale action references, a gate without an exit, unreachable failure conditions, silent Organization registration, small row targets and missing organization creation/choice. Proposal features absent from the Story Map needed explicit disposition.

The design added connection gating and a consent stand-in, Problem and assignment signals, richer permission-aware reports, batch audience application and guarded membership actions. It standardized palette, whole-row tapping, confirmation and persistent failure feedback. Demo failures became optional scaffolding. Organization registration gained a plain success line, and unsupported Proposal features and Stretch capabilities were separated from contractual scope.

The loop stopped after round 3; v7 fixes were not subjected to a fourth audit. Later v8/v9 and v11 decisions likewise are not a new Goldfish 2 approval. Final scope maps all sixteen cards, while embedding/search have no separate screen and organization creation/choice remains outside this one-organization prototype. Completed departure is bounded to location/guard evidence. Planned interface coverage does not certify backend acceptance or the omitted supporting flows.

### Summary 4 · Exhibit E-DB — final standalone screen mockups

E-DB translates the interaction contract into 265 individually addressable iPhone portrait states at 390×844 points, with SVG originals and PNG previews. Each is a complete standalone view; none contains flow arrows or a preview of the next screen. Navigation labels, controls, form fields, sheets, alerts, empty/loading/error conditions and scrolled views are presented as separate states.

The visual system uses neutral system styling, blue tappable actions, restrained problem/destructive red and warning orange. Status uses words and symbols. Push rows and expansion rows have different chevrons. Opaque scroll chrome, proper Back labels and full-height Ask/retry/Show more controls address the final mockup review. App switches measure 72×44 points; enlargement is consistent within the prepared 1.5× examples, while system keyboard/status sizing is retained.

The final package removes processing reasons and failed-assignment diagnostics from non-registrant views, while preserving allowed reports, counts and recovery controls. Added study states include the General report for another viewer, recurring Committee review occurrences, a genuinely task-free Planning update/report, ten-person assignment with two Jordans, a current Oct-25 deadline contrasted with older Oct-23 evidence, and larger registration-error/transfer-alert examples. Four/five-task enriched answers show all current entries; these are search outcomes, not fixed task quotas.

Figma contains 265 separate frames, 4,832 editable text layers and vector shapes, with no flattened screen images. Direct presentation links show one screen with the Figma controls hidden and are accessible to eecsreactive@umich.edu without sign-in. Inter substitutes for unavailable SF Pro while retaining the specified sizes and weights. Presentation does not implement saving, validation, automatic waits, accessibility or permission reads; those require E-TA’s interactive fixtures. Completed departure remains unspecified.

### Summary 5 · Exhibit G-DC — Goldfish 3, both rounds

Goldfish 3 reviewed E-DB contact sheets against E-DA in two fresh principal-mobile-UX sessions. Round 1 inspected 169 screens against v7 and returned Substantial. Round 2 inspected 213 screens against v8 and returned Minor, with text matching the specification closely.

The first review found History counts and a visibility fixture that contradicted their records, shortened/item-based inline titles, ambiguous expansion rows, inconsistent custom colors and state patterns, non-grouped forms and many missing conditions. Missing illustrations included loading, recovery, keyboard, Show more, follow-up and larger text. The second review found missing cross-stack Back examples, small Ask/Try again/Show more targets, gray navigation Cancel, absent number-pad Done, Restore styling, inappropriate success symbols and missing loading/error families. Two Stretch illustrations were not reachable from the baseline seed data.

After round 1, the visual set grew 169→213 and E-DA became v8. After round 2, v9 clarified disabled bar actions, destructive Restore, Updated-row text, empty registration, digit guidance and guarded Remove. E-DB reached 242 historical states with corrected colors, symbols, target heights, opaque scroll bars, cross-stack views and missing state files. Illustrative Stretch states remained explicitly identified rather than treated as baseline scripted outcomes.

There was no third Goldfish review; changed files received generator text-width and visual checks. Subsequent user decisions and finalized study fixtures now bring the package to 265. The historic Minor verdict applies to the reviewed 213-screen baseline, not automatically to this later set. Static visuals support presentation and design review; native touch behavior, VoiceOver and dynamic transitions still require separate verification.

### Summary 6 · Exhibit E-TA — final task-based research plan

E-TA defines human observation of learnability, efficiency, memorability, error prevention/recovery and satisfaction. The finalized document contains only its purpose and test entries: 24 research questions, 114 primary tasks and 29 variant families. Each entry defines role, prepared start, single-goal participant prompt, expected result, control-tap benchmark and relevant evaluation instructions.

Baseline cases examine connection repair, correct registration, processing state/outcome comprehension, assigned/overdue/completed work, current versus historical facts, executive audience/assignment controls, leader authority, grounded questions and evidence navigation. Linked journeys preserve state across restriction/reopening and demotion/promotion. Access-loss cases evaluate a subsequent read from loaded content. Recurring occurrences, genuine task-free output, report/diagnostic audiences and real-device VoiceOver are explicit conditions. Optional Stretch tests cover saved conversation actions, all-entry current enrichment and specified transfer/removal/leave guards.

Tap counts are design-route references. Typing, scrolling, gestures and service wait are measured separately; zero-tap reading still takes effort. Valid alternative routes are accepted. Action success and observable comprehension receive separate scores. Predictions precede consequential commitments; probe exposure, assistance and first-versus-trained use are recorded. Every trial, including abandonment, receives ease/satisfaction ratings. Seven-day returns require demonstrated initial learning and distinguish exact repeats from new-target transfer.

At least six distinct observations per required role/condition is a formative target, not a precision guarantee. Do not claim results from an unrun case or from a screenshot. Dynamic fixtures and experienced accessibility participants are prerequisites. Completed departure and whole-app accessibility are not established. The submission script starts core tests with prepared signed-in accounts and omits demo identity-entry tasks from participant testing.

### Summary 7 · Exhibit G-TA — usability-research Goldfish, both assessments

The earlier one-page G-TA summary synthesizes the original critique and the revised assessment of E-TA v2 by a lead usability researcher without prior product context. Both found research questions relevant to the meeting-to-task value proposition. Text/target size, memory and satisfaction belong as cross-cutting measures; conversation, enrichment and membership belong in separate Stretch evaluation.

The original critique found broad action coverage but weak direct evidence of understanding, independent diagnosis and consequence awareness. Omitted material and full return navigation needed explicit tasks. Prepared error starts and supplied remedies did not establish that people could discover or diagnose a problem. Variants, prerequisites, allocation and comparison conditions needed clearer execution rules.

The revised assessment credited omission investigation, evidence return, predictions, continuous recovery, allocation/readiness conditions, learning checks and shared role goals. It then identified narrower validity risks: broad comprehension rubrics could demand unseen or inaccessible facts; probes create exposure; repeated reading content creates memory effects; return-session order creates practice; unequal role histories confound satisfaction comparisons. It also requested member return navigation, functional place-resumption criteria, independent recovery beyond a named remedy, continuous audience reversal and conversation resumption. Larger histories, metadata contrasts, ambiguous questions and full departure remained bounded claims.

Final E-TA addresses material gaps with per-entry supported expectations, linked reversals, stale-read denial, role conditions and clearer first-use/learning distinctions. It retains limitations for prepared corrections, static fixtures, actual device text/VoiceOver, conversation memory and completed departure. The final submission adds participant-facing greeting, classification, timing/stopping procedure and debriefing. Neither assessment reports participant findings. Conclusions must use actual condition-specific observations and denominators rather than treating a complete task bank as observed usability.

### Summary 8 · Exhibit G-TB — product-management Goldfish, both reviews

The earlier G-TB summary consolidates G-TB-1 and G-TB-2; the latest reviewed documents were E-TA v5 and E-DA v11. The recommendation was to accept the research design conditionally while withholding product acceptance. Both reviews assess supplied documents, not a certified prototype or participant results.

Review 1 identified unresolved inherited task audiences, report/error audiences and registration defaults; absent continuous privacy reversal and loaded-access evidence; a three-line enrichment conflict; missing VoiceOver, recurring occurrences and genuine no-task output; incomplete departure and uncommitted execution. Review 2 credited the confirmed policies and new linked reversals, access-change, recurrence, zero-output, four/five-entry and real-device accessibility cases. It found broad planned connections for all 13 contractual and 3 Stretch cards and all 20 screen families.

Remaining priorities were policy-correct images/fixtures, approved scenario-level acceptance versions and conditional feature status, real Zoom-to-stored-transcript integration, task/history/answer continuity, current permissions and atomic cleanup, retrieval/grounding evidence, named owners and feasible recruitment. It recommended current/previous-iOS checks, global control/navigation/accessibility checks and focused registration-number, assignment-search and Ask boundaries. Historical full-bank staffing numbers and proposed pilot/ledger structures were planning assumptions; the current final E-TA is intentionally a purpose-and-case library, not a release ledger or recruitment commitment.

For this package, stale diagnostic images and image-count/origin references are corrected and missing visual study fixtures are added. Dynamic execution, technical scenarios, whole-app accessibility, real ingestion and completed departure still cannot be certified by static mockups. Run selected ready cases, record build/fixture and observed outcomes, and keep planned, observed and accepted states distinct. The document retains the historical review verdict without representing it as product approval.

## 4. UI/UX Flow Map

**Audience:** implementers and moderators only. Never present this map to participants. E-DB supplies the named screen families and visual states; E-DA specifies their transitions. Solid arrows below describe user interaction; the automatic processing chain is explicitly labeled. Skeletal Product is SM-01–06; MVP adds SM-07–13. Stretch is separate.

### Signed-in demo and full baseline app

Before testing, the moderator signs in the assigned prepared account: Alex Kim (leader), Sam Rivera (executive), or Jordan Lee (member). The normal demo begins with Zoom Connected and Meetings visible. No participant must create an account or sign in to reach the value proposition. Welcome/Zoom gate screens remain supporting mockups, rather than core test tasks.

```mermaid
flowchart TD
    Demo["Prepared signed-in demo user; Zoom Connected"] --> Tabs["Four independent tab stacks"]
    Tabs --> M["SCR-02 Meetings"]
    Tabs --> T["SCR-06 Tasks: All / My; Open / Done"]
    Tabs --> A["SCR-11 Ask"]
    Tabs --> O["SCR-13 Organization"]
    M -->|"+"| R["SCR-03 Register sheet: number, optional title, audience"]
    O -->|"Register a meeting"| R
    R -->|"Register succeeds"| Registered["Sheet closes; Waiting meeting at date position"]
    Registered --> M
    R -->|"number error / operation failure"| RE["SCR-03 retained fields; correct or retry"]
    RE --> R
    M -->|"meeting row"| MD["SCR-04 Meeting: Waiting / Processing / Ready / Problem"]
    MD -->|"Processing details"| P["SCR-05 shared report; registrant-only diagnostics"]
    MD -->|"Ready task row"| TD["SCR-07 Task detail"]
    T -->|"task row"| TD
    TD -->|"History"| H["SCR-08 dated entries; expand in place"]
    TD -->|"permitted origin"| MD
    TD -->|"executive: Who can see this"| V["SCR-09 audience sheet; consequence; Save"]
    MD -->|"executive: Who can see this"| V
    V -->|"meeting only"| Batch["Optional Also apply to tasks created here"]
    Batch --> V
    TD -->|"executive: Assign"| AS["SCR-10 assignment sheet; select; Save"]
    A -->|"question; Ask"| Work["SCR-11 Working"]
    Work --> Ans["Answered with Sources / insufficient information / Error"]
    Ans -->|"Try again on Error"| Work
    Ans -->|"source row"| S["SCR-12 Source: passage; Show more; origin"]
    S -->|"Open task"| TD
    S -->|"permitted meeting origin"| MD
    O -->|"People"| People["SCR-14 People"]
    People -->|"leader: Manage"| Person["SCR-15 role sheet; consequence; Save"]
    O -->|"Zoom connection"| Z["SCR-16 Zoom connection"]
    M -->|"own connection banner"| Z
    R -->|"Connect Zoom; retain draft"| Z
    MD -->|"registrant lost-access recovery"| Z
    P -->|"registrant lost-access recovery"| Z
    Z -->|"Connect / Reconnect"| Consent["SCR-20 consent stand-in: Allow / Cancel"]
    Consent -->|"Allow"| Z
    MD -->|"eligible Process again"| MD
    P -->|"eligible Process again; return to Meeting"| MD
    MD -->|"next read after access loss"| NF["SCR-17 Not found; Back to prior screen"]
    TD -->|"next read after access loss"| NF
    S -->|"next read after access loss"| NF
    R -.-> Auto["Automatic: SM-03 notice → SM-04 storage → SM-05 summary/tasks"]
    Auto -.-> MD
```

**Navigation and outcomes.** Detail screens use the current tab’s stack, including Task/Meeting opened from Ask; Back retraces that route. Tab changes are user-initiated. Successful Save closes its sheet; failure retains the draft. Cancel with changes offers Discard Changes/Keep Editing. Organization registration shows its plain success line; it does not switch tabs. A Problem badge persists until recovery succeeds. Assignment badges and For you labels clear at their different specified points.

**Recovery authority.** The registrant can retry non-lost-access failures or reconnect their own Zoom for a lost-access failure. A non-registrant executive can retry other failures; for lost access their retry is disabled with “Waiting for Jordan Lee to take action.” Other viewers get generic permitted status/guidance. Reports require meeting access; reasons and diagnostic Not applied rows additionally require registrant identity. Their own failed Save/Register/Ask feedback remains visible to its actor.

### Every Story Map card and its screen contract

| Card / release | User interaction and laid-out screens | Required visual/control coverage |
| --- | --- | --- |
| SM-01 · Skeletal | Check/reconnect own Zoom: SCR-13/02 → SCR-16 → SCR-20; supporting initial gate SCR-18 | Connected, needs reconnecting, disconnected; Allow/Cancel; retained registration draft and error |
| SM-02 · Skeletal | SCR-02 + or SCR-13 Register → SCR-03 → Waiting SCR-04/list | Number/title fields, Everyone default, executive audience choice; normalization/validation feedback, registering, duplicate/host/personal-number errors |
| SM-03 · Skeletal | Automatic notice intake; read SCR-02/04/05 outcomes | Per-occurrence dated rows and Waiting/Processing/Ready/Problem; no invented webhook screen |
| SM-04 · Skeletal | Automatic download/storage; inspect SCR-05 and SCR-04 | Stored/not received/unavailable outcomes; retries and registrant diagnostics; no manual upload |
| SM-05 · Skeletal | SCR-04 summary, task output → SCR-07; SCR-05 report | Topics/decisions/people, New tasks, omissions, assignment diagnostic, zero-task success and filtered outputs |
| SM-06 · Skeletal | Role-filtered SCR-02/04/06/07/08/12; denial SCR-17 | Restricted records absent; task-owned evidence available; unnamed unlinked origin; independent task/meeting audiences |
| SM-07 · MVP | Problem SCR-04/05 → Process again or SCR-16 reconnect → Processing/Ready | Registrant/other executive/member actions, disabled reason, request spinner/failure and persistent Problem badge |
| SM-08 · MVP | Updated/New task rows SCR-04 → SCR-07/08 | Existing task identity, changed-field line and dated comparison; matching execution is backend behavior |
| SM-09 · MVP | SCR-04/07 → SCR-09; SCR-07 → SCR-10; leader SCR-13/14 → SCR-15 | Save/Cancel/draft errors, batch-created-task switch, assignment eligibility/search, promotion/demotion consequences and reversal |
| SM-10 · MVP | SCR-06 → SCR-07 → SCR-08; permitted origin SCR-04 | All/My, open/overdue/Done, people/current due, expansion and current/history distinctions; no manual status editor |
| SM-11 · MVP | Embedding has no independent interaction; SCR-11/12 exposes supported results | Backend-only embedding evidence is separate from UI study |
| SM-12 · MVP | SCR-11 complete question/input/example/Ask → outcome | Working, retained draft, insufficient information, retry; search chooses permitted evidence rather than a default task quota |
| SM-13 · MVP | SCR-11 answer → SCR-12 → task/meeting and Back to answer | Answer/source contrast, Show more, same-stack Back labels, unavailable result and interruption continuity |
| SM-14 · Stretch | SCR-11 Conversations/Start over/follow-up ↔ SCR-19 | Separate/resumed thread, deletion/confirmation, empty/loading/error; owned conversation fixtures |
| SM-15 · Stretch | SCR-11 all Right now entries → SCR-12 historical passage → SCR-07/08 current data | Three/four/five distinct-task examples and scrolling; Oct-23 evidence versus Oct-25 current deadline; deduplicate by task |
| SM-16 · Stretch | SCR-14/15 transfer/remove alerts; SCR-13 Leave/leader guard | Transfer, cancellation, removal and ineligible executive guard; completed departure is unspecified and outside completion claims |
| SCR-06-tasks-my-member-volunteers.svg | SCR-06 | [Present this screen](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=92-2&starting-point-node-id=92%3A2&scaling=scale-down&hide-ui=1) |

### Optional Stretch flows

```mermaid
flowchart LR
    Ask["SCR-11 current discussion"] -->|"Conversations"| List["SCR-19 owned conversations"]
    List -->|"select"| Ask
    List -->|"swipe delete; confirm"| List
    Ask -->|"follow-up Ask"| Ask
    Ask -->|"Start over"| New["Separate empty discussion; previous saved"]
    Ask -->|"all current entries + Sources"| Source["SCR-12 historical evidence"]
    Source --> Task["SCR-07 current task → SCR-08 history"]
    Person["SCR-15 eligible person"] --> Transfer["Named Transfer alert: Cancel / Transfer"]
    Person --> Remove["Named Remove alert: Cancel / Remove"]
    Org["SCR-13"] --> Guard["Locate Leave; leader disabled until transfer"]
```

Organization creation/choice, account creation/sign-in, feedback and reviews are supporting/excluded flows. Backend identity, organization isolation, idempotency, recovery budgets, exact ranking and grounding must be implemented and technically verified where required; the map does not replace that evidence.


## 5. Individual UI screen mockups

**Figma:** [Editable design file](https://www.figma.com/design/lZgId19xmFJ3PXgLBLcVNG) · [Default single-screen presentation](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=2-2&starting-point-node-id=2%3A2&scaling=scale-down&hide-ui=1). **Access:** view-only links, including for eecsreactive@umich.edu; signed-out design and presentation viewing are verified. The presentation is a mockup, not the full working app.


## 6. Usability Test Script

This session uses the 13 selected tasks: **1–13**, numbered consecutively in their selected order. Task 13 is Stretch; the other twelve are baseline. Part 1 retains the complete E-TA reference bank; only this selected suite is administered here.

**Figma workflow canvas:** [Usability tests — 13 task workflows](https://www.figma.com/design/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1248). Each task has its own labelled row, left-to-right screen sequence and prototype starting point. Original E-DB catalog screens are retained on their original page. **P01–P67 are mockup page identifiers, not PDF page numbers**; the same identifiers appear in the Figma frame names and the routes below.

**Mobile setup:** Open the task’s first-page link in a phone browser or Figma presentation. Reopen that start link for each independent trial. Show only the current screen; keep this document, canvas overview, intended routes and answers private. Trials are isolated fixtures, so a promotion or restriction in one task does not change another task’s starting data. Today in the demo remains October 16.

### a. Greetings and introduction — read aloud

“Thank you for helping us study Ingenious Meetings. It helps a student organization keep track of meeting decisions and assigned work. We are testing the app’s design, not you. Any difficulty helps us improve it.

“You can stop, skip a task or take a break at any time. Please think out loud about what you are looking for and what you expect. You can ask for help if you don't see yourself finishing the task. Tell me when you think you've finished the task.”

A prepared test identity is already selected for every task. Task 1 tests Zoom transcript consent, not account sign-in.

Ask for agreement to proceed. If recording is proposed, separately ask permission; declining recording does not prevent participation. Use a participant code and sample data.

### e1. Qualifying pre-test questionnaire — classify participants only

1. Are you a current or recent member of a student organization? What role do you hold?
2. How often do you attend group meetings, and how often do they use Zoom?
3. How do you currently track meeting decisions and assigned work?
4. How familiar are you with iPhone apps and meeting-summary or task-management tools?

Do not explain tabs, filters, badges, answer sources or task routes during classification. Record role experience, device familiarity and prior exposure.

### b. Research questions — moderator framework

These questions guide observation; do not read them to participants.

| Task | Research question | StoryMap / E-DA coverage |
| --- | --- | --- |
| 1 | Can users enable the Zoom transcript connection? | SM-01; E-DA Flow 1 |
| 2 | Can executives register a meeting with the intended audience? | SM-02, SM-06; E-DA Flow 2 |
| 3 | Can users distinguish transcript storage from summary processing? | SM-03, SM-04, SM-05; E-DA Flow 3 |
| 4 | Can members find a decision from a meeting they missed? | SM-05; E-DA Flow 3 |
| 5 | Can members isolate their own assigned work? | SM-05, SM-10; E-DA Flow 5 |
| 6 | Can users locate completed work? | SM-10; E-DA Flow 5 |
| 7 | Can members discover newly assigned work from the notification indicators? | SM-05, SM-10; E-DA Flow 5 |
| 8 | Can users understand changes to one continuing task across meetings? | SM-08, SM-10; E-DA Flows 3 and 5 |
| 9 | Can executives apply an audience change to a meeting and all tasks it created? | SM-06, SM-09; E-DA Flow 7 |
| 10 | Can executives add an assignee without removing an existing assignee? | SM-09; E-DA Flow 7 |
| 11 | Can the leader promote a member deliberately? | SM-09; E-DA Flow 8 |
| 12 | Can members find a supported answer and inspect its evidence? | SM-06, SM-11, SM-12, SM-13; E-DA Flow 6 |
| 13 | Can the leader hand over leadership with an explicit confirmation? | SM-16, Stretch; E-DA Flow 8 |

### c–d. Participant tasks, intended routes and evaluation matrix

**Counting rule:** The minimum is the least number of deliberate control taps on the stated successful route from the stated start. Count a tab, row, segment, switch, field focus, example, Save or confirmation once. Count reading and automatic transitions as 0 taps; record scrolling/swipes and intended text entry separately. Keyboard operation is excluded. These are design benchmarks, not measured team averages. A successful trial reaches the stated result without moderator help; completing it with more taps is still a completion, with lower route efficiency.

Record task ID, exposure, first action, correct/incorrect result, actual taps, extra taps above the minimum, scrolling, input, help and active/wait time. For a successful route, tap efficiency = minimum / actual taps. After each task ask ease and satisfaction (1–7); after Task 12 also ask confidence (1–7). Do not invent pass thresholds for ratings or elapsed time. A delayed repeat is required to study memorability; a single session does not establish it.

**Prototype scope:** Inputs use prepared values, saving and consent navigate to prepared result states, and Ask uses a prepared answer. Task 3 freezes its processing state. Task 12 simulates a three-second wait. These fixtures test navigation and understanding, not real OAuth, persistence, intake, retrieval or model quality. Only the documented task routes and listed optional branches are implemented; record an unimplemented route as a prototype limitation, not participant failure.

| Task | Minimum taps | Counted successful route | Required result |
| --- | ---: | --- | --- |
| 1 — Connect Zoom | **2** | Connect Zoom (1) + Allow (1) | Meetings opens for Jordan after consent. |
| 2 — Register an executive meeting | **4** | + (1) + number field (1) + Executives only (1) + Register (1) | One Ingenious planning session registration appears, Waiting for transcript, with the Executives only label. |
| 3 — Check transcript storage | **2** | Fundraiser planning (1) + Processing details (1) | Participant locates Transcript: Stored; Summary remains In progress. |
| 4 — Find a meeting decision | **1** | General meeting (1); scrolling is separate | Participant identifies October 23 in Decisions. |
| 5 — Find personally assigned tasks | **2** | Tasks tab (1) + My tasks (1) | My tasks is selected and only Order T-shirts appears; work assigned only to other people is absent. |
| 6 — Find completed work | **3** | Tasks tab (1) + Done group (1) + email task (1) | Send the follow-up email detail opens with State: Done. |
| 7 — Discover a new assignment | **2** | Tasks tab (1) + Recruit volunteers (1) | Recruit volunteers detail opens. The Tasks badge clears on tab entry; For you clears after the task is opened. |
| 8 — Compare task history | **3** | History (1) + Oct 14 row (1) + Oct 7 row (1) | Participant identifies Open → In progress and the changed overview; the due date remains Oct 23 and the assignee remains Alex. |
| 9 — Restrict meeting and created tasks | **4** | Who can see this (1) + Executives only (1) + apply switch (1) + Save (1) | The meeting and all four created tasks become Executives only, including the completed email task. Jordan is removed from Order T-shirts. |
| 10 — Add a task assignee | **3** | Assign (1) + Jordan Lee (1) + Save (1) | The task lists Alex and Jordan; task state and audience remain unchanged. |
| 11 — Promote a member | **4** | People (1) + Jordan’s Manage row (1) + Executive (1) + Save (1) | Jordan appears under Executives; Alex remains Leader. |
| 12 — Ask and inspect supporting evidence | **4** | Ask tab (1) + venue example or question field (1) + Ask button (1) + Oct 14 source (1) | Participant identifies Alex Kim and inspects the Oct 14 supporting passage. The restricted meeting’s title is absent; its origin reads Update on Oct 14 without a link. |
| 13 — Transfer leadership — Stretch | **3** | Jordan’s Manage row (1) + Transfer leadership (1) + Transfer (1) | Jordan becomes Leader and Executive; Alex remains Executive. Only the new leader can edit executive roles. |

#### Task 1 — Connect Zoom

**Start:** Jordan; Zoom not connected; Connect Zoom gate. The app identity is already prepared.

**Participant prompt:** “Enable the app to read transcripts from your Zoom meetings.”

**Intended workflow:** Connect Zoom, allow transcript access, and reach Meetings.

**Intended page flow:** [P01](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1251&starting-point-node-id=136%3A1251&scaling=scale-down&hide-ui=1) → [P02](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1283&starting-point-node-id=136%3A1283&scaling=scale-down&hide-ui=1) → [P03](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1317&starting-point-node-id=136%3A1317&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **2 control taps**. Connect Zoom (1) + Allow (1). Success: Meetings opens for Jordan after consent.

**Moderator setup/branches:** P04 is the cancellation branch; Cancel returns to the gate with the connection unchanged.

**Pages needed:** [P01](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1251&starting-point-node-id=136%3A1251&scaling=scale-down&hide-ui=1) — Connect Zoom gate; [P02](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1283&starting-point-node-id=136%3A1283&scaling=scale-down&hide-ui=1) — Zoom consent; [P03](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1317&starting-point-node-id=136%3A1317&scaling=scale-down&hide-ui=1) — Meetings — connected; [P04](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1422&starting-point-node-id=136%3A1422&scaling=scale-down&hide-ui=1) — Consent cancelled.

**Reference:** T-002, adapted to start after demo-user selection; SM-01; E-DA Flow 1.

#### Task 2 — Register an executive meeting

**Start:** Sam, an executive; Meetings. Scheduled meeting 987 654 321 belongs to Sam and is not registered.

**Participant prompt:** “Register your scheduled Zoom meeting, number 987 654 321, so only the club’s executives can see it.”

**Intended workflow:** Open registration, enter the meeting number, choose Executives only, and register.

**Intended page flow:** [P05](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1468&starting-point-node-id=136%3A1468&scaling=scale-down&hide-ui=1) → [P06](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1592&starting-point-node-id=136%3A1592&scaling=scale-down&hide-ui=1) → [P07](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1641&starting-point-node-id=136%3A1641&scaling=scale-down&hide-ui=1) → [P08](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1690&starting-point-node-id=136%3A1690&scaling=scale-down&hide-ui=1) → [P09](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1739&starting-point-node-id=136%3A1739&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **4 control taps**. + (1) + number field (1) + Executives only (1) + Register (1). Success: One Ingenious planning session registration appears, Waiting for transcript, with the Executives only label.

**Moderator setup/branches:** The number-field tap supplies the prepared number. Record the participant’s intended number separately; this prototype does not test arbitrary typing. Audience can also be chosen before the number: P05 → P06 → P66 → P08 → P09, still 4 taps. P64 preserves a filled Everyone draft; P10 preserves a filled Executives-only draft; P67 preserves a blank Executives-only draft. Keep Editing returns to the matching form. Every unedited Title field reads “Use Zoom's title”.

**Pages needed:** [P05](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1468&starting-point-node-id=136%3A1468&scaling=scale-down&hide-ui=1) — Meetings — Sam; [P06](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1592&starting-point-node-id=136%3A1592&scaling=scale-down&hide-ui=1) — Register — empty; [P07](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1641&starting-point-node-id=136%3A1641&scaling=scale-down&hide-ui=1) — Register — number entered; [P08](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1690&starting-point-node-id=136%3A1690&scaling=scale-down&hide-ui=1) — Register — executives selected; [P09](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1739&starting-point-node-id=136%3A1739&scaling=scale-down&hide-ui=1) — Meetings — private registration saved; [P10](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1874&starting-point-node-id=136%3A1874&scaling=scale-down&hide-ui=1) — Discard changes confirmation; [P64](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=142-2&starting-point-node-id=142%3A2&scaling=scale-down&hide-ui=1) — discard confirmation preserving the earlier draft; [P66](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=152-2&starting-point-node-id=152%3A2&scaling=scale-down&hide-ui=1) — blank number, Executives only selected; [P67](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=152-67&starting-point-node-id=152%3A67&scaling=scale-down&hide-ui=1) — discard confirmation preserving the blank Executives-only draft.

**Reference:** T-009; SM-02, SM-06; E-DA Flow 2.

#### Task 3 — Check transcript storage

**Start:** Alex; Meetings; Fundraiser planning is Processing.

**Participant prompt:** “Find whether the transcript for the Fundraiser planning meeting has been stored.”

**Intended workflow:** Open Fundraiser planning and read its processing report.

**Intended page flow:** [P11](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1950&starting-point-node-id=136%3A1950&scaling=scale-down&hide-ui=1) → [P12](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2074&starting-point-node-id=136%3A2074&scaling=scale-down&hide-ui=1) → [P13](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2160&starting-point-node-id=136%3A2160&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **2 control taps**. Fundraiser planning (1) + Processing details (1). Success: Participant locates Transcript: Stored; Summary remains In progress.

**Moderator setup/branches:** This trial freezes the Processing fixture so the target cannot disappear before observation. It does not measure the real intake or processing service.

**Pages needed:** [P11](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-1950&starting-point-node-id=136%3A1950&scaling=scale-down&hide-ui=1) — Meetings — Alex; [P12](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2074&starting-point-node-id=136%3A2074&scaling=scale-down&hide-ui=1) — Fundraiser — Processing; [P13](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2160&starting-point-node-id=136%3A2160&scaling=scale-down&hide-ui=1) — Processing report — Stored.

**Reference:** T-018; SM-03, SM-04, SM-05; E-DA Flow 3.

#### Task 4 — Find a meeting decision

**Start:** Jordan; Meetings; General meeting on Oct 7 is Ready.

**Participant prompt:** “Find the date agreed for the fundraiser event at the General meeting on October 7.”

**Intended workflow:** Open the General meeting and scroll to its Decisions.

**Intended page flow:** [P14](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2250&starting-point-node-id=136%3A2250&scaling=scale-down&hide-ui=1) → [P15](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2355&starting-point-node-id=136%3A2355&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **1 control taps**. General meeting (1); scrolling is separate. Success: Participant identifies October 23 in Decisions.

**Moderator setup/branches:** P15 is a genuinely scrollable screen with the tab bar kept outside the scrolling content; no extra tap changes to a scrolled picture.

**Pages needed:** [P14](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2250&starting-point-node-id=136%3A2250&scaling=scale-down&hide-ui=1) — Meetings — Jordan; [P15](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-2355&starting-point-node-id=136%3A2355&scaling=scale-down&hide-ui=1) — General meeting — scroll to Decisions.

**Reference:** T-021; SM-05; E-DA Flow 3.

#### Task 5 — Find personally assigned tasks

**Start:** Jordan; Meetings; All/My choice reset; baseline assignments.

**Participant prompt:** “Display only the tasks assigned to you.”

**Intended workflow:** Open Tasks and choose My tasks.

**Intended page flow:** [P16](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3596&starting-point-node-id=136%3A3596&scaling=scale-down&hide-ui=1) → [P17](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3701&starting-point-node-id=136%3A3701&scaling=scale-down&hide-ui=1) → [P18](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3795&starting-point-node-id=136%3A3795&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **2 control taps**. Tasks tab (1) + My tasks (1). Success: My tasks is selected and only Order T-shirts appears; work assigned only to other people is absent.

**Moderator setup/branches:** This is an independent baseline fixture, separate from Task 7’s new-volunteer-assignment fixture.

**Pages needed:** [P16](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3596&starting-point-node-id=136%3A3596&scaling=scale-down&hide-ui=1) — Meetings — Jordan; [P17](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3701&starting-point-node-id=136%3A3701&scaling=scale-down&hide-ui=1) — Tasks — All tasks; [P18](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3795&starting-point-node-id=136%3A3795&scaling=scale-down&hide-ui=1) — Tasks — My tasks.

**Reference:** T-024; SM-05, SM-10; E-DA Flow 5.

#### Task 6 — Find completed work

**Start:** Sam; Meetings; Done group collapsed.

**Participant prompt:** “Open the completed task named “Send the follow-up email”.”

**Intended workflow:** Open Tasks, expand Done, and open the email task.

**Intended page flow:** [P19](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3878&starting-point-node-id=136%3A3878&scaling=scale-down&hide-ui=1) → [P20](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4002&starting-point-node-id=136%3A4002&scaling=scale-down&hide-ui=1) → [P21](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4115&starting-point-node-id=136%3A4115&scaling=scale-down&hide-ui=1) → [P22](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4239&starting-point-node-id=136%3A4239&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **3 control taps**. Tasks tab (1) + Done group (1) + email task (1). Success: Send the follow-up email detail opens with State: Done.

**Moderator setup/branches:** Record any scrolling separately from the Done-group tap.

**Pages needed:** [P19](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-3878&starting-point-node-id=136%3A3878&scaling=scale-down&hide-ui=1) — Meetings — Sam; [P20](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4002&starting-point-node-id=136%3A4002&scaling=scale-down&hide-ui=1) — Tasks — Done collapsed; [P21](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4115&starting-point-node-id=136%3A4115&scaling=scale-down&hide-ui=1) — Tasks — Done expanded; [P22](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4239&starting-point-node-id=136%3A4239&scaling=scale-down&hide-ui=1) — Completed email task — Sam.

**Reference:** T-025; SM-10; E-DA Flow 5.

#### Task 7 — Discover a new assignment

**Start:** Jordan; Meetings; Tasks badge 1; My tasks was retained before this trial. Recruit volunteers is the only task assigned to Jordan in this isolated fixture.

**Participant prompt:** “Open the task that was just assigned to you.”

**Intended workflow:** Open Tasks and open Recruit volunteers, marked For you.

**Intended page flow:** [P23](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4346&starting-point-node-id=136%3A4346&scaling=scale-down&hide-ui=1) → [P24](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4450&starting-point-node-id=136%3A4450&scaling=scale-down&hide-ui=1) → [P25](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4522&starting-point-node-id=136%3A4522&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **2 control taps**. Tasks tab (1) + Recruit volunteers (1). Success: Recruit volunteers detail opens. The Tasks badge clears on tab entry; For you clears after the task is opened.

**Moderator setup/branches:** Back opens P26, where Recruit volunteers remains but For you is cleared. P24 shows only Recruit volunteers and Done 0; no filter-selection tap is required in this prepared start.

**Pages needed:** [P23](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4346&starting-point-node-id=136%3A4346&scaling=scale-down&hide-ui=1) — Meetings — Tasks badge 1; [P24](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4450&starting-point-node-id=136%3A4450&scaling=scale-down&hide-ui=1) — My tasks — Recruit volunteers, For you; [P25](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4522&starting-point-node-id=136%3A4522&scaling=scale-down&hide-ui=1) — Recruit volunteers — opened; [P26](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4613&starting-point-node-id=136%3A4613&scaling=scale-down&hide-ui=1) — My tasks — For you cleared.

**Reference:** T-027 with the existing volunteers-only My tasks test fixture; SM-05, SM-10; E-DA Flow 5.

#### Task 8 — Compare task history

**Start:** Alex; Book the venue detail; both history records collapsed.

**Participant prompt:** “Tell me when was "Book the venue" task created.”

**Intended workflow:** Open History and expand both dated records.

**Intended page flow:** [P27](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4694&starting-point-node-id=136%3A4694&scaling=scale-down&hide-ui=1) → [P28](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4802&starting-point-node-id=136%3A4802&scaling=scale-down&hide-ui=1) → [P29](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4871&starting-point-node-id=136%3A4871&scaling=scale-down&hide-ui=1) → [P30](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4952&starting-point-node-id=136%3A4952&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **3 control taps**. History (1) + Oct 14 row (1) + Oct 7 row (1). Success: Both dated history records are expanded. Participant identifies Open → In progress and the changed overview; the due date remains Oct 23 and the assignee remains Alex.

**Moderator setup/branches:** Expanding Oct 7 first is equally valid: P27 → P28 → P31 → P30, also 3 taps. Both records can remain open; scroll to read their complete contents.

**Pages needed:** [P27](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4694&starting-point-node-id=136%3A4694&scaling=scale-down&hide-ui=1) — Book the venue — current task; [P28](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4802&starting-point-node-id=136%3A4802&scaling=scale-down&hide-ui=1) — History — both collapsed; [P29](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4871&starting-point-node-id=136%3A4871&scaling=scale-down&hide-ui=1) — History — Oct 14 expanded; [P30](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-4952&starting-point-node-id=136%3A4952&scaling=scale-down&hide-ui=1) — History — both expanded; [P31](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5044&starting-point-node-id=136%3A5044&scaling=scale-down&hide-ui=1) — History — Oct 7 expanded.

**Reference:** T-088; SM-08, SM-10; E-DA Flows 3 and 5.

#### Task 9 — Restrict meeting and created tasks

**Start:** Alex; General meeting detail; meeting and all four created tasks are Everyone; Jordan holds Order T-shirts.

**Participant prompt:** “Restrict the General meeting and every task it created to executives.”

**Intended workflow:** Open audience settings, choose Executives only, enable applying the change to created tasks, and save.

**Intended page flow:** [P32](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5152&starting-point-node-id=136%3A5152&scaling=scale-down&hide-ui=1) → [P33](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5293&starting-point-node-id=136%3A5293&scaling=scale-down&hide-ui=1) → [P34](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5334&starting-point-node-id=136%3A5334&scaling=scale-down&hide-ui=1) → [P35](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5377&starting-point-node-id=136%3A5377&scaling=scale-down&hide-ui=1) → [P36](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5423&starting-point-node-id=136%3A5423&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **4 control taps**. Who can see this (1) + Executives only (1) + apply switch (1) + Save (1). Success: The meeting and all four created tasks become Executives only, including the completed email task. Jordan is removed from Order T-shirts.

**Moderator setup/branches:** Scroll to Executive controls on P32. P37–P40 are optional result-verification branches reached from the saved meeting; those extra taps are not required to commit the change. P41/P65 are the discard branches for the two editing states. Ask a neutral consequence prediction before Save and record its time separately.

**Pages needed:** [P32](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5152&starting-point-node-id=136%3A5152&scaling=scale-down&hide-ui=1) — General meeting — Everyone; [P33](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5293&starting-point-node-id=136%3A5293&scaling=scale-down&hide-ui=1) — Audience — unchanged; [P34](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5334&starting-point-node-id=136%3A5334&scaling=scale-down&hide-ui=1) — Executives only — apply switch off; [P35](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5377&starting-point-node-id=136%3A5377&scaling=scale-down&hide-ui=1) — Executives only — apply switch on; [P36](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5423&starting-point-node-id=136%3A5423&scaling=scale-down&hide-ui=1) — General meeting — restriction saved; [P37](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5565&starting-point-node-id=136%3A5565&scaling=scale-down&hide-ui=1) — Book the venue — restricted; [P38](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5674&starting-point-node-id=136%3A5674&scaling=scale-down&hide-ui=1) — Order T-shirts — Jordan removed; [P39](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5776&starting-point-node-id=136%3A5776&scaling=scale-down&hide-ui=1) — AV rental — restricted; [P40](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5876&starting-point-node-id=136%3A5876&scaling=scale-down&hide-ui=1) — Completed email — restricted; [P41](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-5968&starting-point-node-id=136%3A5968&scaling=scale-down&hide-ui=1) — Discard changes confirmation; [P65](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=142-58&starting-point-node-id=142%3A58&scaling=scale-down&hide-ui=1) — discard confirmation preserving the earlier draft.

**Reference:** T-035; SM-06, SM-09; E-DA Flow 7.

#### Task 10 — Add a task assignee

**Start:** Alex; Book the venue detail; Alex is the only assignee.

**Participant prompt:** “Assign Jordan Lee to task named  “Book the venue” while keeping Alex assigned.”

**Intended workflow:** Open Assign, select Jordan, and save.

**Intended page flow:** [P42](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6061&starting-point-node-id=136%3A6061&scaling=scale-down&hide-ui=1) → [P43](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6169&starting-point-node-id=136%3A6169&scaling=scale-down&hide-ui=1) → [P44](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6220&starting-point-node-id=136%3A6220&scaling=scale-down&hide-ui=1) → [P45](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6273&starting-point-node-id=136%3A6273&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **3 control taps**. Assign (1) + Jordan Lee (1) + Save (1). Success: The task lists Alex and Jordan; task state and audience remain unchanged.

**Moderator setup/branches:** Rows stay in place while editing. Selecting Jordan again undoes the draft selection. P46 is the discard branch.

**Pages needed:** [P42](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6061&starting-point-node-id=136%3A6061&scaling=scale-down&hide-ui=1) — Book the venue — Alex assigned; [P43](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6169&starting-point-node-id=136%3A6169&scaling=scale-down&hide-ui=1) — Assign people — unchanged; [P44](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6220&starting-point-node-id=136%3A6220&scaling=scale-down&hide-ui=1) — Assign people — Jordan selected; [P45](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6273&starting-point-node-id=136%3A6273&scaling=scale-down&hide-ui=1) — Book the venue — Alex and Jordan; [P46](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6382&starting-point-node-id=136%3A6382&scaling=scale-down&hide-ui=1) — Discard changes confirmation.

**Reference:** T-037; SM-09; E-DA Flow 7.

#### Task 11 — Promote a member

**Start:** Alex, the leader; Organization; Jordan is a Member.

**Participant prompt:** “Make Jordan Lee an executive.”

**Intended workflow:** Open People, manage Jordan, choose Executive, and save.

**Intended page flow:** [P47](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6460&starting-point-node-id=136%3A6460&scaling=scale-down&hide-ui=1) → [P48](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6550&starting-point-node-id=136%3A6550&scaling=scale-down&hide-ui=1) → [P49](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6622&starting-point-node-id=136%3A6622&scaling=scale-down&hide-ui=1) → [P50](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6656&starting-point-node-id=136%3A6656&scaling=scale-down&hide-ui=1) → [P51](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6692&starting-point-node-id=136%3A6692&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **4 control taps**. People (1) + Jordan’s Manage row (1) + Executive (1) + Save (1). Success: Jordan appears under Executives; Alex remains Leader.

**Moderator setup/branches:** P50 shows the access consequence before Save. P52 is the discard branch.

**Pages needed:** [P47](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6460&starting-point-node-id=136%3A6460&scaling=scale-down&hide-ui=1) — Organization — Alex leader; [P48](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6550&starting-point-node-id=136%3A6550&scaling=scale-down&hide-ui=1) — People — Jordan Member; [P49](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6622&starting-point-node-id=136%3A6622&scaling=scale-down&hide-ui=1) — Jordan role — unchanged; [P50](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6656&starting-point-node-id=136%3A6656&scaling=scale-down&hide-ui=1) — Jordan role — Executive selected; [P51](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6692&starting-point-node-id=136%3A6692&scaling=scale-down&hide-ui=1) — People — promotion saved; [P52](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6764&starting-point-node-id=136%3A6764&scaling=scale-down&hide-ui=1) — Discard changes confirmation.

**Reference:** T-040; SM-09; E-DA Flow 8.

#### Task 12 — Ask and inspect supporting evidence

**Start:** Jordan; Meetings; Ask is empty.

**Participant prompt:** “Ask the app who is booking the venue and check the evidence supporting its answer.”

**Intended workflow:** Open Ask, ask who is booking the venue, and open the October 14 supporting source.

**Intended page flow:** [P53](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6829&starting-point-node-id=136%3A6829&scaling=scale-down&hide-ui=1) → [P54](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6934&starting-point-node-id=136%3A6934&scaling=scale-down&hide-ui=1) → [P55](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6995&starting-point-node-id=136%3A6995&scaling=scale-down&hide-ui=1) → [P56](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7055&starting-point-node-id=136%3A7055&scaling=scale-down&hide-ui=1) → [P57](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7128&starting-point-node-id=136%3A7128&scaling=scale-down&hide-ui=1) → [P58](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7200&starting-point-node-id=136%3A7200&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **4 control taps**. Ask tab (1) + venue example or question field (1) + Ask button (1) + Oct 14 source (1). Success: Participant identifies Alex Kim and inspects the Oct 14 supporting passage. The restricted meeting’s title is absent; its origin reads Update on Oct 14 without a link.

**Moderator setup/branches:** P56 → P57 is automatic after a simulated 3 seconds and adds 0 taps. The field/example supplies the prepared question; record intended wording separately. Opening the current task on P59 is optional and makes that extended route 5 taps. Back returns Source → same answer on the Ask stack.

**Pages needed:** [P53](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6829&starting-point-node-id=136%3A6829&scaling=scale-down&hide-ui=1) — Meetings — Jordan; [P54](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6934&starting-point-node-id=136%3A6934&scaling=scale-down&hide-ui=1) — Ask — empty; [P55](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-6995&starting-point-node-id=136%3A6995&scaling=scale-down&hide-ui=1) — Ask — venue question entered; [P56](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7055&starting-point-node-id=136%3A7055&scaling=scale-down&hide-ui=1) — Ask — Working; [P57](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7128&starting-point-node-id=136%3A7128&scaling=scale-down&hide-ui=1) — Ask — venue answer; [P58](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7200&starting-point-node-id=136%3A7200&scaling=scale-down&hide-ui=1) — Source — Oct 14, member; [P59](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7266&starting-point-node-id=136%3A7266&scaling=scale-down&hide-ui=1) — Current venue task — Ask stack.

**Reference:** T-043 + T-046; optional continuation T-047; SM-06, SM-11, SM-12, SM-13; E-DA Flow 6.

#### Task 13 — Transfer leadership — Stretch

**Start:** Alex, the leader; People; Jordan is a Member; Stretch controls enabled.

**Participant prompt:** “Hand leadership of Demo Student Club to Jordan Lee.”

**Intended workflow:** Manage Jordan, choose Transfer leadership, and confirm Transfer.

**Intended page flow:** [P60](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7412&starting-point-node-id=136%3A7412&scaling=scale-down&hide-ui=1) → [P61](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7484&starting-point-node-id=136%3A7484&scaling=scale-down&hide-ui=1) → [P62](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7525&starting-point-node-id=136%3A7525&scaling=scale-down&hide-ui=1) → [P63](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7577&starting-point-node-id=136%3A7577&scaling=scale-down&hide-ui=1).

**Evaluation:** Minimum **3 control taps**. Jordan’s Manage row (1) + Transfer leadership (1) + Transfer (1). Success: Jordan becomes Leader and Executive; Alex remains Executive. Only the new leader can edit executive roles.

**Moderator setup/branches:** Cancel on P62 returns to P61 without changing roles. Before confirmation, ask a neutral consequence prediction and score it separately.

**Pages needed:** [P60](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7412&starting-point-node-id=136%3A7412&scaling=scale-down&hide-ui=1) — People — Alex leader; [P61](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7484&starting-point-node-id=136%3A7484&scaling=scale-down&hide-ui=1) — Manage Jordan — Stretch; [P62](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7525&starting-point-node-id=136%3A7525&scaling=scale-down&hide-ui=1) — Transfer leadership confirmation; [P63](https://www.figma.com/proto/lZgId19xmFJ3PXgLBLcVNG/Ingenious-Meetings?node-id=136-7577&starting-point-node-id=136%3A7577&scaling=scale-down&hide-ui=1) — People — Jordan leader.

**Reference:** T-079; SM-16, Stretch; E-DA Flow 8.

### e2. Post-test debriefing questionnaire

1. Overall, how satisfied were you with the design? 1 very dissatisfied–7 very satisfied. What most influenced your rating?
2. Which task felt easiest and which felt hardest? Why?
3. Were any labels, controls or locations different from what you expected?
4. When were you unsure what to select?
5. How confident are you that you could repeat these activities without help? 1 not confident–7 very confident.
6. Compared with your current way of remembering meeting decisions and tracking work, what would this app help you do? What is missing?
7. Would you want to use it for your organization? What single change would help most?
8. Was any text or control hard to read or identify on the test device?
9. Is there anything else you want us to know, or anything you want removed from your study record?

Thank the participant. Report findings only for these 13 tasks and the observed mockup conditions. Separate participant errors from inactive prototype routes and moderator assistance; report control taps as prototype observations, rather than finished-app measurements.


## 7. Usability Test Pilot Run Video

link: [https://youtu.be/d919dMoN_Qw](https://youtu.be/d919dMoN_Qw)
