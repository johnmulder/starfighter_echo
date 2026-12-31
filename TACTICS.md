# Advanced replay and tactical planning

[Replay controls](README.md#replay-and-tactical-planning) work offline with the
same bindings as flight. To practice without a saved clear, open **Flight
Academy → Watch demonstration**. Press **Up** on either pass to see its
timeline, then **R** to take control.

## Practice this moment

Press **Right** on a campaign retry screen when **Practice this moment**
appears. Check the goal and the gold marker on the frozen preview. The
marker shows the event to practice. The start and end times use the
flight clock. You can practice even with no campaign rewinds left.

| What happened | What to try |
| --- | --- |
| An enemy hit you | Take control up to three seconds before the hit. Dodge and survive to the time shown. |
| The long light passed in Blackout | Get back to the left of the line and cross right at 14 s. |
| A link window closed | Cover the other wing. In The Graveyard, match the first recording or fire down the middle if both echoes are ready. |
| You ended an empty first recording | Fire under the left relay through its opening at 16 s. Practice can run past the end of your old recording. |
| Time ran out with the armor open | Beat your previous damage to the core. If the link came too late, try opening earlier when the formation allows it. |
| Kestrel was lost | Protect the lane of the first hull hit, before later waves pile up. |

The exercise can start before an earlier missed opportunity, even if
another hazard ended the flight. A useful recording can be worth saving
immediately. When there is no exercise, use **R** for the replay and
take control at any point yourself.

- **Speed** starts at half the original pace. Use **Left / Right** or
  **Z** to cycle through full, half and quarter pace. The percentage
  includes assists. Half of a 60% flight runs at 30%.
- **Guidance** starts with your Adaptive hints setting. Turning it off
  keeps the goal and danger warnings. Speed and guidance changes last
  only for this visit. Aim assist and Auto fire still work.
- **Z** selects **Start practice**. **R** during flight restarts from
  the same checkpoint. **Esc** pauses. Choose **Return to retry** or
  press **Esc** on the briefing or result to leave.

The [exercise](PRACTICE_THE_MISTAKE.md) runs on a copy of your flight.
There is no credit for a practice win, even if you destroy the core.
Leaving restores the same retry selection. Only a real retry can save
an echo, spend a rewind or change a record.

## Replay and timeline

- **Instant replay** starts up to three seconds before a loss, timeout or
  manual rewind at half speed. Winning flights open from launch at normal
  speed. **Reduced motion** starts playback paused.
- **Seeking** uses the original inputs, independent echo tracks, seed,
  difficulty and encounter rules. [Playback](echo/replay.py) caches a
  checkpoint every second. A tap steps one tick (1/120 s). Holding a
  direction scrubs at six times normal speed after a short delay.
- **Event navigation** uses the [reconstructed battle](echo/telemetry.py).
  Triangles show threats, diamonds show damage and flight outcomes, and
  circles show relay activity and echo fades. Continuous hits and holds
  form intervals. Event jumps visit interval starts and group simultaneous
  markers. The display shows the latest event and the next one.

In [Echo Trials](TRIALS.md), open a solution or recent attempt with **R**.
The timeline shows target activity, wave results and fuse power. Choose
**Take control** to try another route. Squadron paths and comparison are
unavailable for these puzzles.

## Squadron paths

From **Flight analysis**, preview the exact slots a save, discard or replacement
would launch. The live pilot’s next route is still open. The map starts at
the first qualifying relay window, or at launch if there is none.

From a **replay timeline**, the map includes the recorded pilot and uses
relay hits accepted in that battle. In either view, gold bars represent
holds of at least half a second. The plotted tracers ignore collisions.
A shot can outlast its echo, and a different formation can change what it hits.

## Takeover

A takeover copies the selected battlefield, including projectiles, locks,
cooldowns, shields, damage and echo timing. At a terminal frame it starts
one tick earlier. Retry restores that same starting point. Returning to
the replay restores the original cursor. Losing focus or disconnecting
a controller pauses the takeover.

Takeovers use live combat sounds and leave the campaign, recording slots,
challenge clocks, spares, rewards and guest reports unchanged. A Survival
review restores the final sector’s starting position, echoes, shield state
and prior kills. Practice ends at that sector’s boundary.

## Comparing clears

Two wins must match in mission, difficulty, rules and seed. Their pilot
inputs or echo tracks must differ. The [comparison view](echo/compare.py)
shows both battlefields on one clock, including controls, echo counts,
kills, relay timing, turret and core damage and the clear-time difference.
The faster flight holds its final frame.

- **Campaign.** Keep the personal best and one distinct compatible alternate
  per mission and difficulty. A new best moves the prior best to
  `.alternate.gz`. A slower distinct clear replaces the alternate. Repeating
  the best exactly leaves the alternate intact.
- **Practice.** The profile session retains the latest simulator or takeover
  win and up to one distinct compatible practice win. After a loss, you can
  win two takeovers using different routes and compare them on the result
  screen. Practice wins stay in memory.
- **Challenges.** A compatible previous best can appear in a Daily comparison.
  Survival has no boss clear to compare.
- **[Elite encounters](ELITE.md).** The timeline marks shield deployment,
  mine drops and detonation, and interceptor locks. Only other Elite
  clears qualify for comparison. Saved alternates follow campaign rules.
  Elite takeover wins use a separate in-memory history.
- **[The Convoy](CONVOY.md).** Compare hull remaining at docking and the
  number of echoes used. The timeline marks raids and hull impacts. The
  retry map starts at the arrival of the last raider to hit Kestrel, or
  at launch if none got through.

## Verification at build `bd790c8`

Ruff, strict mypy and 262 tests passed, including 30 new checks. Scripted
tests and visual review covered the following cases.

- Dodging a fatal escort round and returning to the unchanged loss.
- Repeating the original inputs from wing warnings in all five missions.
  Separately, 15 version 2 clears reproduced their original outcomes after
  takeover without introducing version 3 wing attacks.
- Both instructor passes, slot replacement, interrupted challenges, focus
  loss and Survival carryover. Comparing two guest takeover wins left the
  guest’s saves and report unchanged.
- Reloading faster and slower second clears, seeking backward and holding
  the shorter flight at its endpoint. Layouts were reviewed at 960 × 540.
- Native Apple Silicon launch and a clean ZIP extraction. The signature,
  all 195 assets and the smoke test through a Daily replay and takeover passed.

In a [guest session](FLIGHT_ACADEMY.md), check whether a new pilot can find
a warning, try another dodge and return to the same retry choice unaided.
