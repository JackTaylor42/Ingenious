# Exhibit E-DB: Screen Mockups for Usability Testing (index)

**Source:** E-DA version 9 (UX interactions specification). **Files:** 242 SVG files in `docs/ux/screens/svg/`, one per screen state, iPhone portrait 390 by 844 points; PNG previews of every file are in `docs/ux/screens/png/`; everything is produced by `docs/ux/screens/gen_screens.py`.

**Conventions.** Each file is a standalone, minimal, low-fidelity screen with no arrows, callouts or annotations. Tab roots use a large title; pushed screens use a short inline title that names the kind of screen ("Meeting", "Task", "Source", "History", "People", "Processing details", "Zoom connection") with the item's full name as the first line of content, and a short Back label naming the screen or tab it came from (it falls back to "Back" when the full label would crowd the centered title). Sheets show a grabber, Cancel at top left and the confirming action at top right (plain secondary-label text when disabled) over a dimmed strip of the screen behind; the Register form is an inset grouped form with the label at the left of each row. Blue is used only on tappable things, red only for problems, overdue and destructive actions (plus the Meetings tab badge, which counts Problem meetings), and orange only for the banner fill and the warning symbol. The Tasks tab badge is dark gray because E-DA allows red only for those three meanings; switches are green when on (system color). Empty, error and Not found states share one pattern: a centered symbol, one sentence and, where it helps, one blue button. Rows that push show a right chevron; rows that expand in place show a down chevron that turns up when open. Symbols are simple line stand-ins for the SF Symbols named in E-DA rule 14; in SCR-05, "Not applied" and the zero-count "Tasks found" row use a neutral gray circle with a dash as a stand-in, because E-DA names symbols only for good, failed and waiting rows, and "Registered by" has no symbol. Rows are at least 60 points tall and every tappable control at least 44 points (segmented controls are drawn 44 points tall; the Ask button is a 64 by 44 pill); text wraps instead of truncating, and tag text is in the primary label color. A full-width pink line under the navigation bar is the failure line with its Dismiss button; a disabled button keeps secondary-label text with a thin outline. A screen that is longer than the phone is drawn in full and the viewport clips it at the tab bar; a thin scroll indicator sits at the right edge and a second file with the suffix `-scrolled` shows the same screen scrolled to its end, with content running up under a navigation bar that is a 92 percent white fill with a hairline. Ask threads are shown scrolled so the newest card is visible. Four screens (Tasks, a Ready meeting, a task and an answered question) are also drawn at an accessibility text size, about 1.5 times larger. Dates show month and day only, "today" is Oct 16, and meetings whose time E-DA does not give are shown at 6:00 PM, the General meeting's time. States marked Stretch are not part of the baseline build. Interactions are not described here; E-DA does that.
| File | Screen | State or role | E-DA section |
| --- | --- | --- | --- |
| `SCR-01-welcome.svg` | SCR-01 | Welcome, starting roles | §8 SCR-01; §5.1 |
| `SCR-01-welcome-jordan-executive.svg` | SCR-01 | Welcome after the leader made Jordan Lee an executive (current roles shown) | §8 SCR-01; §5.1 |
| `SCR-02-list-empty.svg` | SCR-02 | Empty: no meetings yet (symbol, sentence, blue button) | §8 SCR-02 States; §3 rule 8 |
| `SCR-02-list-error.svg` | SCR-02 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-02-list-executive.svg` | SCR-02 | Executive (Alex or Sam), starting data, Meetings badge 2, no banner | §8 SCR-02; §3 rules 14, 16; §5.2, 5.3 |
| `SCR-02-list-executive-banner.svg` | SCR-02 | Executive, with the "Zoom needs reconnecting" banner row | §8 SCR-02; §7 Flow 1 |
| `SCR-02-list-executive-fundraiser-ready.svg` | SCR-02 | Executive, after Fundraiser planning became Ready (badge still 2) | §5.3 Meeting status; §8 SCR-02 |
| `SCR-02-list-executive-just-registered.svg` | SCR-02 | Executive, after registering 987 654 321: row tagged Just registered, Waiting for transcript, at its date position | §7 Flow 2; §8 SCR-02; §5.3 Registering |
| `SCR-02-list-executive-just-registered-scrolled.svg` | SCR-02 | Executive, after registering 987 654 321: row tagged Just registered, Waiting for transcript, at its date position, scrolled to the end of the screen | §7 Flow 2; §8 SCR-02; §5.3 Registering |
| `SCR-02-list-executive-refreshing.svg` | SCR-02 | Executive, pull to refresh: the list pulled down a little with the system spinner above the first row | §3 rule 9 |
| `SCR-02-list-loading.svg` | SCR-02 | Loading: centered spinner | §3 rule 8 |
| `SCR-02-list-member.svg` | SCR-02 | Member (Jordan), starting data, Meetings badge 1, no executives-only meeting, no banner | §8 SCR-02; §3 rule 13; §5.3 Badges |
| `SCR-02-list-member-banner.svg` | SCR-02 | Member, with the banner row | §8 SCR-02; §7 Flow 1 |
| `SCR-02-list-member-no-badge.svg` | SCR-02 | Member (Jordan) after Volunteer social became Ready: no Meetings badge; Tasks badge 1 | §3 rule 16; §5.3 |
| `SCR-03-register-discard.svg` | SCR-03 | Executive, unsaved changes: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 |
| `SCR-03-register-error-already-registered.svg` | SCR-03 | Member, error under the number field: already registered | §8 SCR-03 States |
| `SCR-03-register-error-connection.svg` | SCR-03 | Member, failure not about the number: red line under the navigation bar | §3 rule 10; §8 SCR-03 States |
| `SCR-03-register-error-not-host.svg` | SCR-03 | Member, error under the number field: not the host | §8 SCR-03 States |
| `SCR-03-register-error-personal-number.svg` | SCR-03 | Executive, error under the number field: personal meeting number | §8 SCR-03 States |
| `SCR-03-register-error-unknown.svg` | SCR-03 | Executive, error under the number field (hint hidden): unknown to Zoom | §8 SCR-03 States |
| `SCR-03-register-error-zoom-not-connected.svg` | SCR-03 | Executive, error under the number field: Zoom isn't connected, with the Connect Zoom row (blue, chevron) | §8 SCR-03 States; §3 rule 3; §5.1 Zoom link state |
| `SCR-03-register-executive-after-zoom-connected.svg` | SCR-03 | Executive, back on the form after connecting Zoom inside the sheet: typed values and choice kept, error gone | §8 SCR-03 States; §8 SCR-16 States |
| `SCR-03-register-executive-empty.svg` | SCR-03 | Executive, empty form (gray placeholder "9 to 11 digits", Register disabled), Who can see it control shown | §8 SCR-03 |
| `SCR-03-register-executive-executives-only.svg` | SCR-03 | Executive, Executives only chosen (no extra line) | §8 SCR-03 |
| `SCR-03-register-executive-filled.svg` | SCR-03 | Executive, number and title filled (Register enabled) | §8 SCR-03; §5.3 Registering |
| `SCR-03-register-executive-registering.svg` | SCR-03 | Executive, registering: spinner in place of Register, fields locked | §8 SCR-03 States |
| `SCR-03-register-executive-title-keyboard.svg` | SCR-03 | Executive, typing the title: text keyboard open, Register enabled | §8 SCR-03 |
| `SCR-03-register-executive-typing.svg` | SCR-03 | Executive, typing the number: number pad open with the Done bar above it, Register still disabled (7 digits) | §8 SCR-03 |
| `SCR-03-register-member-empty.svg` | SCR-03 | Member, empty form (Register disabled), plain visibility line, no control | §8 SCR-03 |
| `SCR-03-register-member-filled.svg` | SCR-03 | Member, number filled, title left empty (Register enabled) | §8 SCR-03 |
| `SCR-04-detail-error.svg` | SCR-04 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-04-detail-loading.svg` | SCR-04 | Loading: centered spinner | §3 rule 8 |
| `SCR-04-detail-problem-lostzoom-executive.svg` | SCR-04 | Problem (Zoom access lost), executive who did not register it: Process again disabled with reason | §3 rule 17; §3 rule 12 |
| `SCR-04-detail-problem-lostzoom-member.svg` | SCR-04 | Problem (Zoom access lost), member who did not register it: reason only | §3 rule 17 |
| `SCR-04-detail-problem-lostzoom-registrant.svg` | SCR-04 | Problem (Zoom access lost), registrant (Jordan, a member): Reconnect Zoom row (blue, chevron), no Process again | §3 rules 3, 17; §7 Flow 4 |
| `SCR-04-detail-problem-nozoom-executive.svg` | SCR-04 | Problem (no transcript), executive who did not register it (Sam): Process again (Drawn the same as the registrant view because E-DA gives both the same action) | §3 rule 17; §7 Flow 4 |
| `SCR-04-detail-problem-nozoom-member.svg` | SCR-04 | Problem (no transcript), member: reason only, no action | §3 rule 17; §3 rule 12 |
| `SCR-04-detail-problem-nozoom-processing-again.svg` | SCR-04 | Problem (no transcript), executive: Process again tapped, spinner on the button | §8 SCR-04 Actions |
| `SCR-04-detail-problem-nozoom-registrant.svg` | SCR-04 | Problem (no transcript), registrant (Alex): Process again | §3 rule 17; §7 Flow 4; §8 SCR-04 Problem |
| `SCR-04-detail-problem-start-error.svg` | SCR-04 | Problem, executive: Process again could not be started, red line with Dismiss | §8 SCR-04 States |
| `SCR-04-detail-processing-alumni-executive.svg` | SCR-04 | Processing, Alumni mixer after Process again, executive | §5.3 Meeting status; §8 SCR-04 Actions |
| `SCR-04-detail-processing-executive.svg` | SCR-04 | Processing, Fundraiser planning, executive | §8 SCR-04 Processing |
| `SCR-04-detail-processing-member.svg` | SCR-04 | Processing, member | §8 SCR-04 Processing |
| `SCR-04-detail-processing-volunteer-member.svg` | SCR-04 | Processing, Volunteer social after Zoom was reconnected, member (Jordan) | §5.3 Meeting status; §8 SCR-04 |
| `SCR-04-detail-ready-alumni-executive.svg` | SCR-04 | Ready, Alumni mixer after Process again succeeded, executive | §5.3 Meeting status; §8 SCR-04 |
| `SCR-04-detail-ready-fundraiser-executive.svg` | SCR-04 | Ready, Fundraiser planning after it finished processing, executive | §5.3 Meeting status; §8 SCR-04 |
| `SCR-04-detail-ready-general-executive.svg` | SCR-04 | Ready, General meeting, executive: four tasks tagged New, summary, Processing details, Executive controls | §8 SCR-04 Ready; §5.2 |
| `SCR-04-detail-ready-general-executive-large-text.svg` | SCR-04 | Ready, General meeting, executive, at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-04 Ready |
| `SCR-04-detail-ready-general-executive-large-text-scrolled.svg` | SCR-04 | Ready, General meeting, executive, at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-04 Ready |
| `SCR-04-detail-ready-general-executive-scrolled.svg` | SCR-04 | Ready, General meeting, executive: four tasks tagged New, summary, Processing details, Executive controls, scrolled to the end of the screen | §8 SCR-04 Ready; §5.2 |
| `SCR-04-detail-ready-general-member.svg` | SCR-04 | Ready, General meeting, member: no Executive controls | §8 SCR-04 Roles; §3 rule 12 |
| `SCR-04-detail-ready-general-member-no-tasks.svg` | SCR-04 | Ready, General meeting, member, after its tasks became Executives only: "No tasks to show for this meeting." | §8 SCR-04 Ready; §3 rule 13 |
| `SCR-04-detail-ready-general-member-scrolled.svg` | SCR-04 | Ready, General meeting, member: no Executive controls, scrolled to the end of the screen | §8 SCR-04 Roles; §3 rule 12 |
| `SCR-04-detail-ready-volunteer-member.svg` | SCR-04 | Ready, Volunteer social after Zoom was reconnected, member (Jordan); empty Decisions and People lists are not drawn | §5.3 Meeting status; §8 SCR-04 Ready |
| `SCR-04-detail-ready-weekly-executive.svg` | SCR-04 | Ready, Weekly exec meeting (Executives only tag after the date), executive: Updated task with "Changed" line, New task | §8 SCR-04 Layout, Ready; §5.2 |
| `SCR-04-detail-ready-weekly-executive-from-source.svg` | SCR-04 | Weekly exec meeting pushed from a Source origin row: Ask tab selected, Back label "Source" | §3 rule 2; §8 SCR-12 Actions |
| `SCR-04-detail-ready-weekly-executive-from-source-scrolled.svg` | SCR-04 | Weekly exec meeting pushed from a Source origin row: Ask tab selected, Back label "Source", scrolled to the end of the screen | §3 rule 2; §8 SCR-12 Actions |
| `SCR-04-detail-ready-weekly-executive-from-task.svg` | SCR-04 | Weekly exec meeting pushed from a task's "Where this came from": Tasks tab selected, Back label "Task" | §3 rule 2; §8 SCR-07 Actions |
| `SCR-04-detail-ready-weekly-executive-from-task-scrolled.svg` | SCR-04 | Weekly exec meeting pushed from a task's "Where this came from": Tasks tab selected, Back label "Task", scrolled to the end of the screen | §3 rule 2; §8 SCR-07 Actions |
| `SCR-04-detail-ready-weekly-executive-scrolled.svg` | SCR-04 | Ready, Weekly exec meeting (Executives only tag after the date), executive: Updated task with "Changed" line, New task, scrolled to the end of the screen | §8 SCR-04 Layout, Ready; §5.2 |
| `SCR-04-detail-waiting-executive.svg` | SCR-04 | Waiting for transcript, Open house planning, executive | §8 SCR-04 Waiting |
| `SCR-04-detail-waiting-just-registered.svg` | SCR-04 | Waiting for transcript, the meeting just registered (Ingenious planning session), executive | §7 Flow 2; §8 SCR-04 |
| `SCR-04-detail-waiting-member.svg` | SCR-04 | Waiting for transcript, member (no Executive controls) | §8 SCR-04 Waiting |
| `SCR-05-details-error.svg` | SCR-05 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-05-details-loading.svg` | SCR-05 | Loading: centered spinner | §3 rule 8 |
| `SCR-05-details-problem-lostzoom-executive.svg` | SCR-05 | Failed meeting (Zoom access lost), executive who did not register it: Process again disabled with reason | §8 SCR-05; §3 rule 17 |
| `SCR-05-details-problem-lostzoom-member.svg` | SCR-05 | Failed meeting (Zoom access lost), member who did not register it: reason only | §8 SCR-05 Roles; §3 rule 17 |
| `SCR-05-details-problem-lostzoom-registrant.svg` | SCR-05 | Failed meeting (Zoom access lost), registrant (Jordan): single Reconnect Zoom row (blue, chevron) below the rows | §8 SCR-05; §3 rules 3, 17 |
| `SCR-05-details-problem-nozoom-executive.svg` | SCR-05 | Failed meeting (no transcript), executive who did not register it (Sam): Process again below the rows (Drawn the same as the registrant view because E-DA gives both the same action) | §8 SCR-05; §3 rule 17 |
| `SCR-05-details-problem-nozoom-member.svg` | SCR-05 | Failed meeting (no transcript), member: reason only, no action | §8 SCR-05 Roles; §3 rule 17 |
| `SCR-05-details-problem-nozoom-processing-again.svg` | SCR-05 | Failed meeting, Process again tapped: spinner on the button | §8 SCR-05 States |
| `SCR-05-details-problem-nozoom-registrant.svg` | SCR-05 | Failed meeting (no transcript), registrant: red triangle on the failed row, neutral dash symbol on the zero-count row, Process again below the rows | §8 SCR-05; §3 rule 17 |
| `SCR-05-details-problem-start-error.svg` | SCR-05 | Failed meeting, Process again could not be started: red line with Dismiss | §8 SCR-05 States |
| `SCR-05-details-processing.svg` | SCR-05 | Processing: transcript stored, summary in progress | §8 SCR-05 |
| `SCR-05-details-ready-general.svg` | SCR-05 | Ready meeting (General meeting): every row starts with its symbol; 4 created 0 changed, items left out, not applied | §8 SCR-05; §5.2 Processing report |
| `SCR-05-details-ready-general-member-restricted.svg` | SCR-05 | Ready meeting (General meeting), member, after its tasks became Executives only: 0 created, 0 changed and no Not applied row (Reachable by turning the switch on in SCR-09; the left-out row stays because it is not about a task) | §8 SCR-05 Layout; §3 rule 13; §8 SCR-09 Layout |
| `SCR-05-details-ready-weekly-executive.svg` | SCR-05 | Ready meeting (Weekly exec meeting), executive: 1 created, 1 changed; no left-out rows | §8 SCR-05; §5.2 |
| `SCR-05-details-waiting.svg` | SCR-05 | Waiting for transcript: clock symbols on the waiting rows | §8 SCR-05 Reasons |
| `SCR-06-tasks-all-empty.svg` | SCR-06 | Empty: All tasks, none at all | §8 SCR-06 States |
| `SCR-06-tasks-all-executive.svg` | SCR-06 | All tasks, executive, Done collapsed (count 1, down chevron), overdue in red, Executives only tag | §8 SCR-06; §3 rules 3, 14 |
| `SCR-06-tasks-all-executive-done-expanded.svg` | SCR-06 | All tasks, executive, Done expanded (chevron turned up) | §8 SCR-06 |
| `SCR-06-tasks-all-executive-for-you.svg` | SCR-06 | All tasks, executive (Sam) after Prepare the sponsor pitch appeared: row tagged For you | §3 rule 16; §5.3 Badges |
| `SCR-06-tasks-all-executive-large-text.svg` | SCR-06 | All tasks, executive, at an accessibility text size (about 1.5 times larger): rows grow and wrap | §3 rules 5, 15; §8 SCR-06 |
| `SCR-06-tasks-all-executive-large-text-scrolled.svg` | SCR-06 | All tasks, executive, at an accessibility text size (about 1.5 times larger): rows grow and wrap, scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-06 |
| `SCR-06-tasks-all-member.svg` | SCR-06 | All tasks, member (no executives-only task) | §8 SCR-06 Roles |
| `SCR-06-tasks-all-member-for-you.svg` | SCR-06 | All tasks, member (Jordan) after Recruit volunteers appeared: row tagged For you (tab badge already cleared) | §3 rule 16; §5.3 Badges |
| `SCR-06-tasks-all-none-open.svg` | SCR-06 | All tasks, none open: "Nothing open." and the Done group | §8 SCR-06 States |
| `SCR-06-tasks-error.svg` | SCR-06 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-06-tasks-loading.svg` | SCR-06 | Loading: centered spinner | §3 rule 8 |
| `SCR-06-tasks-my-empty.svg` | SCR-06 | Empty: My tasks, none at all | §8 SCR-06 States |
| `SCR-06-tasks-my-executive.svg` | SCR-06 | My tasks, executive (Alex); Done count 0 has no chevron | §8 SCR-06 |
| `SCR-06-tasks-my-member.svg` | SCR-06 | My tasks, member (Jordan) | §8 SCR-06 |
| `SCR-06-tasks-my-none-open.svg` | SCR-06 | My tasks, none open: "Nothing open is assigned to you." and the Done group | §8 SCR-06 States |
| `SCR-07-task-av-overdue-executive.svg` | SCR-07 | Confirm the AV rental (Open, overdue Oct 15 in red), executive, History · 1 entry | §8 SCR-07; §3 rule 14 |
| `SCR-07-task-av-overdue-executive-scrolled.svg` | SCR-07 | Confirm the AV rental (Open, overdue Oct 15 in red), executive, History · 1 entry, scrolled to the end of the screen | §8 SCR-07; §3 rule 14 |
| `SCR-07-task-email-done-member.svg` | SCR-07 | Send the follow-up email (Done, no to-dos), member, History · 1 entry | §8 SCR-07; §5.2 |
| `SCR-07-task-error.svg` | SCR-07 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-07-task-loading.svg` | SCR-07 | Loading: centered spinner | §3 rule 8 |
| `SCR-07-task-pitch-executive.svg` | SCR-07 | Prepare the sponsor pitch (scripted, from Fundraiser planning), executive (Sam) | §5.3 Meeting status; §8 SCR-07 |
| `SCR-07-task-pitch-executive-scrolled.svg` | SCR-07 | Prepare the sponsor pitch (scripted, from Fundraiser planning), executive (Sam), scrolled to the end of the screen | §5.3 Meeting status; §8 SCR-07 |
| `SCR-07-task-speaker-executive.svg` | SCR-07 | Book the alumni speaker (scripted, from Alumni mixer), executive (Sam) | §5.3 Meeting status; §8 SCR-07 |
| `SCR-07-task-speaker-executive-scrolled.svg` | SCR-07 | Book the alumni speaker (scripted, from Alumni mixer), executive (Sam), scrolled to the end of the screen | §5.3 Meeting status; §8 SCR-07 |
| `SCR-07-task-sponsor-executive.svg` | SCR-07 | Review sponsor contracts (Executives only tag after the name), executive, History · 1 entry | §8 SCR-07; §5.2 |
| `SCR-07-task-sponsor-executive-scrolled.svg` | SCR-07 | Review sponsor contracts (Executives only tag after the name), executive, History · 1 entry, scrolled to the end of the screen | §8 SCR-07; §5.2 |
| `SCR-07-task-tshirts-no-people-executive.svg` | SCR-07 | Order T-shirts after everyone was unassigned: "No one is assigned yet.", executive | §8 SCR-07; §8 SCR-10 |
| `SCR-07-task-tshirts-no-people-executive-scrolled.svg` | SCR-07 | Order T-shirts after everyone was unassigned: "No one is assigned yet.", executive, scrolled to the end of the screen | §8 SCR-07; §8 SCR-10 |
| `SCR-07-task-venue-after-assign-executive.svg` | SCR-07 | Book the venue after Jordan Lee was assigned: two people, History · 3 entries, executive | §8 SCR-07; §8 SCR-08 |
| `SCR-07-task-venue-after-assign-executive-scrolled.svg` | SCR-07 | Book the venue after Jordan Lee was assigned: two people, History · 3 entries, executive, scrolled to the end of the screen | §8 SCR-07; §8 SCR-08 |
| `SCR-07-task-venue-executive.svg` | SCR-07 | Book the venue (In progress), executive: Assign, both origins tappable, History · 2 entries, Executive controls | §8 SCR-07; §5.2 |
| `SCR-07-task-venue-executive-from-meeting.svg` | SCR-07 | Book the venue pushed from a meeting: Meetings tab selected, Back label "Meeting" | §3 rule 2; §8 SCR-04 Actions |
| `SCR-07-task-venue-executive-from-meeting-scrolled.svg` | SCR-07 | Book the venue pushed from a meeting: Meetings tab selected, Back label "Meeting", scrolled to the end of the screen | §3 rule 2; §8 SCR-04 Actions |
| `SCR-07-task-venue-executive-from-source.svg` | SCR-07 | Book the venue pushed from a Source with Open task: Ask tab selected, Back label "Source" | §3 rule 2; §8 SCR-12 Actions |
| `SCR-07-task-venue-executive-from-source-scrolled.svg` | SCR-07 | Book the venue pushed from a Source with Open task: Ask tab selected, Back label "Source", scrolled to the end of the screen | §3 rule 2; §8 SCR-12 Actions |
| `SCR-07-task-venue-executive-large-text.svg` | SCR-07 | Book the venue, executive, at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-07 |
| `SCR-07-task-venue-executive-large-text-scrolled.svg` | SCR-07 | Book the venue, executive, at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-07 |
| `SCR-07-task-venue-executive-scrolled.svg` | SCR-07 | Book the venue (In progress), executive: Assign, both origins tappable, History · 2 entries, Executive controls, scrolled to the end of the screen | §8 SCR-07; §5.2 |
| `SCR-07-task-venue-member.svg` | SCR-07 | Book the venue, member: no Assign, no Executive controls; hidden origin reads "Update on Oct 14" in the primary color | §8 SCR-07 Roles; §3 rule 13 |
| `SCR-07-task-venue-member-scrolled.svg` | SCR-07 | Book the venue, member: no Assign, no Executive controls; hidden origin reads "Update on Oct 14" in the primary color, scrolled to the end of the screen | §8 SCR-07 Roles; §3 rule 13 |
| `SCR-07-task-volunteers-member.svg` | SCR-07 | Recruit volunteers (scripted, from Volunteer social), member (Jordan) | §5.3 Meeting status; §8 SCR-07 |
| `SCR-08-history-after-assignment.svg` | SCR-08 | Book the venue, executive, after an assignment change: new top entry "Changed by Alex Kim · Oct 16" | §8 SCR-08 Layout |
| `SCR-08-history-error.svg` | SCR-08 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-08-history-executive.svg` | SCR-08 | Book the venue, executive: two entries collapsed (down chevrons), top entry tagged Current | §8 SCR-08; §5.2 |
| `SCR-08-history-executive-expanded.svg` | SCR-08 | Book the venue, executive: top entry expanded in place (chevron turned up) | §8 SCR-08 Actions |
| `SCR-08-history-loading.svg` | SCR-08 | Loading: centered spinner | §3 rule 8 |
| `SCR-08-history-member.svg` | SCR-08 | Book the venue, member: hidden source reads "Update on Oct 14" | §8 SCR-08 Roles; §3 rule 13 |
| `SCR-08-history-single-entry-av.svg` | SCR-08 | Confirm the AV rental, executive: one entry | §8 SCR-08 States |
| `SCR-08-history-single-entry-email.svg` | SCR-08 | Send the follow-up email, member: one entry (created as Done) | §8 SCR-08 States |
| `SCR-08-history-single-entry-pitch.svg` | SCR-08 | Prepare the sponsor pitch, executive (Sam): one entry | §5.3 Meeting status; §8 SCR-08 |
| `SCR-08-history-single-entry-speaker.svg` | SCR-08 | Book the alumni speaker, executive (Sam): one entry | §5.3 Meeting status; §8 SCR-08 |
| `SCR-08-history-single-entry-sponsor.svg` | SCR-08 | Review sponsor contracts, executive: one entry | §8 SCR-08 States |
| `SCR-08-history-single-entry-tshirts.svg` | SCR-08 | Order T-shirts, member: a task with one entry shows just its Created row | §8 SCR-08 States |
| `SCR-08-history-single-entry-volunteers.svg` | SCR-08 | Recruit volunteers, member (Jordan): one entry | §5.3 Meeting status; §8 SCR-08 |
| `SCR-08-history-tshirts-after-unassign.svg` | SCR-08 | Order T-shirts, executive, after Jordan Lee was unassigned or removed: two entries, newest is the assignment change (E-DA SCR-08 gives the "People: old → new" format; the new value reads "No one") | §8 SCR-08 Layout; §8 SCR-07 Layout |
| `SCR-09-visibility-meeting-discard.svg` | SCR-09 | Meeting, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 |
| `SCR-09-visibility-meeting-error.svg` | SCR-09 | Meeting, save failed: red line "Nothing was changed." with Dismiss, sheet stays open | §8 SCR-09 States; §3 rule 10 |
| `SCR-09-visibility-meeting-general-to-everyone-switch-on.svg` | SCR-09 | General meeting saved as Executives only, changed to Everyone, switch on: the four tasks | §8 SCR-09 Layout |
| `SCR-09-visibility-meeting-general-to-executives-switch-off.svg` | SCR-09 | General meeting saved as Everyone, changed to Executives only, switch off | §8 SCR-09 Layout |
| `SCR-09-visibility-meeting-general-to-executives-switch-on.svg` | SCR-09 | General meeting changed to Executives only, switch on (green): the four tasks and the member removed | §8 SCR-09 Layout |
| `SCR-09-visibility-meeting-saving.svg` | SCR-09 | Meeting, saving: spinner in place of Save | §8 SCR-09 States |
| `SCR-09-visibility-meeting-unchanged.svg` | SCR-09 | Meeting (General meeting), saved as Everyone, switch off, nothing changed (no lines) | §8 SCR-09 |
| `SCR-09-visibility-meeting-weekly-to-everyone-switch-off.svg` | SCR-09 | Weekly exec meeting saved as Executives only, changed to Everyone, switch off | §8 SCR-09 Layout |
| `SCR-09-visibility-meeting-weekly-to-everyone-switch-on.svg` | SCR-09 | Weekly exec meeting saved as Executives only, changed to Everyone, switch on: its one task | §8 SCR-09 Layout |
| `SCR-09-visibility-task-discard.svg` | SCR-09 | Task, unsaved choice: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 |
| `SCR-09-visibility-task-error.svg` | SCR-09 | Task, save failed: red line "Nothing was changed." with Dismiss, sheet stays open | §8 SCR-09 States; §3 rule 10 |
| `SCR-09-visibility-task-saving.svg` | SCR-09 | Task, saving: spinner in place of Save | §8 SCR-09 States |
| `SCR-09-visibility-task-to-everyone.svg` | SCR-09 | Task saved as Executives only, changed to Everyone | §8 SCR-09 Layout |
| `SCR-09-visibility-task-to-executives.svg` | SCR-09 | Task changed to Executives only, one member removed: consequence lines, Save enabled | §8 SCR-09 Layout |
| `SCR-09-visibility-task-to-executives-no-removal.svg` | SCR-09 | Task (Book the venue) changed to Executives only, no member on it: "No one will be removed." (The line about recording the removal in history is left out when no one is removed, because changing visibility alone records nothing (SCR-08)) | §8 SCR-09 Layout |
| `SCR-09-visibility-task-unchanged.svg` | SCR-09 | Task (Order T-shirts), saved as Everyone, nothing changed (Save disabled, no lines) | §8 SCR-09 |
| `SCR-10-assign-discard.svg` | SCR-10 | Unsaved change: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 |
| `SCR-10-assign-done-task.svg` | SCR-10 | A Done task can be assigned: every row enabled, Jordan ticked, Save enabled (E-DA only says a Done task can be assigned, so nothing is disabled) | §8 SCR-10 Layout |
| `SCR-10-assign-editing.svg` | SCR-10 | Editing: Jordan ticked but the row stays in Others until Save; Save enabled | §8 SCR-10 Layout |
| `SCR-10-assign-error.svg` | SCR-10 | Save failed: red line "Couldn't save changes." with Dismiss, sheet stays open | §8 SCR-10 States |
| `SCR-10-assign-executives-only-task.svg` | SCR-10 | Executives-only task: ordinary members disabled with "Can't hold an executives-only task" | §8 SCR-10 Layout; §3 rule 12 |
| `SCR-10-assign-none-assigned.svg` | SCR-10 | Nobody assigned yet (all people under Others) | §8 SCR-10 |
| `SCR-10-assign-saving.svg` | SCR-10 | Saving: spinner in place of Save | §8 SCR-10 States |
| `SCR-10-assign-steady.svg` | SCR-10 | Book the venue: Alex assigned (Assigned group), others listed; Save disabled | §8 SCR-10 |
| `SCR-11-ask-answered-decided.svg` | SCR-11 | Answered for a question containing "decid", one source (Book the venue · Oct 7) | §5.3 Ask |
| `SCR-11-ask-answered-shirt.svg` | SCR-11 | Answered with one source (Order T-shirts) | §5.3 Ask |
| `SCR-11-ask-answered-sponsor-executive.svg` | SCR-11 | Answered for an executive: sponsor contracts, one source | §5.3 Ask; §8 SCR-11 Roles |
| `SCR-11-ask-answered-venue.svg` | SCR-11 | Answered with two sources ("Book the venue · Oct 14" and "· Oct 7", then the passage start) | §8 SCR-11 States; §5.3 Ask |
| `SCR-11-ask-answered-venue-large-text.svg` | SCR-11 | Answered with two sources at an accessibility text size (about 1.5 times larger) | §3 rules 5, 15; §8 SCR-11 |
| `SCR-11-ask-answered-venue-large-text-scrolled.svg` | SCR-11 | Answered with two sources at an accessibility text size (about 1.5 times larger), scrolled to the end of the screen | §3 rules 5, 15; §8 SCR-11 |
| `SCR-11-ask-empty.svg` | SCR-11 | Empty: centered line, "Try asking" heading with two example rows, input bar | §8 SCR-11 Layout; §5.3 Ask |
| `SCR-11-ask-error.svg` | SCR-11 | Error: "Couldn't get an answer." with Try again on the card | §8 SCR-11 States; §3 rule 8 |
| `SCR-11-ask-example-filled.svg` | SCR-11 | An example tapped: the field is filled, Ask enabled, nothing sent yet | §8 SCR-11 Actions |
| `SCR-11-ask-keyboard.svg` | SCR-11 | Keyboard open: input bar directly above the keyboard, tab bar behind it | §8 SCR-11 Layout |
| `SCR-11-ask-not-enough-information.svg` | SCR-11 | Not enough information, no sources (example question about the budget) | §8 SCR-11 States |
| `SCR-11-ask-not-enough-information-sponsor-member.svg` | SCR-11 | Not enough information for a member asking about sponsor contracts (no sign anything was left out) | §5.3 Ask; §8 SCR-11 Roles; §3 rule 13 |
| `SCR-11-ask-stretch-answered.svg` | SCR-11 | Stretch: Conversations and Start over, "Ask a follow-up", one Right now line, no gray follow-up note | §7 Flow 9; §8 SCR-11 (Stretch) |
| `SCR-11-ask-stretch-right-now-three.svg` | SCR-11 | Stretch: an answer with three Right now lines (one per cited task, Footnote size) (Stretch only; the question and answer text are illustrative because the scripted answers cite one task) | §8 SCR-11 States (Stretch) |
| `SCR-11-ask-stretch-thread.svg` | SCR-11 | Stretch: follow-up thread, "Ask a follow-up" field, Start over and Conversations, no baseline footnote (older cards scrolled under the title) | §7 Flow 9; §8 SCR-11 (Stretch) |
| `SCR-11-ask-thread.svg` | SCR-11 | Thread of two questions, newest at the bottom | §8 SCR-11 Layout |
| `SCR-11-ask-working.svg` | SCR-11 | Working: question with "Looking through your meetings and tasks…", Ask disabled | §8 SCR-11 States |
| `SCR-12-source-error.svg` | SCR-12 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-12-source-loading.svg` | SCR-12 | Loading: centered spinner | §3 rule 8 |
| `SCR-12-source-long-passage.svg` | SCR-12 | A longer passage: six lines, then Show more (The passage text is illustrative; the demo passages are short) | §8 SCR-12 Layout |
| `SCR-12-source-sponsor-oct14-executive.svg` | SCR-12 | Source Review sponsor contracts, recorded Oct 14, executive | §5.2 Passages |
| `SCR-12-source-tshirts-oct7.svg` | SCR-12 | Source Order T-shirts, recorded Oct 7 | §5.2 Passages |
| `SCR-12-source-venue-oct14-executive.svg` | SCR-12 | Source Book the venue, recorded Oct 14, executive: origin row tappable | §8 SCR-12; §5.2 Passages |
| `SCR-12-source-venue-oct14-member.svg` | SCR-12 | Source Book the venue, recorded Oct 14, member: origin reads "Update on Oct 14", primary color, no chevron | §8 SCR-12 Roles; §3 rule 13 |
| `SCR-12-source-venue-oct7.svg` | SCR-12 | Source Book the venue, recorded Oct 7: origin General meeting is visible to everyone | §8 SCR-12; §5.2 |
| `SCR-13-org-error.svg` | SCR-13 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-13-org-executive.svg` | SCR-13 | Executive, not the leader (Sam), no banner | §8 SCR-13 |
| `SCR-13-org-leader.svg` | SCR-13 | Leader (Alex), Zoom connected, no banner; Demo only section with switches (off) | §8 SCR-13; §5.1 |
| `SCR-13-org-leader-banner.svg` | SCR-13 | Leader with the banner and the Zoom connection row showing the orange warning symbol | §8 SCR-13; §3 rule 14 |
| `SCR-13-org-loading.svg` | SCR-13 | Loading: centered spinner | §8 SCR-13 States |
| `SCR-13-org-member.svg` | SCR-13 | Member (Jordan), no banner (all rows shown) | §8 SCR-13 Roles |
| `SCR-13-org-member-banner.svg` | SCR-13 | Member with the banner | §8 SCR-13; §7 Flow 1 |
| `SCR-13-org-not-connected.svg` | SCR-13 | Leader after Zoom link state was set to Not connected: row value Not connected with warning symbol, no banner | §5.1 Zoom link state; §8 SCR-13 |
| `SCR-13-org-registered-line.svg` | SCR-13 | Leader after registering a meeting from this tab: plain, non-tappable line "Registered. It is in your Meetings list." at the top (no symbol, no divider) | §3 rule 10; §7 Flow 2 |
| `SCR-13-org-stretch-leave-leader.svg` | SCR-13 | Stretch: leader with Leave in gray and "Transfer leadership first, in People" | §3 rule 12; §8 SCR-13 (Stretch) |
| `SCR-13-org-stretch-leave-leader-scrolled.svg` | SCR-13 | Stretch: leader with Leave in gray and "Transfer leadership first, in People", scrolled to the end of the screen | §3 rule 12; §8 SCR-13 (Stretch) |
| `SCR-13-org-stretch-leave-member.svg` | SCR-13 | Stretch: member with the red Leave Demo Student Club row above Demo only | §7 Flow 8 (Stretch); §8 SCR-13 |
| `SCR-13-org-stretch-leave-member-scrolled.svg` | SCR-13 | Stretch: member with the red Leave Demo Student Club row above Demo only, scrolled to the end of the screen | §7 Flow 8 (Stretch); §8 SCR-13 |
| `SCR-13-reset-alert.svg` | SCR-13 | Demo only: alert "Restore the demo data?" with Restore (red, bold) and Cancel (blue) | §5.1 Reset demo data; §8 SCR-13 Actions |
| `SCR-13-zoom-link-state-list.svg` | SCR-13 | Demo only: the Zoom link state list (Connected / Needs reconnecting / Not connected), Connected selected (Demo control without its own screen id in E-DA; filed under SCR-13) | §5.1 Zoom link state |
| `SCR-14-people-error.svg` | SCR-14 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-14-people-executive.svg` | SCR-14 | Executive, not the leader (Sam): no Manage rows (baseline) | §8 SCR-14 table |
| `SCR-14-people-leader.svg` | SCR-14 | Leader (Alex): Manage on every other person; own row shows (You) | §8 SCR-14 table |
| `SCR-14-people-leader-jordan-executive.svg` | SCR-14 | Leader after saving Jordan Lee as Executive: Jordan now under Executives | §7 Flow 8; §8 SCR-15 |
| `SCR-14-people-loading.svg` | SCR-14 | Loading: centered spinner | §3 rule 8 |
| `SCR-14-people-member.svg` | SCR-14 | Member (Jordan): read-only list, no Manage | §8 SCR-14 Roles |
| `SCR-14-people-stretch-after-remove.svg` | SCR-14 | Stretch: after Jordan Lee was removed from the organization (no longer listed) | §8 SCR-15 Actions (Stretch) |
| `SCR-14-people-stretch-after-transfer.svg` | SCR-14 | Stretch: after leadership moved to Jordan Lee; former leader (viewer) under Executives | §8 SCR-15 States (Stretch) |
| `SCR-14-people-stretch-executive.svg` | SCR-14 | Stretch: executive (Sam) sees Manage on ordinary members | §8 SCR-14 table (Stretch) |
| `SCR-15-alert-remove.svg` | SCR-15 | Stretch: alert "Remove Jordan Lee?" with Remove (red) and Cancel | §8 SCR-15 Actions (Stretch) |
| `SCR-15-alert-transfer.svg` | SCR-15 | Stretch: alert "Transfer leadership to Jordan Lee?" with Transfer (red) and Cancel | §8 SCR-15 Actions (Stretch) |
| `SCR-15-person-discard.svg` | SCR-15 | Unsaved role change: Cancel pressed, action sheet Discard Changes / Keep Editing | §3 rule 11 |
| `SCR-15-person-error.svg` | SCR-15 | Save failed: red line "Nothing was changed." with Dismiss | §8 SCR-15 States |
| `SCR-15-person-leader-to-executive.svg` | SCR-15 | Role changed to Executive: consequence line, Save enabled | §8 SCR-15; §3 rule 10 |
| `SCR-15-person-leader-to-member.svg` | SCR-15 | Sam Rivera changed from Executive to Member: consequence line, Save enabled | §8 SCR-15; §3 rule 10 |
| `SCR-15-person-leader-unchanged.svg` | SCR-15 | Leader viewing Jordan Lee (Member): Role control, Save disabled | §8 SCR-15 |
| `SCR-15-person-saving.svg` | SCR-15 | Saving: spinner in place of Save | §8 SCR-15 States |
| `SCR-15-person-stretch-executive.svg` | SCR-15 | Stretch: leader viewing an executive: red Transfer leadership row, Remove from organization disabled (gray) with "Set the role to Member and save first." | §8 SCR-15 (Stretch) |
| `SCR-15-person-stretch-member.svg` | SCR-15 | Stretch: leader viewing an ordinary member: red Transfer leadership and Remove from organization rows | §8 SCR-15 (Stretch) |
| `SCR-15-person-stretch-remove-only.svg` | SCR-15 | Stretch: non-leader executive viewing an ordinary member: Done, role row, red Remove from organization | §8 SCR-15 (Stretch) |
| `SCR-16-zoom-cancelled.svg` | SCR-16 | Cancelled while not connected: red line "Zoom was not connected." with Dismiss, status unchanged | §8 SCR-16 States |
| `SCR-16-zoom-cancelled-reconnect.svg` | SCR-16 | Cancelled while reconnecting: red line "Zoom was not reconnected." with Dismiss | §8 SCR-16 States |
| `SCR-16-zoom-connected.svg` | SCR-16 | Connected as Alex Kim, with Reconnect Zoom as a secondary action row (pushed from the Meetings tab) | §8 SCR-16 |
| `SCR-16-zoom-error.svg` | SCR-16 | Error: "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-16-zoom-failed.svg` | SCR-16 | Failed: red line "Zoom did not confirm." with Dismiss, status unchanged | §8 SCR-16 States |
| `SCR-16-zoom-from-organization.svg` | SCR-16 | Needs reconnecting, pushed from the Organization tab (Back label and selected tab differ) | §3 rule 2; §8 SCR-16 |
| `SCR-16-zoom-in-register-sheet.svg` | SCR-16 | Not connected, pushed inside the Register a meeting sheet (sheet navigation) | §3 rule 2; §8 SCR-03 States; §8 SCR-16 |
| `SCR-16-zoom-loading.svg` | SCR-16 | Loading: centered spinner | §3 rule 8 |
| `SCR-16-zoom-needs-reconnecting.svg` | SCR-16 | Needs reconnecting, with the Reconnect Zoom button | §8 SCR-16; §7 Flow 1 |
| `SCR-16-zoom-not-connected.svg` | SCR-16 | Not connected, with the Connect Zoom button | §8 SCR-16 |
| `SCR-16-zoom-reconnected-waiting-meetings.svg` | SCR-16 | Success after reconnecting (Jordan): Connected as, plus "Meetings that were waiting on this will be tried again." | §8 SCR-16 States; §7 Flow 1 |
| `SCR-16-zoom-waiting.svg` | SCR-16 | Waiting for Zoom: spinner in place of the button | §8 SCR-16 States |
| `SCR-17-not-found.svg` | SCR-17 | Not found, reached from the Meetings list (same screen for gone and for not allowed) | §8 SCR-17; §3 rule 13 |
| `SCR-17-not-found-from-source.svg` | SCR-17 | Not found, reached from a source (only the Back label and tab differ) | §8 SCR-17; §3 rule 13 |
| `SCR-17-not-found-from-task.svg` | SCR-17 | Not found, reached from a task (only the Back label and tab differ) | §8 SCR-17; §3 rule 13 |
| `SCR-18-gate.svg` | SCR-18 | Connect Zoom gate, default | §8 SCR-18; §7 Flow 1 |
| `SCR-18-gate-cancelled.svg` | SCR-18 | Connect Zoom gate after Cancel: red line "Zoom was not connected." with Dismiss | §8 SCR-18 States |
| `SCR-18-gate-waiting.svg` | SCR-18 | Connect Zoom gate, waiting for Zoom: spinner in place of the button | §8 SCR-18 States |
| `SCR-19-conversations-empty.svg` | SCR-19 | Stretch: empty, "No saved conversations." | §8 SCR-19 States (Stretch) |
| `SCR-19-conversations-error.svg` | SCR-19 | Stretch: error, "Couldn't load this." with Try again | §3 rule 8 |
| `SCR-19-conversations-list.svg` | SCR-19 | Stretch: saved conversations, newest first, Done at top right | §8 SCR-19 (Stretch) |
| `SCR-19-conversations-loading.svg` | SCR-19 | Stretch: loading, centered spinner | §3 rule 8 |
| `SCR-19-conversations-swipe-delete.svg` | SCR-19 | Stretch: the first row swiped to reveal Delete (red) | §8 SCR-19 (Stretch) |
| `SCR-20-zoom-signin.svg` | SCR-20 | Zoom sign-in stand-in sheet: Allow and Cancel | §8 SCR-20 |
| `SCR-20-zoom-signin-over-register.svg` | SCR-20 | Stand-in sheet opened over the Register a meeting sheet (lower sheet edge visible) | §8 SCR-20 Layout |
