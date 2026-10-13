# Exhibit G-DA: Summary of all Goldfish 1 output (usability critique of E-DA)

**Who.** Goldfish 1 was six brand-new sessions, each acting as a Principal Native Mobile UI/UX Developer and given only the current E-DA. For every screen each session gave its purpose, the most obvious tap and whether the transition is ambiguous, the top three visual elements in order, and up to three confusing things, then listed gaps and questions.

| Round | Version reviewed | Verdict | What dominated the findings |
| --- | --- | --- | --- |
| 1 | v1 | Substantial | The "hidden means absent" rule was contradicted by History, Mentioned in, chips and passages; controls were named but never placed; save, confirm and absent-versus-disabled patterns differed from sheet to sheet |
| 2 | v2 | Substantial | Hidden content handled three different ways; who may remove a member; manual task changes versus "left out"; missing state machines and demo reset; success outcomes missing |
| 3 | v3 | Substantial | Prototype behavior and data unspecified; Switch user wiped the data so roles could not be compared; error lines "above" a button that sits in the navigation bar |
| 4 | v4 | Substantial | Red-line position collided with helper text; custom parts versus "standard controls only"; Ask thread leaked an executives-only answer across Switch user; no passage text; duplicate-looking citations |
| 5 | v5 | Substantial | Almost entirely internal contradictions and test-data mistakes (3 new tasks versus 4; "no one assigned" versus Jordan assigned); unreachable error states; request for wireframes |
| 6 | v6 | Substantial ("I could build roughly 80 percent of this tomorrow") | Small contradictions and wrong examples; one product decision (the visibility policy) that the spec itself flags |

**How the design changed because of it.** The spec gained a single rule for what a member may learn about an executives-only meeting; one confirm-and-save pattern for every sheet; a fixed navigation rule (the app never switches tabs by itself); a status table with words, symbols and colors; a full prototype section with seed meetings, tasks, overviews, passages, scripted timers, Ask answers and Demo only controls; tab badges as the only notifications; explicit empty-state grids; a Zoom gate and a stand-in sign-in sheet so both outcomes can be tested; and a role-by-reason table for recovering a failed meeting.

**What was not resolved.** The reviewers kept returning "Substantial" because each round found fresh small contradictions or wanted more detail, not because the structure was in doubt. The loop was stopped after round 6 for time. The last round's findings were fixed in v7 but not re-reviewed by a seventh fresh session. One decision remains for the team: whether text recorded about a task may be shown to members when it came from an executives-only meeting (assumption 5 in E-DA).

**Later changes.** After this loop, E-DA moved to v8 and v9 because of Goldfish 3's review of the mockups (G-DC): the rule wording for tags, the Updated row, destructive actions and disabled bar buttons, a digit hint and Done key on the number pad, and a disabled Remove row with a reason. Goldfish 1 did not review those two versions.
