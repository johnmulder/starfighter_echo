# Starfighter Echo • Campaign implementation plan

## Goal and boundaries

Give a first-time pilot a readable path through Split Gate and a returning pilot a reason to care about every recorded flight. Ship five linked, keyboard-playable missions in the existing offline Mac game. Preserve 120 Hz simulation, 60-second sorties, controls, three independent echo slots, accessibility settings and old Split Gate recordings. Keep daily challenges, equipment unlocks and online services for a later release.

## 1. Make the first handoff understandable

- Run a baseline keyboard clear, inspect a near-miss recording, and test a late rewind. Check that the briefing explains the cockpit, how to leave a useful recording and when to change sides.
- Offer Story, Arcade and Ace difficulty before launch. Story absorbs two hits per flight. Arcade preserves the original Split Gate. Ace increases incoming pressure. Keep the difficulty fixed for the current sortie and its replay.
- Improve the aim and relay feedback, show which part of the plan is complete, and give practical advice for a short recording, a missed relay or a death. Keep hazards above effects. Use distinct silhouettes and readable signals with reduced motion and captions alone.
- Pass criteria include keyboard-only victory, accurate short-pass advice and deterministic replay. For outside playtesting, observe five new players without coaching. Record how many can synchronize within three launches, where they lose the cockpit and which death feels unexplained. Target four of five. Automated runs cannot measure that result.

## 2. Build the route one mission at a time

| Mission | Combat problem | Story and presentation | Verification |
| --- | --- | --- | --- |
| 01 • Split Gate | Save one wing, take the other and break the carrier. | Rescue the 86 aboard Marigold. Keep the porch-light exchange and the winning flight in the ending. | Replay an old clear and fly a new one. |
| 02 • Blackout | Record the left jammer switch. An echo must hold it while Kit hits the right. Interference interrupts radio service. | A silent corridor beyond the carrier. Restore a way for Mara to reach Kit. | Prove the ownership constraint and the return of communications. |
| 03 • The Graveyard | Leave recordings on both wings and fire down the middle during the link. | Wrecks have Kit's serial number. Recover the recorder that explains why the enemy can follow him. | Verify two echoes plus a live center shot, including a failed two-ship attempt. |
| 04 • Fracture | A hunter watches a recorded route. Anticipate its telegraph and avoid the strike while synchronizing the wings. | Mara catches Kit answering a question she has yet to ask. They use the hunter's fixation against it. | Confirm that a different recorded route moves the target and leaves time to evade. |
| 05 • Last Light | Fight the source of the signal. Its hostile reflections repeat recorded attacks. | Give Kit and Mara a choice about the drive after the final clear. | Win against the reflections, exercise both choices, and test the consequence of repeated losses. |

Later missions limit rewinds per sortie. Exhaustion offers a clean restart without erasing completed missions. Different waves, enemies, orbital environments and animated briefings support the mechanics. Keep advancing, replaying a mission, and leaving the game separate actions.

## 3. Put the consequences in the cockpit

- Keep the existing voices. Write and time new exchanges around what Kit remembers, what Mara can observe on this pass and what the player must actually do. Carry the familiar light signal through the last decision.
- Add optional personal logs, contextual flight calls, distinct ending scenes and a response to the number of failed flights. Let the player know what each final choice means before committing. A silent playthrough must remain understandable.
- Save mission unlocks, progress and endings locally. Use separate best recordings per mission and difficulty, with the existing file for Arcade Split Gate. Never delete an old best when restarting a sortie. Allow the campaign to be resumed from the last unlocked mission.

## 4. Verify and package

1. Simulate each objective with keyboard-equivalent controls and negative cases. Test success, death, timing, rewind limits, invalid saves and backward replay seeks.
2. Traverse the actual menus, campaign transitions, optional logs, endings, settings and replay from the keyboard. Check old profiles, a fresh profile and restart after a clear.
3. Inspect HUD and animation frames at laptop size. Listen to new speech in context, check clip lengths and verify captions, scene skipping, pause and reduced motion.
4. Run the repository checks, build and launch the native Mac app, restore the ZIP, verify its signature and packaged assets, and document play instructions and remaining human-test needs.

## Original campaign verification

The original 63 tests passed before implementation. The campaign build passed Ruff, strict mypy and all 106 tests. All five missions cleared on all three difficulties with keyboard-equivalent inputs. Each saved recording reached the same outcome after seeking backward and replaying. Separate keyboard event tests navigated the menus, continued from disk, ran out of rewinds, restarted a sortie and reached both endings. The tests also cover a pre-campaign Split Gate recording and automatic fire with story scenes disabled.

