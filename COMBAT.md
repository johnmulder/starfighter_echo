# Visual and combat overhaul

## Design goal

A pilot should recognize the opposing ship before reading the mission name,
understand what changed when the relays linked, and see which parts of the
ship they destroyed. Preserve the one-minute loop, keyboard controls, the
story's timing and the value of a well-flown recording.

## Encounter direction

| Mission | Silhouette and moving parts | Defense after the link | Intended response |
| --- | --- | --- | --- |
| Split Gate | Broad industrial carrier with retracting launch bays | Paired lanes of suppressing fire | Leave the wings and focus on the center |
| Blackout | Teal signal station with exposed aerials and dishes | Repeated pulses from both sides | Read the second pulse before doubling back |
| The Graveyard | Rusted salvage vault with braced ribs and heavy clamps | Fans of rounds from the broken hull | Hold the opening made by the two recordings |
| Fracture | Violet, swept hunter with hinged blades | Oblique volleys that close in from the flanks | Bait the tracker, then cut inside the narrowing gap |
| Last Light | Luminous ivory and gold beacon with a crown of vanes | Staggered curtains of fire | Keep the copy lanes clear, then move between the curtains |

## Implementation sequence

1. **Freeze the existing contract.** Check relay, turret and core coordinates,
   encounter-specific windows, story cues, lethal hit order, grade thresholds,
   prerecorded flights and the controller-independent test routes. Retain the
   120 Hz simulation and the independent difficulty, motion and audio controls.
2. **Build the fleet.** Use the project's offline depth and lighting renderer
   to make original hulls, independent machinery and hardpoints. Retain the
   Split Gate carrier's recognizable frame. Give the other four ships their
   own geometry, negative space and material treatments. Package the render
   outputs so play needs no model renderer or network.
3. **Stage the approach.** Reveal each target on the flight plan and animate
   its deployment. Match the ships in the animated story projections and in
   flight. Preserve the existing performances and allow immediate launches.
   Do not spend flight time on a title card or disable steering during a reveal.
4. **Transform the target.** Animate the deployment, armored relay phase,
   opening of the core and damaged final phase. Drive these from the flight
   clock, relay link, turret and core state. Movements must never displace an
   active target from its collision position. Keep the pilot, echo outlines
   and hostile shots readable over the effects.
5. **Vary actual combat.** Give each boss a recognizable response to a link.
   Signal its pattern ahead of live fire, draw warnings from the same paths
   that launch the shots and leave a navigable route to the core. Vary
   reinforcement formations while respecting existing locks, the long light,
   the hunter's tracking node, copy windows and the Ace flanking pair.
   Survival remains a carrier-free encounter.
6. **Show consequences.** Add localized damage, hot exposed structure, moving
   fragments and a staged breakup. Carry the victory into the results screen
   without delaying a retry or changing a recorded time. Keep debris cosmetic
   and let Reduced motion, Flashes and Camera shake govern the presentation.
7. **Preserve earlier flights.** Version changes to simulation rules. Reproduce
   existing recordings with their original rules, archive superseded bests,
   and compare ghosts only under compatible rules. Retain campaign progress,
   earned medals, titles, liveries, guest isolation and story memories.
8. **Verify and ship.** Test the geometry and timing of the warnings, damage
   and victory states, replay seeking, reduced motion and old saves. Run the
   five campaign missions, both Last Light approaches, the Academy, Boss rush,
   the full daily rotation and Survival on the existing test routes. Inspect
   the encounters at laptop resolution, including grayscale. Run Ruff, strict
   mypy, pytest and the signed Mac build. Verify a clean ZIP extraction and
   native launch using a temporary profile. Commit and push the source, game
   assets, tests and documentation together.

## Acceptance

A player with only a keyboard can complete every encounter on every difficulty.
The warning is visible before a new weapon fires. A pilot at a marked impact
can be hit, a pilot who takes the gap can survive and a dead boss stops firing.
The new graphics need to work with both default effects and motion reduced.
Opening a saved flight must reproduce its result, including after a backwards
seek. No new screen may require an extra button press to start or finish a run.

## Timing and counterplay

The first wing warning starts 1.50 seconds after the link. Fracture waits
3.25 seconds so Kit can bait the trackers. Reinforcements start 3.50 seconds
after the link. Destroying the tracking node also cancels the Hunter's
second reinforcement pair.

| Difficulty | Warning per shot | Time between volleys | Downward speed |
| --- | ---: | ---: | ---: |
| Story | 1.250 s | 5 s | 280 px/s |
| Arcade | 1.000 s | 4 s | 320 px/s |
| Ace | 0.875 s | 3 s | 360 px/s |

Breaking the core armor at 105 of 210 health changes the aim on the next
volley. All shots in the current volley keep their original paths, even
the delayed pulses. Destroying the core cancels pending fire. Rounds
already in flight can still kill Kit on that tick. The clear time freezes
before the escape shot, which uses the existing victory transition.

## Verification

- `make build` passed Ruff, strict mypy, all 232 tests, the app signature
  check and the packaged smoke test. The tests cover all 15 campaign and
  difficulty combinations, both Last Light routes, Academy, Boss rush,
  Survival and all three Daily goals across four seeds and three difficulties.
- Replayed 15 clears recorded on the previous build (`73bd020`). The link
  tick, final tick and combat statistics matched after seeking to the end,
  back into combat, back to launch and forward to the end again.
- Reviewed the five encounters at 960 × 540, including grayscale warning
  frames. Automated checks compare hull silhouettes, test movement and
  Reduced motion, and verify that the escape leaves the saved flight alone.
- Launched the built app in a native Mac window using a temporary profile.
  Extracted the Apple Silicon ZIP into an empty directory, matched all 195
  bundled assets byte for byte, verified the signature and ran the extracted
  game with the headless smoke test.

The flight checks use scripted keyboard inputs. A useful first-time pilot
test is whether a player can identify the second Blackout pulse and dodge
the late Beacon curtain without coaching. Flight Academy guest sessions
keep those results separate from the owner's records.
