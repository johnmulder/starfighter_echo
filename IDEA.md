# Starfighter Echo

*Single-player arcade shooter · 60-second time loops · One pilot, four ships*

> You die at 23 seconds. On the next flight, you watch yourself make the same
> beautiful turn, open a hole in the enemy formation, and disappear.
> This time you're there to fly through it.

Every failed flight can become a wingman. Fly a fast, precise shooter alone, then
start thinking like a squadron leader. **What could I do on this flight that
would let me do something impossible on the next one?**

## The first mission — Split Gate

A carrier is charging its main gun above a planet in eclipse. You have one minute
to destroy its core. As you approach, the carrier unfolds across the screen like
a pair of enormous mechanical wings.

**Flight one.** You break left to intercept a line of fighters. At 16 seconds
two shield relays unfold at opposite wingtips. You pour fire into the left one.
A bright line reaches halfway toward the core and stalls. The right relay
pulses in answer. At 23 seconds a sweeping beam catches you mid-turn.

**Flight two.** You break right. A thin blue outline peels away from your hull
and flies left, tracing the exact turn you just made. At 16 seconds you open
fire on the right relay. Across the screen, your old ship is already in position.
The two lines meet. For the first time, you hear the carrier's armor unlock.

At 23 seconds your wingman winks out. You dodge the sweep that killed you,
slide into the middle and fire into the exposed core.

**Flight three, if you need it.** Both wings are covered. You can spend the
opening seconds knocking out the beam turret that killed you on the first pass.
When the shields fall, you're already lined up for the kill.

The best sign the idea works is a player deliberately taking the less useful
route *now* because they can see what it will buy them *next time*.

## How a sortie works

1. **Launch.** Start at second zero with a fresh ship, a reset battlefield and
   up to three recorded flights. The clock counts up to 60 so a remembered
   maneuver always happens at the same number on the display.
2. **Fly.** One hit to your cockpit diamond ends the flight. Destroy the
   carrier's core while alive to win. At 60 seconds the carrier fires and the
   flight ends. You can also hold Rewind to finish a useful recording early.
3. **Rewind.** The flight you just flew becomes an echo. Tap Fire to launch
   again. If the three slots are full, choose which flight to replace or discard
   the new one. Each slot shows its path, duration and key hits.
4. **Debrief.** Scrub through the winning flight or isolate one ship to see
   what it contributed. Save the best local replay and play it behind the title
   screen when the game sits idle. A fresh sortie begins with empty slots.

Retries are unlimited. Rank clears by time to destroy the core on the winning
flight, with fewer echoes as the tiebreaker. A player can spend ten flights
perfecting a formation that wins in twenty seconds.

### What an echo remembers

| Fixed in the recording | Resolved again on every flight |
| --- | --- |
| Ship position, banking and focus state at each tick | Where enemies are when a shot reaches them |
| Every shot's origin, direction, speed and firing time | Hits, damage, destroyed turrets and shield state |
| The exact tick when the ship disappears | Whether the original cause of death still exists |

Echoes fly through ships and bullets. They never draw fire or shield the pilot.
Their weapons do full damage and their in-flight shots continue after they fade.
Enemies arrive on a fixed schedule. Aimed weapons track the live ship and show
their lock before firing. If you destroy the turret early, its sweep never
happens. Your first echo still vanishes at 23 seconds.

## In the player's hands

Use a fixed, overhead 16:9 playfield with forward fire. The carrier occupies
the upper part of the frame. Leave enough room below it to cross lanes and
recover from a bad approach. No camera rotation or scrolling hazards.

| Action | Arcade stick or gamepad | Keyboard | Feel |
| --- | --- | --- | --- |
| Move | Stick or D-pad | Arrows | Immediate starts and stops, equal speed on diagonals |
| Fire | Button 1 | Z | Hold for a steady fan of tracers |
| Focus | Hold button 2 | X | Slow movement, converge fire, sharpen the cockpit marker |
| Rewind | Hold button 3 | Hold R | Fill a short ring, release to cancel before it fills |
| Pause | Start | Esc | Freeze the clock and show controls |

Make all bindings remappable. Support the 8BitDo Arcade Stick from title screen
through replay. Bank the artwork into a turn while the collision point follows
the stick immediately. A near miss should look as close as it felt.

