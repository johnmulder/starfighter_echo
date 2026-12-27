# The Convoy

## Design and implementation plan

**Goal.** Protect the civilian rescue launch Kestrel for a full minute as
it crosses from the wrecks to Marigold. A good echo covers a dangerous
stretch of the route. When it fades, the pilot must take over. Keep the
existing keyboard controls, offline saves and three recording slots.

1. **Unlock a playable memory.** Offer The Convoy from Campaign after either
   ending and from Last Light's victory screen. Place the crossing between
   The Graveyard and Fracture. In the present, Mara either remembers what the
   shared drive showed her or asks Kit to tell her what she missed. Use
   the most recent choice for new sorties and preserve both ending memories.
   Existing five-mission saves should open the episode immediately.
2. **Build a deterministic escort.** Use the existing 120 Hz flight,
   weapons and echo simulation. Telegraphed raiders attack Kestrel from
   the left, overhead and right. Teach one interception, then combine
   directions and stagger late attacks. Give Story more room for errors
   and Ace less. Require both the pilot and Kestrel to survive docking.
   Allow unlimited retries, early rewinds and slot replacement.
3. **Make timing visible.** Draw the moving rescue ship, its route, hull,
   incoming threats and countdowns. Show echo lifetimes, the next attack
   and which approach broke through. Explain how to record a useful wing
   in the briefing and on failure. Keep warnings legible with reduced
   motion, muted audio or remapped keys.
4. **Tell the story.** Animate the separation and docking of Kestrel. Score
   the two scenes, continue Kit and Mara's performances and trigger
   short radio calls during the crossing. Respect caption, volume,
   scene-skip, pause and focus settings. Give each ending a distinct reply.
5. **Reward mastery.** Save a best escort per difficulty, favoring more
   hull and then fewer echoes. Support analysis, replay, seeking,
   comparison and unscored takeover. Keep the five-boss campaign grades,
   Daily rotation, Boss rush, Academy reports and legacy replays intact.
6. **Verify and ship.** Script keyboard clears on Story, Arcade and Ace.
   Test failed defenses, echo handoffs, last-tick outcomes, old profiles,
   both endings, replay determinism and save isolation. Review scenes
   and battle screens at laptop size. Run the full project checks and
   Mac build, verify the packaged assets, then commit and push.

## Flying the rescue

Choose **Campaign → The Convoy** after either ending. Press **Z** to fly,
**X** for the siblings’ logs or **R** to watch a saved best. The flashback takes
place before the Hunter drains the drive, so retries are unlimited. They
leave the original campaign's deaths, rewinds and endings unchanged.

Hold **Z** to fire. With Auto fire on, release it instead. Line up beneath
a ringed raider and hold **X** to concentrate fire. Release **X** to cross
quickly. Raiders dive toward Kestrel in their final second. Each impact
costs one hull point. Escorts target the pilot instead. Friendly fire
passes through Kestrel.

| Difficulty | Starting hull | Seconds from arrival to impact | Hits to stop a raider |
| --- | ---: | ---: | ---: |
| Story | 6 | 4 | 6 |
| Arcade | 5 | 3.75 | 9 |
| Ace | 4 | 3.5 | 12 |

On Ace, center trackers can lock on around 18, 30 and 42 seconds. Dodge
vertically to stay in your lane. The final center raid arrives at 56 seconds.
On Story its impact coincides with docking. A shot can still stop it on
that tick. Both ships must survive.

### One full-hull route

These are turn times in elapsed seconds. Save each of the first three
flights when Kestrel falls. Early rewinds change when coverage ends.

| Flight | Route |
| --- | --- |
| 1 | Start left, move center at 3, right at 7 and back left at 11. Hold left. |
| 2 | Start right. Move center at 15, right at 19, center at 23 and right at 27. |
| 3 | Hold left to cover the gap when the first echo fades. |
| 4 | Hold center through the triple attacks. Go right at 38, center at 40, right at 42, left at 44, center at 46, right at 49, left at 51 and center at 55. |

On Arcade the echoes in this route end at 32.75, 40.75 and 44.75 seconds.
If a raider breaks through, highlight a retry choice, press **X** and
then **R**. Squadron paths shows the proposed formation at that raider's
arrival. The map plots the attack schedule even if you intercepted a raid.
Use the [replay timeline](TACTICS.md) to inspect actual damage.

### Records and story

All successful crossings last 60 seconds. Most hull remaining wins, with
fewer echoes breaking ties. Every difficulty keeps a best and one
alternate clear. The gallery stores the latest rescue separately. **The
crossing** follows the latest Last Light choice. **Twelve aboard** retains
the ending and formation from the last successful rescue, including a
different exchange for a solo flight.

Old saves unlock the flashback using the last ending listed in the save.
Older builds recorded endings in discovery order, so if you had already
repeated an ending, that order may differ from your last choice. Choosing
again in Last Light sets the current branch.

## Verification

The expansion build passed Ruff, strict mypy and 293 tests. Scripted
keyboard flights cleared Story, Arcade and Ace with full hull at 30, 60
and 120 input updates per second. They included Auto fire, Reduced motion
and both endings. Separate solo runs cleared Story and Arcade with three
hull points lost. These are scripted results, not human playtest data.

Replay checks resumed control at all 16 raid starts on each difficulty.
Reapplying the remaining inputs reproduced all 48 final states. Additional
checks covered shots landing after an echo faded, last-tick damage,
branch-specific dialogue, old saves, guest reports and solo records.

The extracted Apple Silicon ZIP passed signature and headless startup
checks. All 215 assets matched the source files. All 115 voice recordings
and 13 chapter scores decoded, including the two new scenes.
