# Elite encounters

## Implementation plan

**Goal.** Make enemy squads respond to a pilot’s recordings in five
replayable boss rematches. Give every new attack a readable warning and
a practical counter on a laptop keyboard.

1. **Add a flight briefing.** Put Elite encounters under Challenges and
   offer all five bosses immediately. Show the formation, its counter,
   the familiar relay objective and a separate record for Story, Arcade
   and Ace. Let pilots launch with prepared echoes or build their own
   from an empty flight deck. Keep campaign progress and existing
   challenge records intact.
2. **Build three enemy roles.** A shield carrier projects cover onto a
   firing lane. Break its generator to expose the formation. A mine
   layer leaves destructible timed hazards. Shoot the mines, move out of
   their blast radius or stop the layer before deployment. Interceptors
   arrive together and attack from the flanks. The pilot can thin the
   squadron before it fires.
3. **Coordinate attacks across phases.** Use the approach, relay link
   and armor breach as combat milestones. Vary the mix by boss. Lead
   the path of an active recording using only its known track. Show
   which echo drew the lock, freeze the aim before firing and use a
   clearly marked fallback if there is no recording. Never inspect
   future live inputs. Keep attack schedules on the 120 Hz clock.
4. **Make danger readable.** Draw distinct silhouettes, shield coverage,
   mine radii, approach paths and locked attacks in the actual combat
   coordinates. Preserve decision cues with reduced motion, low
   effects or muted audio. Add phase and threat feedback in flight,
   targeted advice after defeat and an immediate retry with the same,
   changed or reset formation.
5. **Support tactical study.** Save winning inputs and echo tracks by
   boss and difficulty under an independent replay identifier. Rebuild
   enemy state on seek, expose events on the timeline and allow
   unscored takeovers. Keep standard missions, Academy, Daily, Boss
   rush, Survival, The Convoy and Echo Trials on their existing rules.
6. **Verify and distribute.** Fly all fifteen boss and difficulty pairs
   with scripted controls. Exercise interception, warning intervals,
   alternate routes, destruction and damage boundaries. Test menu
   navigation, file isolation, corrupt saves, practice and seek parity.
   Inspect laptop-sized frames. Run the full Mac build, test the app
   from a fresh ZIP extraction, then commit and push separately.

## Flying a rematch

From **Challenges → Elite encounters**, use **Up / Down** to pick a
boss and **Left / Right** to set the difficulty. **X** switches between
prepared wings and an empty formation. **Z** launches. Each boss uses
the original relay rules and 60-second deadline. Prepared wings supply
a left recording, plus a right recording in The Graveyard. Last Light
starts with an armed echo.

Hold **R** to rewind. Save the flight, discard it or replace a slot
when all three are occupied. **Reset formation** restores the starting
choice. **Elite briefing** clears the formation and lets you change
the boss or difficulty.

## Enemy playbook

All three units take one second to reach their stations. Dashed lines
show the approach. You can shoot the ships while they move.

| Threat | Warning | Counter |
| --- | --- | --- |
| Shield carrier | A blue bar covers the central lane for up to three seconds. | Focus on the generator to the right of the bar. Its destruction drops the shield immediately. |
| Mine layer | A gold ship descends and holds for one second before deployment. | Stop the layer or hit the mine with three tracers. Escape the ring before it explodes and stay out for 0.2 s. |
| Interceptors | Two ships mark the same future echo position. Pink lines meet at a fixed lock. | Destroy either ship to cancel its shot. Move off both lines if you are near the mark. Surviving shots reach the lock together. |

The pair cycles through active recordings. It aims where a recorded
ship will be when the shots meet, using its final pose if it fades
sooner. If no echoes remain, the squad locks onto the pilot’s current
position. A personal best ghost never draws a lock. The aim stays fixed
when you dodge.

| Difficulty | Pilot shields | Mine countdown after drop | Lock to fire | Travel to lock |
| --- | ---: | ---: | ---: | ---: |
| Story | 2 | 3 s | 1.25 s | 1 s |
| Arcade | 0 | 2.5 s | 1 s | 1 s |
| Ace | 0 | 2 s | 0.875 s | 1 s |

## Formation changes

The approach starts at launch. Linking the relays starts the second
phase. The third starts when the core reaches 105 of 210 HP. Surviving
shots and mines remain dangerous across transitions. The pilot must
survive the tick that destroys the core.

| Boss | Squadron | Tactic with prepared wings |
| --- | --- | --- |
| Split Gate | Bulwark | Fly right. Return to the center after linking, stop the mine layer, then swing right to destroy the generator at breach. |
| Blackout | Minefield | Clear the crossing mine or wait for its blast to finish. Cross right during the long light. |
| The Graveyard | Pincer | Both wings are covered. Fire through the middle, then dodge vertically when the interceptors mark you. |
| Fracture | Pursuit | Fire down the center for two seconds before taking the right wing. Watch the first pair aim ahead of the moving left echo. |
| Last Light | Crossfire | Avoid reflected bursts, then move right before the relays open. Leave the marked crossfire lane before attacking the generator. |

## Records and verification

Rank clears by fastest time, then fewest echoes. Prepared and custom
formations compete together. The game keeps a best and one distinct
alternate per boss and difficulty under `elite/`. Each recording
carries a separate Elite mission ID. **R** reviews your best at the
briefing or your latest flight after a result. **X** in replay opens
the timeline. [Compare clears and takeovers](TACTICS.md) keep Elite
practice separate from campaign practice.

[Flight tests](tests/test_elite.py) cover all fifteen rematches, shield
interception, the last chance to defuse a mine, blast boundaries and
frozen locks. [Keyboard tests](tests/test_elite_deck.py) cover both
starting formations, ghosts and guest isolation.
[Replay tests](tests/test_elite_replay.py) verify saved results,
checkpoints, lock markers and takeovers.
