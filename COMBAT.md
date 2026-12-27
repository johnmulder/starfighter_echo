# Visual and combat overhaul

Version 3 gives each boss a distinct silhouette, escort formation and wing attack.
The briefing and animated scenes use the same [fleet parts](ART.md) as combat.
Deployment finishes before the relays activate at 16 seconds. The moving parts
leave the active relay, turret and core hitboxes in place.

[Elite encounters](ELITE.md) add coordinated squads to separate rematches
of these bosses. The original campaign keeps the timing below.

## Boss patterns

Linking the relays opens the armor and starts the wing gun clock. Dashed orange
lines trace the actual firing paths. The arrows follow the pilot’s altitude.
Keep the white cockpit diamond in a gap and watch for separate escort fire.

| Mission | Boss and machinery | Wing attack | Response |
| --- | --- | --- | --- |
| Split Gate | Carrier with retracting launch bays | Parallel fire | Return to the center and focus fire on the turret and core. |
| Blackout | Jammer with rotating dishes | Double pulse | The second pulse follows 1.25 s after the first. Wait for both before crossing back through a lane. |
| The Graveyard | Vault with moving clamps | Fan fire | Hold the center between the two fans. |
| Fracture | Hunter with hinged blades | Crossfire | Draw the trackers’ aim away from the center, then cut inside the converging shots. |
| Last Light | Beacon with hinged vanes | Fire curtain | Four pairs fire from the outside in, 0.30 s apart. Stay between the innermost lanes. |

## Timing and damage

The [simulation](echo/sim.py) runs at 120 ticks per second. The first wing
warning starts 1.5 s after the link, or 3.25 s in Fracture to allow time to
draw tracker fire. Each pair gets the full warning below. Cycle times run
from the first warning of one pattern to the first warning of the next.

| Difficulty | Warning | Cycle | Downward speed |
| --- | ---: | ---: | ---: |
| Story | 1.25 s | 5 s | 280 px/s |
| Arcade | 1 s | 4 s | 320 px/s |
| Ace | 0.875 s | 3 s | 360 px/s |

- **Escorts.** Reinforcements start 3.5 s after the link. Additional pairs
  arrive 0.25 s apart. Destroying Fracture’s node cancels the scheduled
  18-second tracker wave and the second reinforcement pair. Ace flankers
  arrive separately, 1.5 s after the link.
- **Breach.** At 105 of 210 core HP, the armor panels break away. Wing guns
  aim closer to the center starting with the next cycle. A breach on the
  first warning tick affects that cycle. No marked shot changes course.
- **Victory.** A destroyed core cancels pending wing fire. Existing rounds,
  collisions and other active hazards can still kill the pilot on that tick.
  A surviving pilot can win on the final tick. The clock stops before the
  escape animation. Debris is cosmetic. **Reduced motion** skips the camera
  move and breakup while preserving firing cues.

Survival has no boss, relays or wing guns. Its escort waves use separate timing.

## Replay compatibility

Version 1 and 2 clears use their original combat rules. Only compatible
current recordings can act as personal best ghosts. The first new campaign
clear on each difficulty starts a new time comparison for that mission.
Replacing a legacy campaign replay preserves it as `.v1.gz` or `.v2.gz`.
A recorded legacy Daily best is also backed up when replaced.

Pilot migration separates previous Daily and Boss rush times while retaining
grades, medals, cosmetic unlocks and Survival records. Current campaign
alternates use [separate comparison files](TACTICS.md#comparing-clears).

## Verification at build `5ca445c`

- Ruff, strict mypy and 232 tests passed. Scripted keyboard routes covered
  all 15 mission and difficulty combinations, both Last Light approaches,
  the Academy, Boss rush, Survival and all Daily goals across four seeds.
- All 15 clears from `73bd020` reproduced their link ticks, clear times and
  combat statistics after backward and forward seeks.
- Checks covered marked hits, safe gaps, canceled shots, moving parts and
  Reduced motion. Visual review included grayscale frames at 960 × 540.
- The Apple Silicon app launched with a temporary profile. A fresh ZIP
  extraction passed signature and smoke tests. All 195 assets matched.

For [guest playtests](FLIGHT_ACADEMY.md), watch whether first-time pilots
anticipate Blackout’s second pulse and dodge the Beacon’s final pair.