## Look and sound — long-exposure orbital photography

Build the scene around a single image. A white ceramic interceptor skims over
the night side of a planet. Sunlight catches the brushed metal ribs of the
carrier. Three earlier flights cut fine cyan arcs through the dark, like
separate exposures on the same photograph.

- **Depth.** Render original high-resolution ship sprites from lit 3D models.
  Use several bank angles, articulated armor plates, moving cast shadows and
  a slow drift of distant orbital debris. Keep all gameplay on one flat plane.
- **Readability.** Give the pilot a solid hull and a white diamond at its
  center. Echoes have hollow hulls, broken trails and small wing stripes for
  slot identity. Hostile rounds are solid orange lozenges with dark rims.
  Draw them above smoke, allied shots and glow. Check the scene in grayscale.
- **Impact.** Focused hits chip away ceramic plating. When the relays sync,
  cut the engine rumble for a beat, let the locks snap apart in stereo, then
  reveal the hot machinery beneath. Keep the simulation running throughout.
- **Rewind.** Pull the last second of tracer trails back into the cockpit.
  Leave a hairline trace of the previous route as the next ship launches.
  Make the transition skippable. Target under a second from death to control
  with a free echo slot.
- **Music.** Write an original 30-bar, 120 BPM score in 4/4. Start with a
  pulse, then give each occupied slot a distinct instrumental part. Drop that
  part when its echo expires. By the final attack the player can hear how much
  of the squadron is still with them. Pair every critical sound with a visual cue.

Give players independent controls for shake, flashes, trail intensity and mix.
A reduced-motion rewind should be a clean cut. Keep the clock and three thin
flight-duration bars at the edge of the screen, clear of the combat lanes.
Mark relay hits on those bars so the pilot can anticipate an opening.

## What to build first

| Milestone | Playable result | Test before proceeding |
| --- | --- | --- |
| 1. Prove the handoff | One ship, one echo, two relays and a sweep, drawn with simple shapes | A new player changes lanes on the next flight and explains why the shield opened. |
| 2. Finish Split Gate | Three slots, a fighter wave, a destructible turret, the carrier and a complete retry loop | Players can replace a bad flight, preserve a good one and win by coordinating fire. |
| 3. Set the quality bar | Final art and sound for this mission, controller menus, settings, replay and a packaged Mac build | A fresh player launches, clears and reviews a sortie without a terminal or coaching. |

For the first test, open the relays at 16 seconds and require half a second of
simultaneous fire. Space them farther apart than a single ship's spread. Keep
them available until synchronized, then leave the core exposed. Give the sweep
a clear windup. Tune these numbers after watching people play.

Run the first test with five people. Aim for four to coordinate with an echo
within three launches without a verbal explanation. Watch for players who
simply repeat their route or lose their own ship in the formation. Fix those
problems before adding levels.

## Engineering direction

Start with Python and pygame-ce on Apple Silicon. Keep the simulation independent
of rendering, audio and device input. Use offline renders and layered 2D effects
to get the desired depth. Profile a full formation before adding a GPU backend.

- Advance the simulation in fixed 1/120-second ticks. A full flight is 7,200
  ticks. Record normalized controls for tests and the resolved flight track
  for echoes. Save the mission version, seed, winning inputs and active echo
  tracks together. A recording contains just one pilot, so replaying an echo
  can never duplicate its wingmen.
- Run the same input recording headlessly and at 30, 60 and 120 rendered frames
  per second. Compare gameplay state at each tick. Test early rewind, slot
  replacement, simultaneous hits, pause and the missing-turret case.
- Target steady 60 fps at 1080p with all four ships firing on the M3 Max.
  Measure frame times and input latency on hardware. Test the actual arcade
  stick, including disconnect and reconnect.
- Keep a single `make check` gate for Ruff, strict mypy and pytest. Ship a
  self-contained macOS build for the first outside playtest.

## Where it could go

Once Split Gate earns a second playthrough, build **The Convoy**. A rescue
ship crosses the arena while attackers approach from three directions. An
echo can cover a stretch of its journey, but every old death leaves a gap.
The player has to remember *when* to take over as well as *where* to fly.

Keep the first release small and offline. Defer multiplayer, procedural waves,
equipment trees and permanent upgrades. The reward for a better flight is
getting to fly beside it.
