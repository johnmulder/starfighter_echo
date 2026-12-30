# Flight Academy and playtesting

Open **Flight Academy** from the title screen or press **X** on the
Split Gate flight plan. The controls below use the default keyboard bindings.

## Training

Press **R** on the Split Gate flight plan for **Guided flight**. A training
shield protects you while you record the left wing and rewind. Choose
**Save echo & fly** to fly alongside your recording, open the armor and
destroy the core. A second-pass retry keeps your recording. Choose
**Record again** to replace it. Pause and choose **Flight plan** to leave.
Press **Z** on the plan for the regular campaign at any time.

The guide uses the Academy simulator. It counts as lesson activity in
guest reports and leaves campaign launches, scores and standalone lesson
completion unchanged.

| Activity | How it works |
| --- | --- |
| Flight controls | Hold the white cockpit diamond in the ring and fire with Focus for one continuous second. |
| Record a wing | Fire at the left relay as it opens at 16 s. Hold **R** for 0.6 s to rewind. Airborne shots count toward the half-second hold. |
| Link the relays | Choose **Save echo & link**. Fire at the right relay while your echo holds the left for half a second. An instructor echo fills in if you start this lesson without a saved lesson recording. |
| Watch demonstration | Follow both Split Gate flights. **X** jumps to the next cue. Press **Up** for the timeline, then **R** to take control. Reduced motion starts the demonstration paused. |
| Practice simulator | Fly any mission on any difficulty with prepared echoes or empty slots. Last Light also offers a silent recording. Pause to reset or change encounters. Retries are unlimited. |

The three lessons protect pilots from damage and save completion in
`settings.json`. Practice uses normal combat rules. Training leaves campaign
progress, story choices, rewinds and best flights unchanged.

On a campaign or simulator retry screen, **R** starts a slow replay.
**X** opens Flight analysis with the final frame, cause, firing history,
hits and best relay overlap. Press **R** there to preview the selected
formation. **Esc** returns one screen at a time. Repeated mistakes can
trigger coaching. Disabling **Adaptive hints** preserves combat warnings
and radio captions. See [replay and tactical planning](TACTICS.md).

## Local guest reports

1. Explain what the report records and obtain consent. Select **Flight
   Academy → Playtests → Start guest session**. Each guest starts with a
   fresh campaign, Arcade difficulty and default controls.
2. Choose **End playtest**. Use **Left / Right** to answer the optional
   question or leave it on **Skip question**. Select **Finish session** to remove guest saves, restore
   the owner's profile and open the report. Closing the game during a
   campaign or simulator flight leaves that attempt incomplete.
3. Open **Playtests → View reports** to revisit sessions. Use **Left / Right**
   for reports and **Up / Down** for difficulty. Remove a report by deleting
   its numbered JSON file in the [pilot folder](README.md#saved-data)
   under `playtests/`.

Reports stay on this device. They include the game version, OS family,
optional answer, Academy use, assisted campaign status, flight and link times,
the first wing hit, echo coverage, outcomes and whether coaching applied.
They exclude names, hardware IDs, key sequences and replay data. Challenges
and takeovers add no attempts. The report separates practice clears and
launches from campaign flights. Academy counts span all difficulties.

## Uncoached playtest

Use the [host script and offline summary](PLAYTEST.md) with a fresh copy
of the [observation sheet](playtest-sheet.csv). Keep participant files private.

Use at least five first-time keyboard players who have not seen the preview.
Use the handout and leave difficulty at its default. Let pilots discover
or skip training. Withhold story and tactical prompts until the first link
or three campaign launches. Aim for **four of five linking within three launches**.

Record the first campaign launch number for each milestone on Arcade.
A usable echo is a lost or rewound flight that could hold a relay for
half a second, even if discarded. **Changed wings** means the pilot's first
relay hit was opposite the single wing covered by the saved echoes. The
Academy flag counts starting a lesson, demonstration or simulator before
the first linked flight.

| Pilot | Academy before link | First usable echo | Changed wings | First link | First clear | Unexplained failures |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

Start with the [neutral questions](PLAYTEST.md#debrief-the-pilot). Then ask
where the recording will fly and when it will vanish. After a loss, ask what hit the
cockpit before showing analysis. Record answers separately from the report.
Check whether the pilot can find Blackout. For returning players, use the
[story questions](CAMPAIGN.md#player-study).

Repeated same-wing attempts suggest reviewing the handoff. Early empty
recordings suggest revisiting timing. If pilots lose sight of the cockpit,
check visibility before tuning enemy fire. Retest changes with new pilots.
Reserve the table for human observations.

## Original Academy verification

Build `89fe879` passed Ruff, strict mypy and 162 tests. The Apple Silicon
app launched the campaign and first lesson in a temporary profile. The
extracted ZIP passed signature and startup checks.

- All three lessons passed with remapped input at 30, 60 and 120 Hz, with
  Auto fire on and off. A delayed route verified the trainee's own echo.
- All five prepared encounters and silent Last Light cleared on all three
  difficulties.
- Tests covered rewinds, deaths, links, early exits and malformed reports.
  A guest Split Gate clear left the owner's campaign and settings intact.
- A separate check preserved retry selections across 165 combinations of
  mission, difficulty, formation and action. The 960 × 540 layout check
  covered menus, lessons, replay cues, reports and analysis.
