# Flight Academy and playtesting

Open **Flight Academy** from the title screen or press **X** on the
Split Gate flight plan. The controls below use the default keyboard bindings.

## Guided flight

On any unlocked campaign flight plan, **Z** launches the real sortie.
Press **R** for **Guided flight**. The shield protects your cockpit while
you practice. Split Gate uses Arcade timing. Later rehearsals use the
selected difficulty. All run at normal speed with your key bindings.
With **Auto fire** on, hold **Z** to stop shooting.

For a boss, fire through 16–18 seconds on each wing you need to record.
Hold **R** for 0.6 seconds, then choose **Save echo & fly**. On the final
pass, keep flying after the link and destroy the core.

| Flight plan | Maneuver to practice |
| --- | --- |
| Split Gate | Record the left wing. Take the right while your echo holds left. Cross to the center when the armor opens. |
| Blackout | Record left. On the next flight, wait in the center. Cross the line to the right on the long light at 14 s. |
| The Graveyard | Record left and right on separate flights with at least half a second of overlap. On the third flight, focus fire down the middle from launch to clear the turret and hit the center during the overlap. |
| Fracture | Fire down the middle for the first 2 s of each flight. Record over the left node at 8 s. Next time, stay right as the Hunter strikes the node at 9.5 s. Cross at 19 s. |
| Last Light | Stop firing just before each scan on the recording, starting at 4 s and repeating every 8 s. Resume after each scan. Save the silent left echo, then take the right wing. |
| The Convoy | Cover left, move to center at 14 s and follow the lane prompts from 37.5 s. Three instructor echoes fade at 32, 36 and 40 s. Kestrel can still take hits and must survive to dock at 60 s. |

**Retry lesson** keeps earlier recordings. **Record again** starts the
rehearsal over. Choose **Flight plan** from pause or results to leave.
Rehearsals count as lesson activity in guest reports. They leave campaign
progress, rewinds, records and standalone lesson completion unchanged.
The real [Convoy](CONVOY.md) starts without instructor echoes.

## Academy activities

| Activity | How it works |
| --- | --- |
| Flight controls | Hold the white cockpit diamond in the ring and fire with Focus for one continuous second. |
| Record a wing | Fire at the left relay as it opens at 16 s. Hold **R** for 0.6 s to rewind. Airborne shots count toward the half-second hold. |
| Link the relays | Choose **Save echo & link**. Fire at the right relay while your echo holds the left for half a second. An instructor echo fills in if you start this lesson without a saved lesson recording. |
| Watch demonstration | Follow both Split Gate flights. **X** jumps to the next cue. Press **Up** for the timeline, then **R** to take control. Reduced motion starts the demonstration paused. |
| Practice simulator | Fly any of the five bosses on any difficulty with prepared echoes or empty slots. Last Light also offers a silent recording. Pause to reset or change encounters. Retries are unlimited. |

The three lessons protect pilots from damage and save completion in
`settings.json`. Practice uses normal combat rules. Training leaves campaign
progress, story choices, rewinds and best flights unchanged.

On a campaign retry screen, press **Right** when [Practice this moment](TACTICS.md#practice-this-moment)
appears to rehearse a specific mistake from the flight. These exercises
leave guest reports unchanged.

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
