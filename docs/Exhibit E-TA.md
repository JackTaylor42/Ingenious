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
