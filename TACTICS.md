# Advanced replay and tactical planning

## What a pilot should be able to do

Get hit by a wing gun, see the actual fatal round at half speed, jump back
to its warning and fly a different line. Keep the original sortie exactly
as it was. Before launching again, check which paths and relay windows
would survive a slot replacement. After two clears, watch both approaches
on the same clock to see where one gained time.

## Build sequence

1. **Record the attempt in memory.** Reuse the deterministic 120 Hz input
   stream and one-second replay checkpoints. Capture a loss, timeout,
   rewind or simulator clear without writing a failed flight to the best
   replay file. Preserve seed, original rules, echoes and all state carried
   into the final sector of Survival. Keep older saves and title playback
   compatible.
2. **Index the action.** While reconstructing a flight, collect timestamps
   from actual threats, shield losses, turret and core damage, relay activity
   and the final outcome. Keep the precise ticks for navigation even where
   several markers occupy one pixel. Cache the result for this review.
3. **Make instant replay optional.** Give retry and challenge results a
   one-key shortcut to the last three seconds at half speed. Preserve the
   existing one-key retry and the analysis page. On a fatal frame identify
   the cause and cockpit. Start paused with Reduced motion. Support normal,
   half and quarter speed, play, pause, single ticks, held scrubbing, ship
   isolation, event jumps and pointer seeking.
4. **Show the actual formation.** From Flight analysis, plot exactly what
   the highlighted save, discard or replace action would launch. Display
   all paths together with distinct slots, moving ship positions, endpoints
   and firing or relay intervals. Allow time inspection and ship isolation.
   In replay include the pilot's historical path. Distinguish recorded
   coverage from a guarantee of future damage.
5. **Take over.** Fork an independent battlefield at any selected tick,
   including active shots, AI locks, cooldowns, echo timing and damage.
   At an already terminal frame use the last playable tick. Provide pause,
   retry from the same point, and return to the frozen review. Practice has
   no effect on scores, campaign choices, training awards, guest reports,
   rewind budgets, challenge clocks or recording slots. Silence scrubbing
   and keep live feedback during practice.
6. **Compare real flights.** Keep one alternate successful campaign strategy
   beside the personal best for each mission and difficulty. Preserve the
   old best when beaten. Include successful practice alternatives in memory.
   Require matching mission, rules, difficulty and seed. Show two moving
   battlefields, elapsed and clear times, link and damage progress and a
   time difference. Synchronize seeks and hold the shorter flight on its
   final frame. Explain how to get a comparison when no second clear exists.
7. **Integrate and test.** Use the remappable flight controls and existing
   menu conventions. Restore the precise originating screen and selection.
   Pause on focus loss or controller removal. Check overlapping formations,
   full slots, no echoes, legacy files, guest isolation and interrupted runs.
   Inspect the layout at laptop size. Test backward seeks, divergent input,
   deterministic continuation and both lengths of a comparison. Run the
   repository checks, build the Apple Silicon app, verify a clean extraction
   and smoke-test the native game before committing and pushing.

## Acceptance

- The original death, warning and hit times match the live simulation.
- Replaying the same controls from a fork reproduces the same outcome.
  Changing controls can avert the original death without altering its replay.
- Losing, winning or leaving a takeover cannot modify the source profile.
- A pilot can compare distinct clears after relaunching the game, including
  after setting a new personal best. No comparison is invented for a new pilot.
- All five features work offline on the keyboard. No new runtime dependencies
  or hardware are needed.

## Verification results

- `make build` passed Ruff, strict mypy across 69 files and all 262 tests.
  The 30 new checks cover indexing, formation previews, comparisons and
  keyboard and pointer navigation. See the [controls](README.md#replay-and-tactical-planning).
- Reproduced an escort hit, went back one second, dodged the shot and returned
  to the unchanged loss. Continued from wing gun warnings in all five missions
  and matched the original final state when repeating the original inputs.
  Repeated the continuation check with 15 version 2 clears across all three
  difficulties. None showed warnings from the later encounter rules.
- Exercised both instructor flights, full-slot replacement, a paused takeover,
  an interrupted challenge and the carried state of a later Survival sector.
  Two successful takeovers of a guest's loss compared on screen without any
  changes to the guest saves or report.
- Reloaded two campaign strategies after both faster and slower second clears.
  Verified backward seeking and the shorter recording holding its final frame.
  Reviewed the timeline, impact, formation and comparison views at 960 × 540.
- Verified the signed Apple Silicon app in a native window. A clean ZIP
  extraction passed signature verification, matched all 195 assets and ran
  the smoke test through a Daily replay, timeline and live takeover.

The checks use scripted inputs. First-time pilot testing should check whether
players can jump from a fatal frame to its warning, try a dodge and return to
their original retry selection without prompting.
