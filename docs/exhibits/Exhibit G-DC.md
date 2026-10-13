# Exhibit G-DC: Summary of all Goldfish 3 output (review of the E-DB mockups against E-DA)

**Who.** Goldfish 3 was two brand-new sessions acting as a Principal Native Mobile UI/UX Developer, each given E-DA and the E-DB screens as contact sheets (four 390 by 844 point screenshots per sheet, with file names) and nothing else. Each reported contradictions with E-DA, non-native patterns, cramped, low-contrast or small-target problems, missing states and anything else a tester would stumble on.

| Round | Screens | Verdict | Main findings |
| --- | --- | --- | --- |
| 1 | 169 (E-DA v7) | Substantial | History counts that did not add up; one visibility screen staged with the wrong item; inline titles that named the item; expanding rows that looked like pushing rows; custom colors for tags, disabled buttons and switches; three different empty and error patterns; a form that was not inset grouped; many missing states (loading, in-progress spinners, recovery cells, scripted tasks, keyboard, Show more, Stretch follow-up, larger text) |
| 2 | 213 (E-DA v8) | Minor | Text matched E-DA almost word for word. Open: no file showed a task, meeting or Source pushed from another screen with the right Back label; two Stretch files not reachable with the scripted data; Ask, Try again and Show more under 44 points; gray Cancel on the Zoom sheet; no Done key on the number pad; shortened inline titles; Restore in blue; checkmarks on rows that are not successes; no loading or error files for six screens |

**How the design changed.** After round 1, E-DA became v8 and E-DB was rebuilt from 169 to 213 screens. After round 2, E-DA became v9 with seven clarifications (disabled text buttons in a bar, Restore as destructive, the Updated row's fourth line, a button on the empty Meetings screen, a digit hint and Done key on the number pad, and a disabled Remove row with its reason), and E-DB grew to 242 screens: gray state words in task detail, a plain registered line, a blue Cancel on the Zoom sheet, a 44 point Ask button, Try again and Show more, no symbol on "Registered by" and a dash symbol on "Not applied", opaque navigation bars on scrolled screens, and 29 new files (task, meeting and Source pushed from each other with their Back labels, loading and error states, History after a removal, meeting versions of the visibility sheet states, a Done task in Assign, a restricted member's processing details, pull to refresh, two more larger-text screens).

**What stays on purpose.**
- The Tasks tab badge is dark gray, because E-DA allows red only for problems, overdue and destructive actions; the Meetings badge counts problem meetings and is red.
- Welcome rows are blue names, because blue marks tappable things.
- Two Stretch files (three "Right now" lines, a long passage with Show more) are illustrative: the scripted data cannot produce them, and E-DB marks them as illustrative.
- Leave Demo Student Club (Stretch) has no alert file; E-DA does not describe the tap.
- The red failure line with its Dismiss button is a custom pattern, kept on purpose; the keyboard return key is not relabeled.

**Not re-reviewed.** The loop stopped after round 2 because the verdict was Minor and the work was due. The v9 changes and the 29 new files were checked by the generator's text-width test and by looking at the changed files, not by a third Goldfish.
