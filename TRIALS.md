# Echo Trials

## Implementation plan

**Goal.** Give a keyboard player twelve short, hand-built puzzles about
coordinating their own recorded flights. Each problem should be readable
before launch and teach a tactic that pays off in a later trial.

1. **Build a separate flight board.** Open Echo Trials directly from the
   title screen. Make all twelve available offline, in a suggested order
   of four groups of three. Show the objective, special rules, time and
   slot limits, medal goals and an optional hint. Let a player retry,
   change trials or go straight to the next one after a clear.
2. **Teach one mechanic at a time.** Start with simultaneous targets and
   timed sequences. Introduce moving obstructions and fields with safe
   windows. Restrict ammunition or echo slots to reward deliberate fire.
   Require a sacrifice in one puzzle and combine the lessons in the
   finale. Include solutions that can be flown in a different order.
3. **Use real recordings.** Keep the 120 Hz flight clock, weapons, Focus,
   Auto fire, remapping and hold-to-rewind behavior. Record from launch,
   replay each shot from its original position and resolve impacts on the
   current field. Allow discard, restart, save and slot replacement with
   clear feedback about why an attempt ended.
4. **Visualize the solution.** Draw live targets, countdowns, openings,
   hazards and each recording's lifetime. Use shape and text as well as
   color. Preserve timing cues in reduced motion. Keep music and combat
   sounds on the existing audio controls.
5. **Reward efficiency.** Give bronze for a clear, silver for one mastery
   goal and gold for both. Save the best solution per trial, ranked by
   medal and then efficiency. Offer replay, timeline and unscored practice.
   Keep records local to the active profile and independent of campaign
   medals, achievements, playtest reports and challenge times.
6. **Test and deliver.** Solve every trial with recorded keyboard inputs,
   including alternate solutions. Test missed windows, depletion, death,
   rewind, full slots and save recovery. Check replay seeks and takeovers,
   inspect laptop-size layouts, run the full Mac build and commit and push
   the working mode before starting the combat update.

## Flight board

Use the arrow keys, **Z** to launch, **X** to toggle the hint and **Esc**
to go back. The board previews the first wave. The times in the footer
show when each wave accepts hits. A target lights on impact, so allow
time for shots to travel. Keep all the targets lit for the displayed
sync time. A gap resets that wave’s sync.

| Trial | New problem | Echo slots | Volleys per ship | Deadline | Gold time | Gold volleys |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 01 Duet | Hold opposite wings together | 1 | ∞ | 9 s | 4 s | 24 |
| 02 Fork | Move from a central link to a pair | 1 | ∞ | 10 s | 7 s | 34 |
| 03 Triad | Synchronize three ships | 2 | ∞ | 8 s | 5 s | 30 |
| 04 Shutter | Shoot past a moving barrier | 1 | ∞ | 11 s | 5 s | 24 |
| 05 Homecoming | Leave the center and return safely | 1 | ∞ | 10 s | 8 s | 33 |
| 06 Crossover | Cross two fields and time the shutter | 1 | ∞ | 11 s | 9 s | 44 |
| 07 Four Rounds | Match two short bursts | 1 | 4 | 8 s | 5 s | 7 |
| 08 Reserve | Conserve ammo for a second link | 1 | 10 | 9 s | 7 s | 16 |
| 09 Rotation | Cover three pairs with one echo | 1 | 22 | 11 s | 10 s | 36 |
| 10 Ignition | Power the target with a sacrifice | 1 | ∞ | 7 s | 4 s | 12 |
| 11 Last Volley | Finish a link after an echo fades | 1 | ∞ | 9 s | 5 s | 18 |
| 12 Final Chord | Combine a fuse, fields, barrier and triple link | 3 | 24 | 12 s | 10 s | 50 |

A moving bar absorbs shots. A live vertical strip destroys the pilot.
A fuse needs a recording that ended by hitting the ring. Save that
flight and the targets power up at the recorded moment of impact.

Even after a missed wave, you can record shots for later waves. Hold
**R** to finish early. Save a useful flight or discard it. When all
slots are occupied, select which echo to replace. Resetting or leaving
the trial clears the formation. With Auto fire on, hold **Z** to conserve
ammunition.

## Scoring and review

Clear every wave within its window for bronze. Meet either gold target
for silver, or both for gold. Both limits are inclusive. The volley
count includes every ship firing during the winning flight. For equal
medals, fewer echoes win, then fewer volleys, then fewer ticks.

**R** on a result reviews that flight. **R** on a cleared tile plays the
best solution. **X** in a replay opens its timeline. Take control to
practice without changing your result. The game verifies stored solutions
by flying them again when the board first opens in a profile. Damaged or
misplaced saves leave their tiles available to play.

[Flight tests](tests/test_trials.py) contain full gold routes at three
input rates. [Board tests](tests/test_trial_board.py) exercise real key
events, slot replacement and guest isolation. [Replay tests](tests/test_trial_replay.py)
check all twelve solutions after saving, seeking and taking over.
