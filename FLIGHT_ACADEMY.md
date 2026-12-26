# Flight Academy and playtesting

## Goal

A new pilot should be able to explain which wing a recording will hold, change
sides and link the two relays without an instructor. An experienced pilot should
be able to rehearse a hard encounter immediately. Keep the campaign playable
with the existing laptop controls and without a network connection.

## Implementation sequence

1. **Separate training from the campaign.** Add Flight Academy to the title
   screen. Keep Launch, Continue, Campaign and the existing flight plan
   available. Give each lesson a clear success condition and a retry. Keep a
   local record of completed lessons. Reuse the flight clock, controls and
   rendering. Never spend campaign rewinds or change unlocks, deaths, dialogue
   flags, story memories or personal bests during training.
2. **Teach one action at a time.** Start with moving the white cockpit into
   a target and using focused fire. Then have the pilot fire through the left
   relay opening, hold Rewind and keep a usable recording. Carry that actual
   recording into a right-wing exercise. Complete it on a real half-second
   link. Protect trainees from damage, explain early rewinds and missed
   windows, and offer a supplied echo for standalone synchronization practice.
   Prompts must follow remapped controls and Auto fire.
3. **Show the maneuver.** Run a deterministic two-pass Split Gate demonstration
   with the normal simulation. Label the live and recorded fighters, mark the
   opening, overlap and fade, and explain the move to the core. Allow pause,
   seeking, replay and exit. Start paused under Reduced motion. Watching never
   completes a lesson or records a flight.
4. **Build a practice range.** Offer all five encounters with an empty
   squadron or a prepared formation, selectable difficulty and unlimited
   retries. Prepared recordings must be flyable with real inputs. Rehearse
   the long light, three-way overlap, tracking node and reflected shots.
   Allow an immediate reset to the starting formation. Keep story scenes,
   radio, endings and saved campaign state outside the simulator.
5. **Explain the last flight.** Provide an optional inspection from the retry
   screen without changing its default selection. Show the actual time,
   threat, firing and relay evidence, and an actionable next move. Separate
   a useful manual rewind from a failure. Offer more specific coaching after
   repeated trouble, with an independent switch in Settings. Preserve urgent
   warnings and the selected save, discard or replacement plan.
6. **Make testing repeatable.** Provide an explicit local playtest mode with
   a fresh guest profile, a clear exit and local, inspectable results. Keep
   guest settings and recordings away from the pilot's usual profile. Count
   launches, links, clears, losses and voluntary rewinds by encounter and
   difficulty. Distinguish practice, demos and incomplete attempts. Collect
   no names, hardware identifiers or raw key sequences in the report. Send
   nothing over the network. Explain how to review and remove reports.
7. **Verify and deliver.** Exercise keyboard navigation, remaps, Auto fire,
   pause and focus loss, missed links, replay seeking, practice resets, profile
   isolation and recovery from missing or malformed data. Run the three
   difficulties, inspect representative laptop frames and test the packaged
   Apple Silicon app. Run Ruff, strict mypy, pytest and signature checks before
   committing and pushing.

## Automated verification

The Apple Silicon build passed Ruff, strict mypy and 162 tests. The packaged
game opened a native Mac window, launched the campaign and ran the first
lesson with a temporary profile. A copy extracted from the ZIP passed
signature and startup checks.

- The three lessons passed with remapped keyboard input sampled at 30, 60
  and 120 Hz with Auto fire both enabled and disabled. A deliberately varied
  route verified that the link lesson used the trainee's exact recording.
- All five prepared encounters cleared on all three difficulties. The
  additional silent formation in Last Light cleared on each difficulty too.
- Tests cover a manual rewind, a death, a successful link, early exits,
  reopening reports, unreadable data, and guest profile restoration. A guest
  clear of Split Gate left the original campaign and settings unchanged.
- Flight analysis preserved the retry selection in a separate check of
  165 combinations of mission, difficulty, formation and selected action.
  Representative menus, lessons, replay cues, reports and analysis screens
  were inspected at 960 × 540.

## Uncoached playtest

Run five separate sessions with first-time keyboard players. Explain the
local report and obtain consent before starting each session. Start on Arcade
and give one instruction, “Get the ferry through Split Gate.” Let them discover
the Academy or skip it. During the first three launches give no tactical hints.
Count campaign launches only. Record any Academy use before the first link.

| Pilot | Academy used | First usable echo | First link on launch | Changed wings | First clear | Unexplained failures |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

The target is four of five linking within three launches. After the first
three attempts, ask each player to predict where the recording will fly,
when it will vanish, and what opened the armor or prevented a link. Ask them
to identify what hit the cockpit before opening the analysis. Write down what
they say separately from the recorded events. Check whether they can find
Blackout. For returning players, use the story questions in [CAMPAIGN.md](CAMPAIGN.md).

Compare reports with observations. Repeated same-wing attempts suggest the
handoff needs work. Early empty recordings point to the timing lesson. If
pilots lose sight of the cockpit, test visibility before retuning enemy fire.
Repeat the relevant task with new pilots after each adjustment. Scripted
keyboard sessions validate mechanics and counting only. Leave the human
results blank until people have played.