| Mission | Echoes on the winning flight | Arcade clear time | 95th-percentile offscreen frame time |
| --- | ---: | ---: | ---: |
| Split Gate | 1 | 26.60 s | 1.73 ms |
| Blackout | 1 | 26.60 s | 1.83 ms |
| The Graveyard | 2 | 22.46 s | 1.74 ms |
| Fracture | 1 | 26.29 s | 1.83 ms |
| Last Light | 1 | 23.96 s | 1.99 ms |

Clear times cover the winning flight only. They demonstrate one workable route in `tests/test_missions.py`. The separate rendering check filled all three slots with copies of the mission's recorded paths and drew 1,080 frames per mission at 1920 × 1080, including the HUD. Timing covered the simulation step immediately before each draw and the draw itself. Window scaling, display presentation and physical input latency were outside that measurement.

The packaged app opened the campaign board, played the intro, launched and fired in a native Mac window with a temporary profile. A separate copy extracted from the ZIP passed signature and startup checks. All 71 voice clips and nine chapter scores matched their source files and decoded successfully.

## Revised campaign

The first flight teaches continuous fire. In Blackout the player has to recognize the family signal and cross on its long flash. The Graveyard asks the player to coordinate two separate recordings. Its recovered flight ends at the actual recorded position, where the hunter acquires the route. Fracture lets the pilot turn that information against the hunter. In Last Light, a pilot can deny the beacon its weapons by withholding fire during scans, or dodge what the beacon copies.

The route remembers what happened. Mara must finish asking about the signal in Fracture before a retry can trigger Kit's answer. Ending replays save that event, manual rewinds, lives lost and the formation used for the decision. Each ending can have a different flight from the personal best. Older profiles lack these snapshots, so the gallery uses an available best flight until the next clear.

### Verification of the revision

At 60 updates per second, scripted keyboard events took three fresh profiles through the campaign board, all five missions, automatic story scenes, retries, Next mission and the final decision. Each used 11 launches, six deliberate rewinds and zero deaths. Story used the dodge route in Last Light. Arcade and Ace used the silent recording. Both choices were exercised. The active flight times were 231.27, 233.91 and 234.18 seconds respectively, excluding scenes and menus. These are rehearsed routes.

The timing sweep varied the start of the right-to-center turn from 16.500 through 20.500 seconds in 125 ms steps. It kept all other actions fixed, including the Ace dodge and the Fracture node tactic. Last Light used the dodge route. The Graveyard has no return turn. The table counts successful clears out of 33 turn times per cell.

| Mission | Story | Arcade | Ace |
| --- | ---: | ---: | ---: |
| Split Gate | 33 | 28 | 21 |
| Blackout | 33 | 31 | 25 |
| Fracture | 33 | 25 | 12 |
| Last Light | 33 | 33 | 23 |

The sweep measures timing tolerance for one plan. Arcade Fracture previously cleared 11 of the 33 timings. Ace remains tightest there. All 15 mission and difficulty combinations also cleared with keyboard inputs sampled at 30, 60 and 120 Hz. Replays from the previous build (`ce89720`) matched their original paths, shots, hits and results across all 15 combinations.

Regression tests cover the selected squadron on discard or replacement, expiring overlaps, volleys already in flight, missed lights, tracker locks, reflected fire, exhausted rewinds, long bindings, muted captions, reduced motion, interrupted questions and saved endings. Both Last Light approaches remain playable with a keyboard.

Ruff, strict mypy and 136 tests passed. The revised Apple Silicon app passed a native startup and keyboard smoke test with a temporary profile. A copy restored from the ZIP passed signature and startup checks. All 98 voice recordings and 11 chapter scores in the restored app matched the source files and decoded successfully.

## First-time player study • pending

Use the standalone app with a fresh profile for each of five players. Start on Arcade with default controls. Give one instruction, “Get the ferry through Split Gate.” Let each person use the in-game help. Offer no tactical coaching during the first three launches.

Record the first successful link, whether the pilot switched wings after saving a useful recording, any loss of visual contact with the white cockpit, and the cause of each failed flight. Ask the player what opened the armor and what they would change on the next flight. Also note whether they can review the clear and find Blackout without help.

The target is four of five pilots linking within three launches. If players keep duplicating a recording, revisit the handoff cue. If they lose the cockpit, adjust its contrast before changing the enemy pattern. Repeat with new players after a change. No human success rate has been measured.

Before a retry, ask what the saved ship will do and when it will disappear. Record the pilot's prediction before showing the result. After returning pilots finish the campaign, ask how the hunter learned the route, what made Kit answer early and which flights Mara will remember in each ending. Keep their own words separate from the observer's interpretation.
